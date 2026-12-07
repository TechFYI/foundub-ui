default:
    @just --list

# ruff (incl. ANN), ty and the tests, the same three jobs as the required PR checks
check: lint types test

lint:
    ruff check .

types:
    ty check

test:
    DJANGO_SETTINGS_MODULE=tests.settings PYTHONPATH=. python -m django test tests

# regenerate docs/COMPONENTS.md after changing a component doc block
catalogue:
    DJANGO_SETTINGS_MODULE=tests.settings PYTHONPATH=. python -m django ui_catalogue

# apply .github/rulesets/<branch>.json to the repository (develop or main)
branch-rules branch:
    #!/usr/bin/env bash
    set -euo pipefail
    case "{{branch}}" in develop|main) ;; *) echo "branch must be develop or main, got '{{branch}}'" >&2; exit 2 ;; esac
    repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
    file=".github/rulesets/{{branch}}.json"
    name=$(jq -r .name "$file")
    id=$(gh api "repos/$repo/rulesets" --jq ".[] | select(.name == \"$name\") | .id")
    if [ -z "$id" ]; then
        gh api -X POST "repos/$repo/rulesets" --input "$file" >/dev/null
        echo "created ruleset '$name' on $repo"
    else
        gh api -X PUT "repos/$repo/rulesets/$id" --input "$file" >/dev/null
        echo "updated ruleset '$name' (id $id) on $repo"
    fi
