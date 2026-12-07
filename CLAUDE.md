# foundub-ui

Django app with the Foundub component library: django-cotton components, design tokens, the styleguide.
Public repository, proprietary licence. Never put customer names, tenant names, internal hostnames, ticket or decision codes, or real people in examples or docs; use neutral placeholders (Acme, Northwind, Jane Doe).

## Typing

Every function is typed. `ty` and `ruff` with the ANN rules are required checks on `develop` and `main`.
No baseline, no blanket ignores. The one allowed rule ignore is ANN401 (`Any`). Tests, template tags,
views and management commands are typed like the rest. A new `# type: ignore` or `noqa` needs a reason on the same line.

## Gate

    just check      # ruff, ty, tests
    just catalogue  # regenerate docs/COMPONENTS.md after changing a component doc block

## Rules

- Conventional Commits in English, lowercase subject, body lines under 100 characters, no tool attribution.
- Branch `feat/<words>` or `fix/<words>` from `develop`; PRs into `develop`; `develop` to `main` releases.
- Version is owned by release-please (pyproject.toml). Never edit it by hand.
- A component change updates its doc block and examples; `just catalogue` keeps docs/COMPONENTS.md in sync.
