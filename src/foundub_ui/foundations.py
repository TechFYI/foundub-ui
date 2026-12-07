"""Type, space, layout, radius and shadow, read from foundub_ui/static/foundub_ui/tokens.css.

The theme is the one source, as for the colours (ui/palette.py). A text style is a
``--text-<name>`` entry with ``/* @style Name · when to use it */`` after its size,
plus its ``--line-height``, ``--font-weight`` and ``--letter-spacing``. A space is a
``--spacing-<name>`` entry with ``/* @space where it is used */``. Layout widths,
radii and shadows are ``@layout``, ``@radius`` and ``@shadow`` lines in a comment:
they are Tailwind's own utilities, so the theme only says which ones we use and for
what. The styleguide and docs/design/COMPONENTS.md are generated from these.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from foundub_ui.palette import THEME

_STYLE = re.compile(r'--text-([a-z-]+):\s*([^;]+);\s*/\*\s*@style\s+(.*?)\s*·\s*(.*?)\s*\*/')
_SPACE = re.compile(r'--spacing-([a-z-]+):\s*([^;]+);\s*/\*\s*@space\s+(.*?)\s*\*/')
_NOTE = re.compile(r'@(layout|radius|shadow)\s+(\S+)\s*·\s*(.*?)\s*(?=@(?:layout|radius|shadow)\s|\*/)', re.S)


@dataclass
class TextStyle:
    name: str
    label: str
    use: str
    size: str
    line_height: str
    weight: str
    tracking: str

    @property
    def spec(self) -> str:
        def px(rem: str) -> str:
            return f'{float(rem.removesuffix("rem")) * 16:g}'

        out = f'{px(self.size)}/{px(self.line_height)} · {self.weight}'
        return out + (f' · tracking {self.tracking}' if self.tracking else '')


@dataclass
class Space:
    name: str
    value: str
    use: str

    @property
    def px(self) -> int:
        return round(float(self.value.removesuffix('rem')) * 16)


@dataclass
class Note:
    kind: str
    cls: str
    use: str


def _theme() -> str:
    return THEME.read_text(encoding='utf-8')


def _prop(text: str, name: str, prop: str) -> str:
    m = re.search(rf'--text-{re.escape(name)}--{prop}:\s*([^;]+);', text)
    return m.group(1).strip() if m else ''


def text_styles() -> list[TextStyle]:
    text = _theme()
    return [TextStyle(name, label, use, size.strip(), _prop(text, name, 'line-height'),
                      _prop(text, name, 'font-weight'), _prop(text, name, 'letter-spacing'))
            for name, size, label, use in _STYLE.findall(text)]


def spaces() -> list[Space]:
    return [Space(name, value.strip(), use) for name, value, use in _SPACE.findall(_theme())]


def notes(kind: str) -> list[Note]:
    return [Note(k, cls, ' '.join(use.split())) for k, cls, use in _NOTE.findall(_theme()) if k == kind]


def as_markdown() -> list[str]:
    out = ['### Typography', '',
           '`text-sm` and `text-xs` are plain sizes; anything with a role is a style. The component checks fail on',
           'any larger size class.', '',
           '| Class | Style | Size/line · weight | Use |', '|---|---|---|---|']
    out += [f'| `text-{s.name}` | {s.label} | {s.spec} | {s.use} |' for s in text_styles()]
    out += ['', '### Spacing', '',
            "Tailwind's 4px scale for everything else (`gap-2`, `mt-1`). Each token works with `p`, `m`, `gap`, `h`.", '',
            '| Token | px | Where |', '|---|---|---|']
    out += [f'| `{s.name}` | {s.px} | {s.use} |' for s in spaces()]
    out += ['', '### Layout', '', '| Width | Where |', '|---|---|']
    out += [f'| `{n.cls}` | {n.use} |' for n in notes('layout')]
    out += ['', '### Radius and shadow', '', '| Class | Where |', '|---|---|']
    out += [f'| `{n.cls}` | {n.use} |' for n in notes('radius') + notes('shadow')]
    return out + ['']
