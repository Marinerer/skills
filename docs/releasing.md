# 版本管理与发布

## 版本规则

每个 `vX.Y.Z` 标签对应整个仓库的一个版本。`main` 用于日常开发，已发布的标签固定指向通过 CI 的提交。

| 变更 | 版本规则 |
| --- | --- |
| 向后兼容的修复 | 增加补丁版本，例如 `v0.1.0` → `v0.1.1`。 |
| 新增技能或兼容功能 | 增加次版本并将补丁版本归零，例如 `v0.1.1` → `v0.2.0`。 |
| `0.x` 阶段的破坏性变更 | 增加次版本，并在发布说明中给出迁移步骤。 |
| 技能名、安装路径和公开用法形成稳定承诺 | 发布 `v1.0.0`。此后破坏性变更增加主版本，并将次版本和补丁版本归零。 |

## 发布步骤

1. 在[更新日志](../CHANGELOG.md)中添加对应版本，记录受影响的技能、用户可见变化和迁移步骤。将改动合入 `main`。
2. 在 [GitHub CI](https://github.com/Marinerer/skills/actions/workflows/validate.yml) 中确认待发布的 `main` 提交已通过所有检查，并复制完整提交哈希。
3. 将更新日志中该版本的条目复制到临时发布说明文件。替换下方的版本号、提交哈希和文件路径，推送附注标签并创建 Release。

   ```bash
   version=v0.1.0
   release_commit='<已通过 CI 的完整提交哈希>'
   release_notes='<临时发布说明文件路径>'
   git fetch origin main &&
     git merge-base --is-ancestor "$release_commit" origin/main &&
     git tag -a "$version" "$release_commit" -F "$release_notes" &&
     git push origin "refs/tags/$version" &&
     gh release create "$version" --verify-tag --notes-from-tag
   ```

4. 在临时目录中从 GitHub 安装该版本，确认每个技能的 `SKILL.md` 和配套文件均可用。对于 `m-commit-message`，再运行 `collect_diff.py --help` 检查脚本入口。

   ```bash
   install_dir="$(mktemp -d)"
   gh skill install Marinerer/skills --all --pin "$version" --dir "$install_dir"
   python3 "$install_dir/m-commit-message/scripts/collect_diff.py" --help
   ```

如果标签已推送而 Release 创建失败，先确认远端标签指向目标提交，再重试 `gh release create`。

## 更新与回滚

未指定版本时，`gh skill install` 优先使用最新的 GitHub Release。可以用 `gh skill update --dry-run` 检查已安装技能的更新。安装时使用 `--pin` 的技能会跳过常规更新。

如果发布后发现回归，从 `main` 修复或回退相应改动，然后发布新的补丁版本。在补丁发布前，用户可备份安装目录中的本地修改，再用 `gh skill install` 重新安装并固定到上一个可用的标签。
