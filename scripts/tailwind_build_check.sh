#!/usr/bin/env bash
# Builds Tailwind the way a host project does, with the package installed in a gitignored
# virtualenv directory, and asserts that classes used only by the package's templates and
# scripts reach the output. Tailwind v4 drops globbed @source paths that git ignores, so a
# glob in tokens.css would pass everywhere except in a project that has a .venv.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cd "$work"
git init -q
printf '.venv/\nui/tailwind/foundub_ui\n' > .gitignore
mkdir -p .venv/lib ui/tailwind templates static/ui
python -m pip install -q --no-deps --target .venv/lib "$root"
ln -sfn "$work/.venv/lib/foundub_ui/static/foundub_ui" ui/tailwind/foundub_ui
cat > ui/tailwind/app.css <<'C'
@import "tailwindcss" source(none);
@source "../../templates";
@import "./foundub_ui/tokens.css";
C
npm install --silent --no-save tailwindcss @tailwindcss/cli
npx @tailwindcss/cli -i ui/tailwind/app.css -o static/ui/app.css
for cls in text-fg-muted bg-neutral-soft; do
  grep -q "\.$cls" static/ui/app.css || { echo "missing .$cls in the built css" >&2; exit 1; }
done
echo "tailwind build ok"
