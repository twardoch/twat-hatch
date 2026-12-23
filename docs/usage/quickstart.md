# Quick Start

## 1. Install

```bash
pip install twat-hatch
```

## 2. Scaffold a standalone package

```bash
mkdir my-project && cd my-project
twat-hatch init --name my-package \
  --author-name "Your Name" \
  --author-email you@example.com \
  --github-username yourusername \
  --min-python 3,12 \
  --license-str MIT
twat-hatch create
```

This writes a `my_package/` directory beside the config file.

`create` never publishes unasked: with `vcs` on it runs `git init` and a local commit only.
To also create a GitHub repository (needs `gh`) and push to it, pass `--github-repo` to
`create` or set `github_repo = true` under `[features]`. The repository is private unless you
add `--public` or `github_public = true`.

## 3. Scaffold a plugin + its host

```bash
# the host
twat-hatch init --output host.toml --name my-host --package-type plugin-host
twat-hatch create --config-path host.toml

# then each plugin
twat-hatch plugin-init --output plugin.toml \
  --name my-host-awesome \
  --plugin-host my-host
twat-hatch create --config-path plugin.toml
```

## 4. What gets generated

Every scaffold includes (via the `default` theme):

| File                            | Purpose                            |
| ------------------------------- | ---------------------------------- |
| `pyproject.toml`                | hatchling + hatch-vcs build config |
| `src/<pkg>/__init__.py`         | Public API module                  |
| `src/<pkg>/__version__.py`      | Auto-generated version (hatch-vcs) |
| `tests/test_package.py`         | Minimal smoke test                 |
| `.github/workflows/push.yml`    | CI: lint + test matrix             |
| `.github/workflows/release.yml` | CD: publish to PyPI on tag         |
| `.pre-commit-config.yaml`       | ruff + mypy hooks                  |
| `README.md`                     | Starter readme                     |
| `LICENSE`                       | MIT (or chosen license)            |
| `CLAUDE.md` / `AGENT.md`        | AI assistant context files         |
