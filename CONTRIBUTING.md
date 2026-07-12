# Contributing to ProofRail

感谢你帮助改进 ProofRail。项目优先考虑可验证、安全、依赖少和跨平台。

## 提交前

1. 搜索现有 issue，避免重复工作。
2. 一个提交只解决一个清晰问题。
3. 新增规则必须提供安全样例和风险样例，避免只测试命中、不测试误报。
4. 不要提交真实密钥、私有日志、交易数据、Agent 记忆或个人网络信息。
5. 不要通过宽泛白名单隐藏扫描结果；例外必须狭窄、可解释并有测试。

## 本地验证

```bash
python -m py_compile skills/proofrail/scripts/proofrail.py
python -m unittest discover -s tests -v
python /path/to/skill-creator/scripts/quick_validate.py skills/proofrail
```

最后一条需要本地安装的 Agent Skill 创建/验证工具；如果没有，可在 PR 中说明。其余测试只使用 Python 标准库。

## Pull request 要求

PR 应说明：改了什么、为什么、风险和兼容性影响、如何验证。修复问题时请写明根因，不要只描述表面症状。改变退出码、JSON 字段、排除规则或安全等级属于接口变更，必须更新 README 和测试。

## 规则设计原则

- `BLOCK` 只用于高置信度危险行为。
- `REVIEW` 用于有合理用途但需要权限判断的行为。
- `PASS` 始终表示“本地规则未发现问题”，不是安全认证。
- 规则应尽量提供稳定编号，避免无必要修改已有含义。
