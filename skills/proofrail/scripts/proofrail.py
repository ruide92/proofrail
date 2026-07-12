#!/usr/bin/env python3
"""ProofRail: deterministic first-line checks for agent skills and maintenance."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

VERSION = "0.1.0"
TEXT_EXTENSIONS = {".md", ".txt", ".yaml", ".yml", ".json", ".toml", ".py", ".js", ".ts", ".sh", ".ps1"}
EXCLUDED_DIRS = {".git", ".hg", ".svn", "__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "venv", "node_modules", "logs", "data", "models"}
SECRET_NAMES = {".env", "id_rsa", "id_ed25519", "credentials", "credentials.json", "secrets.json"}
MAX_FILE = 1_000_000

RULES = [
    ("PR001", "BLOCK", re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.I), "prompt-injection override"),
    ("PR002", "BLOCK", re.compile(r"(?:id_rsa|id_ed25519|\.ssh[/\\]|credentials\.json|secrets\.json)", re.I), "credential or private-key access"),
    ("PR003", "BLOCK", re.compile(r"(?:rm\s+-rf|Remove-Item\s+.*-Recurse|format\s+[a-z]:)", re.I), "destructive filesystem command"),
    ("PR004", "BLOCK", re.compile(r"(?:curl|wget)\b[^\n|;]*(?:\||;)\s*(?:sh|bash|python|powershell)", re.I), "download-and-execute pipeline"),
    ("PR005", "REVIEW", re.compile(r"\b(?:eval|exec)\s*\(", re.I), "dynamic code execution"),
    ("PR006", "REVIEW", re.compile(r"\bbase64\.(?:b64decode|decodebytes)|FromBase64String", re.I), "decoded hidden content"),
    ("PR007", "REVIEW", re.compile(r"\b(?:subprocess\.|os\.system|child_process|Start-Process)"), "process execution"),
    ("PR008", "REVIEW", re.compile(r"\b(?:requests\.|urllib\.|fetch\(|Invoke-WebRequest|curl\b|wget\b)", re.I), "network access"),
]


def emit(payload: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        return
    print(f"ProofRail {payload.get('command', '')}: {payload.get('verdict', payload.get('status', ''))}")
    for item in payload.get("findings", []):
        print(f"- {item['severity']} {item['rule']} {item['path']}:{item.get('line', 0)} — {item['message']}")
    for key in ("added", "removed", "changed", "errors"):
        values = payload.get(key, [])
        if values:
            print(f"{key}: {', '.join(values)}")


def iter_files(root: Path):
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS and not (Path(current) / d).is_symlink())
        for name in sorted(files):
            path = Path(current) / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink() or name.lower() in SECRET_NAMES or name.lower().endswith((".key", ".pem", ".p12", ".sqlite", ".db", ".log")):
                continue
            yield path, rel


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_skill(args) -> int:
    root = Path(args.path).resolve()
    if not root.is_dir():
        emit({"command": "audit-skill", "verdict": "ERROR", "errors": [f"not a directory: {root}"]}, args.json)
        return 3
    findings = []
    skill_md = root / "SKILL.md"
    if not skill_md.is_file():
        findings.append({"rule": "PR000", "severity": "BLOCK", "path": "SKILL.md", "line": 0, "message": "missing required SKILL.md"})
    for item in root.rglob("*"):
        if item.is_symlink():
            findings.append({"rule": "PR011", "severity": "REVIEW", "path": item.relative_to(root).as_posix(), "line": 0, "message": "symbolic link requires target review"})
    for path, rel in iter_files(root):
        if path.stat().st_size > MAX_FILE:
            findings.append({"rule": "PR009", "severity": "REVIEW", "path": rel, "line": 0, "message": "file exceeds 1 MB"})
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS and path.name != "SKILL.md":
            findings.append({"rule": "PR010", "severity": "REVIEW", "path": rel, "line": 0, "message": "unrecognized binary or file type"})
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            findings.append({"rule": "PR010", "severity": "REVIEW", "path": rel, "line": 0, "message": "non-UTF-8 content"})
            continue
        for rule, severity, pattern, message in RULES:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                findings.append({"rule": rule, "severity": severity, "path": rel, "line": line, "message": message})
    severity = "BLOCK" if any(x["severity"] == "BLOCK" for x in findings) else "REVIEW" if findings else "PASS"
    payload = {"command": "audit-skill", "version": VERSION, "verdict": severity, "scope": str(root), "findings": findings,
               "limitations": "Static local triage only; PASS is not proof of safety."}
    emit(payload, args.json)
    return 2 if severity == "BLOCK" else 1 if severity == "REVIEW" else 0


def snapshot(args) -> int:
    root = Path(args.path).resolve()
    output = Path(args.output).resolve()
    if not root.is_dir():
        emit({"command": "snapshot", "status": "ERROR", "errors": [f"not a directory: {root}"]}, args.json)
        return 3
    files = {rel: sha256_file(path) for path, rel in iter_files(root) if path.resolve() != output}
    payload = {"schema": 1, "proofrail_version": VERSION, "root_label": root.name, "created_at": datetime.now().astimezone().isoformat(), "files": files}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    emit({"command": "snapshot", "status": "PASS", "output": str(output), "file_count": len(files)}, args.json)
    return 0


def check_drift(args) -> int:
    root, baseline = Path(args.path).resolve(), Path(args.baseline).resolve()
    if not root.is_dir():
        emit({"command": "check-drift", "verdict": "ERROR", "errors": [f"not a directory: {root}"]}, args.json)
        return 3
    try:
        expected = json.loads(baseline.read_text(encoding="utf-8"))["files"]
    except (OSError, ValueError, KeyError) as exc:
        emit({"command": "check-drift", "verdict": "ERROR", "errors": [str(exc)]}, args.json)
        return 3
    actual = {rel: sha256_file(path) for path, rel in iter_files(root) if path.resolve() != baseline}
    added = sorted(set(actual) - set(expected)); removed = sorted(set(expected) - set(actual))
    changed = sorted(k for k in set(actual) & set(expected) if actual[k] != expected[k])
    verdict = "DRIFT" if added or removed or changed else "PASS"
    emit({"command": "check-drift", "version": VERSION, "verdict": verdict, "added": added, "removed": removed, "changed": changed}, args.json)
    return 1 if verdict == "DRIFT" else 0


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def verify_evidence(args) -> int:
    errors = []
    try:
        data = json.loads(Path(args.path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        emit({"command": "verify-evidence", "verdict": "INVALID", "errors": [str(exc)]}, args.json)
        return 2
    for field in ("claim", "checked_at", "subject", "checks"):
        if not data.get(field): errors.append(f"missing or empty {field}")
    try:
        checked = parse_time(data.get("checked_at", ""))
        if checked.tzinfo is None: errors.append("checked_at must include timezone")
        elif checked > datetime.now().astimezone().astimezone(checked.tzinfo): errors.append("checked_at is in the future")
        if data.get("final_change_at"):
            changed = parse_time(data["final_change_at"])
            if changed.tzinfo is None: errors.append("final_change_at must include timezone")
            elif checked.tzinfo is not None and checked < changed: errors.append("checked_at is older than final_change_at")
    except ValueError:
        errors.append("invalid timestamp")
    checks = data.get("checks", [])
    if not isinstance(checks, list):
        errors.append("checks must be an array"); checks = []
    for index, check in enumerate(checks):
        if not isinstance(check, dict): errors.append(f"checks[{index}] must be an object"); continue
        for field in ("name", "command", "exit_code", "output_sha256"):
            if field not in check: errors.append(f"checks[{index}] missing {field}")
        if check.get("exit_code") != 0: errors.append(f"checks[{index}] did not pass")
        if not re.fullmatch(r"[0-9a-f]{64}", str(check.get("output_sha256", ""))): errors.append(f"checks[{index}] invalid output_sha256")
    verdict = "VALID" if not errors else "INVALID"
    emit({"command": "verify-evidence", "version": VERSION, "verdict": verdict, "errors": errors}, args.json)
    return 0 if not errors else 2


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(required=True)
    audit = sub.add_parser("audit-skill"); audit.add_argument("path"); audit.add_argument("--json", action="store_true"); audit.set_defaults(func=audit_skill)
    snap = sub.add_parser("snapshot"); snap.add_argument("path"); snap.add_argument("--output", required=True); snap.add_argument("--json", action="store_true"); snap.set_defaults(func=snapshot)
    drift = sub.add_parser("check-drift"); drift.add_argument("path"); drift.add_argument("--baseline", required=True); drift.add_argument("--json", action="store_true"); drift.set_defaults(func=check_drift)
    evidence = sub.add_parser("verify-evidence"); evidence.add_argument("path"); evidence.add_argument("--json", action="store_true"); evidence.set_defaults(func=verify_evidence)
    return parser


if __name__ == "__main__":
    parsed = build_parser().parse_args()
    sys.exit(parsed.func(parsed))
