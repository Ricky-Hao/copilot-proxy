# copilot-proxy patchset

`patches` 维护 Ricky-Hao/copilot-proxy 的补丁。`main` 跟踪 Jer-y/copilot-proxy。当前上游基线为 `v0.11.1`，解引用提交为 `ade882100ffc0be41084399cc8ff5f6b36a6dba6`。补丁按清单顺序重放，每组包含 `changes.patch`、`README.md` 和 `tests.json`。 [补丁清单](patchset.json) · [Codex WebSocket 中断](patches/response-interrupt/README.md)

## 生成应用

Devcontainer 使用 Node 24.15.0 和 Bun 1.3.6。`postCreate` 读取当前提交、生成应用并按应用内的 `bun.lock` 安装依赖。也可在维护 checkout 中手动运行。

```bash
mkdir -p .work
python3 tools/patchset.py generate > .work/patchset.json
app=$(jq -er .path .work/patchset.json)
mapfile -t tests < <(jq -r '.bun_test[]' .work/patchset.json)
cd "$app"
SKIP_INSTALL_SIMPLE_GIT_HOOKS=1 bun install --frozen-lockfile
bun test "${tests[@]}"
```

生成器默认从公开上游获取固定 tag。已有完整历史的本地仓库可用 `generate --upstream-repo /path/to/repo`，仍会核对 tag 解引用后的 SHA。默认路径为 `.work/applications/<maintenance SHA>`。每个 checkout 持有完整上游历史、`application/v0.11.1` 分支及 `snapshots/v0.11.1/<maintenance SHA>` 引用。生成提交以固定上游提交为父提交，并记录维护 SHA。同一维护 SHA 可在新目录中重放出相同的应用 commit 和 tree。

补丁组依据已提交的 `HEAD` 读取。修改补丁时先在隔离应用 checkout 中测试，导出相对上游的 Git diff 并更新对应测试合同，再提交维护改动和重新生成。可用 `--output .work/<name>` 创建另一份干净 checkout。应用分支将上游工作流移到 `.github/upstream-workflows` 供原测试读取，生成器要求应用树没有 `.github/workflows`。应用分支保留原 MIT 许可证。 [工作流隔离](patches/disable-upstream-workflows/README.md)

维护目录和验证接线参考 LibreChat 的补丁组及 sing-box 的版本快照。 [LibreChat patches](https://github.com/Ricky-Hao/LibreChat/tree/061e22fef89260befa39f0e813f0b7e9f65ee846) · [sing-box main](https://github.com/Ricky-Hao/sing-box/tree/a60c338450897d1913ad1e90fcf0617e3e93776f)

## 验证和发布

发往 `patches` 的 PR 和该分支的 push 运行只读验证。验证从生成的应用目录安装锁定依赖并执行补丁测试、lint、类型检查、Knip、覆盖率测试、构建和 Node HTTP smoke。镜像构建使用应用提交的 Git archive 与上游 Dockerfile。 [验证工作流](.github/workflows/validate-patchset.yml)

发布由负责人创建并推送指向 `patches` 已审阅历史的 `patchset-v*` 标签来触发。先完成 [真实客户端和 Copilot 验收](patches/response-interrupt/README.md#protocol-references)，并在 fork 中配置 `patchset-release` 的发布审核及标签保护。标签必须与清单的版本匹配。初始目标为 `ghcr.io/ricky-hao/copilot-proxy:patchset-v0.11.1`，后续同版修订增加清单 `revision`，从 `patchset-v0.11.1-r2` 开始。部署时可用工作流记录的 `@sha256:…` 地址锁定镜像。

发布作业加载同一次验证构建的镜像并核对 image ID。工作流摘要关联维护 SHA、上游 tag 和 SHA、应用 commit 和 tree、镜像 digest。应用分支及 `main` 无需参与发布触发。 [发布工作流](.github/workflows/publish-patchset.yml)
