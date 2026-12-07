"""`python -m foundub_ui static-dir` prints the directory holding tokens.css.

A project's Tailwind build uses it to find the file to import without hard-coding a
site-packages path:

    ln -sfn "$(python -m foundub_ui static-dir)" ui/tailwind/foundub_ui
"""
import sys
from pathlib import Path

STATIC_DIR = Path(__file__).resolve().parent / 'static' / 'foundub_ui'


def main(argv: list[str]) -> int:
    if argv[1:] == ['static-dir']:
        print(STATIC_DIR)
        return 0
    print('usage: python -m foundub_ui static-dir', file=sys.stderr)
    return 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
