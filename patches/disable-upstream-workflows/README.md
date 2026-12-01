# Disable upstream workflows in application snapshots

Move the upstream CI and release definitions to `.github/upstream-workflows` so the generated branch has no GitHub Actions entry points. The existing workflow and supply-chain tests read the relocated files and retain their assertions. The fork workflows live on the patch maintenance branch. [Test contract](tests.json)
