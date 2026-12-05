# Agent Skills

[![GitHub CI](https://github.com/Marinerer/skills/actions/workflows/validate.yml/badge.svg)](https://github.com/Marinerer/skills/actions/workflows/validate.yml)

从个人实践中提炼的可复用 Agent Skills。

## Skills

| 技能 | 适用场景 | 运行要求 |
| --- | --- | --- |
| [m-commit-message](skills/m-commit-message/SKILL.md) | 有 Git 变更，需要生成提交信息草稿。 | Git、Python 3.9+ |
| [m-enhanced-prompt](skills/m-enhanced-prompt/SKILL.md) | 有任务草稿，需要结合上下文把需求写清楚。 | 支持 Agent Skills 的环境 |
| [m-flowchart](skills/m-flowchart/SKILL.md) | 梳理业务、功能或接口流程，生成 Mermaid 或 ASCII 流程图。 | 支持 Agent Skills 的环境 |

## Installation

### 让 AI Agent 安装

将 `<skill-name>` 替换为上表中的技能名，再把这句话发给你的 AI Agent。

```text
请从 https://github.com/Marinerer/skills 自动安装 <skill-name> 到当前 Agent 环境，并验证是否安装成功。
```

### 通过 `npx skills` 安装

在目标项目目录下运行，将 `m-commit-message` 替换为需要安装的技能名。`-a codex` 指定 Codex，加 `-g` 可安装到用户级。

```bash
npx skills add Marinerer/skills --skill m-commit-message -a codex
```

安装指定版本时，使用对应的 GitHub 标签地址。

```bash
npx skills add https://github.com/Marinerer/skills/tree/v0.2.0 --skill m-commit-message -a codex
```

### 手动安装

在 [GitHub Releases](https://github.com/Marinerer/skills/releases) 选择版本并下载 `Source code (zip)`。解压后，将 `skills/<skill-name>/` 整个目录复制到目标 Agent 的技能目录。以 Codex 项目为例，复制后技能入口位于项目的 `.agents/skills/<skill-name>/SKILL.md`。

版本内容见[更新日志](CHANGELOG.md)，发版和回滚步骤见[发布指南](docs/releasing.md)。
