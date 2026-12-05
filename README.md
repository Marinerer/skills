# Agent Skills

[![GitHub CI](https://github.com/Marinerer/skills/actions/workflows/validate.yml/badge.svg)](https://github.com/Marinerer/skills/actions/workflows/validate.yml)

从个人实践中提炼的可复用 Agent Skills。

## Skills

| 技能 | 适用场景 | 运行要求 |
| --- | --- | --- |
| [m-commit-message](skills/m-commit-message/SKILL.md) | 有 Git 变更，需要生成提交信息草稿。 | Git、Python 3.9+ |
| [m-enhanced-prompt](skills/m-enhanced-prompt/SKILL.md) | 有任务草稿，需要结合上下文把需求写清楚。 | 支持 Agent Skills 的环境 |

## Installation

将 `<skill-name>` 替换为上表中的技能名，再把这句话发给你的 AI Agent。

```text
请从 https://github.com/Marinerer/skills 自动安装 <skill-name> 到当前 Agent 环境，并验证是否安装成功。
```

### 通过 GitHub CLI 安装和更新

以安装到当前 Codex 项目为例。在项目目录下运行以下命令。

```bash
gh skill install Marinerer/skills m-commit-message --agent codex
gh skill update m-commit-message --dry-run
gh skill update m-commit-message
```

需要固定版本时，在安装命令中加上 `--pin`。已固定的技能会跳过常规更新。

```bash
gh skill install Marinerer/skills m-commit-message --agent codex --pin v0.1.0
```

版本内容见[更新日志](CHANGELOG.md)，发版和回滚步骤见[发布指南](docs/releasing.md)。
