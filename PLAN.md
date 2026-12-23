---
this_file: PLAN.md
---

# Plan

1. The theme configuration templates hard-code `license`, `development_status` and `mkdocs`,
   so those `init` options are lost. Render them from the arguments, as `min_python` and `vcs` are.
2. With `vcs = true` and a GitHub username, `create` makes a public repository through `gh`
   and pushes to it without asking. Add an explicit opt-in.
3. `features.mkdocs = true` asks for a `mkdocs` theme that does not exist, so `create` fails.
