# Patchset maintenance

- Keep `main` aligned with upstream. Maintain the ordered feature patch groups in `patches` and generate application snapshots in `.work/`.
- Pin the upstream release tag and peeled commit in `patchset.json`. Preserve the upstream Git ancestry and license. Leave the generated checkout without active upstream workflows.
- Use the generated application's `AGENTS.md` and `docs/copilot-capability-validation.md` when changing application behavior. Run each feature group's test contract from the generated checkout. Responses changes require the real paired Codex HTTP/SSE and WSS gate before release.
- Keep PR validation read-only. Publish to the fork's GHCR image through the dedicated patchset release workflow and name the source commit with a new `patchset-v*` tag.
