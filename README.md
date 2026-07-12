# ProofRail（证据护栏）

[![Tests](https://github.com/ruide92/proofrail/actions/workflows/test.yml/badge.svg)](https://github.com/ruide92/proofrail/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

> Evidence before confidence. 用可重复的检查约束 AI Agent 的安全、漂移、修复和完成声明。

ProofRail 是一个面向 AI Agent 运维的开源项目，同时也是一个可安装的 Agent Skill。它把四件容易被语言模型“说过去”的事情变成确定性检查：Skill 初筛、配置完整性漂移、系统化故障诊断、完成声明的证据校验。

它适合 Hermes Agent、Codex 和其他采用 [Agent Skills](https://agentskills.io/) 目录结构的系统。核心脚本只依赖 Python 标准库，定时运行不消耗模型 token。

## 为什么既是项目又是 Skill

- GitHub 项目是完整发布物：包含许可证、测试、文档和版本管理。
- `skills/proofrail` 是真正安装到 Agent 的 Skill。
- `scripts/proofrail.py` 是确定性执行层；模型只在出现异常、需要判断或修复时介入。

## 快速开始

```bash
git clone https://github.com/ruide92/proofrail.git
python skills/proofrail/scripts/proofrail.py audit-skill skills/proofrail --json
python -m unittest discover -s tests -v
```

无需安装第三方 Python 包。若只想安装 Skill，可复制 `skills/proofrail` 目录，不必复制测试和项目文档。

安装到 Hermes 时，将 `skills/proofrail` 复制到 Hermes 的 skills 目录，或按 Hermes 当前版本支持的 GitHub Skill 安装方式安装。先在测试环境运行，不要把 API 密钥、交易密钥或私有日志提交到仓库。

## 四个能力

```bash
# 安装前初筛一个 Skill
python skills/proofrail/scripts/proofrail.py audit-skill /path/to/skill --json

# 为 Agent 配置创建不含秘密内容的哈希基线
python skills/proofrail/scripts/proofrail.py snapshot /path/to/agent --output proofrail-baseline.json

# 发现新增、删除或修改的文件
python skills/proofrail/scripts/proofrail.py check-drift /path/to/agent --baseline proofrail-baseline.json --json

# 验证“已经修好”的证据文件
python skills/proofrail/scripts/proofrail.py verify-evidence evidence.json --json
```

退出码：`0` 通过，`1` 需要复核或发现漂移，`2` 阻止或证据无效，`3` 工具错误。`PASS` 仅表示本地规则没有发现问题，不代表绝对安全。

注意：扫描器源码本身保存了用于识别风险的特征字符串，因此用 ProofRail 扫描 ProofRail 自己会产生自命中。项目不设置可被滥用的通用白名单；发布前请结合代码审查、测试和独立扫描器复核。

## 定时运行建议

在 NAS 上用 cron/systemd timer 定时执行 `check-drift` 和现有服务健康检查。正常结果只落本地日志；只有漂移、服务停止、重复实例或交易系统异常时，才唤醒 Hermes 分析并通过飞书通知。这样监控本身几乎不花 token。

## 工作原理

```text
外部 Skill / Agent 变更
          │
          ▼
   本地静态初筛 ── BLOCK ──► 禁止加载
          │
       PASS/REVIEW
          ▼
 独立扫描 + 人工权限确认
          │
          ▼
  安装 / 修改 / 故障修复
          │
          ▼
 新鲜测试证据 + 漂移基线
          │
          ▼
       才能声明完成
```

ProofRail 不负责替 Agent 做业务决策，也不会接触交易密钥或自动批准实盘交易。它只提供安全和可靠性护栏。

## 项目状态

当前版本为早期可用版 `v0.1.0`。接口和规则可能在 `v1.0.0` 前调整。建议先在测试环境使用，并在升级后重新生成基线。

## 参与贡献

欢迎提交规则改进、跨平台测试和文档修正。请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 和 [SECURITY.md](SECURITY.md)。安全漏洞请勿直接公开。

## 设计来源与边界

本项目是独立实现，不包含或修改下列项目的源码：

- [Cisco AI Defense Skill Scanner](https://github.com/cisco-ai-defense/skill-scanner)：建议作为可选的第二扫描器。
- [obra/superpowers](https://github.com/obra/superpowers)：借鉴根因优先和完成前验证的工作方式。
- [ClawSec](https://github.com/prompt-security/clawsec)：借鉴 Skill 完整性与漂移检测理念。
- [Hermes Agent Skills 指南](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/guides/work-with-skills.md)：遵循按需加载的 Skill 结构。

各上游项目保持其自己的许可证和商标。本项目不声称与其存在官方隶属关系。

## 许可证

MIT，见 [LICENSE](LICENSE)。
