# foundub-ui

[![PR checks](https://github.com/TechFYI/foundub-ui/actions/workflows/pr-checks.yml/badge.svg)](https://github.com/TechFYI/foundub-ui/actions/workflows/pr-checks.yml)
[![Release](https://img.shields.io/github/v/release/TechFYI/foundub-ui)](https://github.com/TechFYI/foundub-ui/releases)
![Typed](https://img.shields.io/badge/typing-ty%20%2B%20ANN-blue)

Foundub's component library: the django-cotton components (`<c-button>`, `<c-table>`, `<c-form.field>` ...),
the design tokens, the helper scripts and the styleguide. Collab Center and RaaS build their screens from it.

| Piece | Where |
|---|---|
| Components | `src/foundub_ui/templates/cotton/` (used as `<c-name>` and `<c-folder.name>`, unchanged) |
| Tokens | `static/foundub_ui/tokens.css`: font, `@theme`, palette, base layer, utilities |
| Behaviour | `static/foundub_ui/`: `ui.js`, `motion.js`, `confirm.js`, `date.js`, vendored htmx, Alpine, Motion, the Lucide sprite |
| Styleguide | `foundub_ui.urls`, a page per component rendered from its doc block |
| Reference | `python manage.py ui_catalogue` writes `COMPONENTS.md` (and an offline `components.html`) |
| Checks | `foundub_ui.checks`, test classes a project runs over its own templates |

## Install

The repository is public. Pin a release tag, never a branch; no token is needed in CI or a Docker build:

```
foundub-ui @ git+https://github.com/TechFYI/foundub-ui.git@v0.1.0
```

Google Artifact Registry is the optional second route, once the publish job is switched on
(see Releasing):

```
pip install foundub-ui==0.1.0 \
  --index-url https://europe-west4-python.pkg.dev/<project>/foundub-ui/simple/ \
  --extra-index-url https://pypi.org/simple/
```

The package ships `py.typed`; host projects get its types.

## Use

```python
# settings.py
INSTALLED_APPS = [..., 'django_cotton', 'foundub_ui', ...]

# The project's root layout. Without it the package's minimal foundub_ui/base.html is used.
FOUNDUB_UI_BASE_TEMPLATE = 'layouts/bare.html'
# Where `ui_catalogue` writes (default BASE_DIR/docs/design) and the project's own components
# (default BASE_DIR/templates/cotton, when it exists).
FOUNDUB_UI_DOCS_DIR = BASE_DIR / 'docs' / 'design'
FOUNDUB_UI_COMPONENT_DIRS = [BASE_DIR / 'templates' / 'cotton']
# <c-avatar recruiter=...> shows a photo through this callable: object in, URL or '' out.
FOUNDUB_UI_AVATAR_PHOTO = 'myapp.photos.photo_for'
```

```python
# urls.py
path('styleguide/', include('foundub_ui.urls')),
```

The styleguide header shows the installed version (`foundub-ui 0.1.0`, read with
`importlib.metadata`, `dev` when not installed as a distribution), so each project shows what it runs.

Your own components live in `templates/cotton/` of your project and sit next to the package's.
Both are found by the cotton loader and both appear in the styleguide and in `COMPONENTS.md`.

### Tailwind

The package does not build a stylesheet. Your project does, from its own entry file, so the
classes of your templates and of the package end up in one `app.css`.

```css
/* ui/tailwind/app.css */
@import "tailwindcss" source(none);
@plugin "@tailwindcss/typography";  /* <c-richtext> */

@source "../../templates/**/*.html";   /* your own templates */
@import "./foundub_ui/tokens.css";     /* the tokens, and the package's templates and scripts */
```

`tokens.css` carries its own `@source` for the package templates and scripts, so you add none
for them. `./foundub_ui` is a link to the installed package's static directory, made before
each build:

```
ln -sfn "$(python -m foundub_ui static-dir)" ui/tailwind/foundub_ui
tailwindcss -i ui/tailwind/app.css -o static/app.css --minify
```

Keep `ui/tailwind/foundub_ui` out of git. Build the stylesheet one directory below your static
root (`static/ui/app.css`): the font url in `tokens.css` is `../foundub_ui/fonts/...`, relative to it.
The scripts load from `{% static 'foundub_ui/...' %}`.

### Checks

Run the library's checks over your templates in your own test suite:

```python
from django.test import SimpleTestCase
from foundub_ui import checks

class Guard(checks.GuardChecks):
    exempt = (re.compile(r'(^|/)emails?/'),)       # templates that are not browser pages
    legacy_list = BASE_DIR / 'ui' / 'legacy_templates.txt'   # may only shrink

class Catalogue(checks.CatalogueChecks): pass
class Colours(checks.ColourChecks): pass
class Type(checks.TypeChecks): pass
```

Import the module, not the classes, or the base class is collected as a test on its own.

## Versioning

Commits follow Conventional Commits, in English, subject in lowercase. The type sets the version:

| Commit | Release |
|---|---|
| `fix:` | patch (0.1.0 to 0.1.1) |
| `feat:` | minor (0.1.0 to 0.2.0) |
| `feat!:` or a `BREAKING CHANGE:` footer | major |
| `chore:`, `docs:`, `test:`, `refactor:` | no release on their own |

A renamed or removed component, prop or slot is a breaking change. Pin `foundub-ui==X.Y.Z`
in each project and update on purpose.

## Releasing

1. Work on a branch, open a PR into `develop`. `pr-checks.yml` runs commitlint, lint, annotations, types and tests as separate jobs.
2. `develop` goes to `main` with a PR.
3. On every push to `main`, `release.yml` keeps a release PR open (version, `CHANGELOG.md`).
   Merging it tags `vX.Y.Z` and creates the GitHub Release. Tagging needs no GCP. The upload of
   the sdist and wheel to Artifact Registry runs only when the repository variable
   `PUBLISH_ENABLED` is `true`.

One-time setup, by a person with access to the GCP project:

| Step | What |
|---|---|
| Artifact Registry | a Python repository `foundub-ui` in `europe-west4` |
| Workload Identity | a provider for `TechFYI/foundub-ui` and a service account with `roles/artifactregistry.writer` on that repository |
| Repo variables | `PUBLISH_ENABLED=true`, `GCP_PROJECT`, `AR_LOCATION`, `AR_REPO`, `WIF_PROVIDER`, `PUBLISH_SA` |
| Readers | `roles/artifactregistry.reader` for whoever installs it: developers, and the Cloud Build service account of each project |

## Typing

Every function is typed, tests included. `ty` (no baseline, zero diagnostics) and ruff with the full
ANN rule set (only ANN401 ignored) are required checks on `develop` and `main`, as the jobs
`Types (ty)` and `Annotations (ruff ANN)`, next to `Commitlint (PR commits)` and `Tests`.
No baseline, no blanket ignores. The rulesets live in `.github/rulesets/`; `just branch-rules develop`
applies one.

## Develop

```
uv venv --python 3.15 .venv && uv pip install -e ".[dev]"
export DJANGO_SETTINGS_MODULE=tests.settings PYTHONPATH=.
python -m django test tests
ruff check . && ty check      # or: just check
python -m django ui_catalogue      # after changing a component's doc block
```

Rules for a component: open with the doc block (`@component`, `@group`, `@summary`, `@prop`,
`@slot`, an `@example` for every variant and state), declare props in `<c-vars>`, use Tailwind
default utilities on the tokens only, icons through `<c-icon>`, interface text through `{% trans %}`.
