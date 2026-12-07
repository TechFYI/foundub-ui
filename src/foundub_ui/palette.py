"""The colours, read from foundub_ui/static/foundub_ui/tokens.css: the one source.

Two layers. The palette (``--palette-*`` in ``@layer theme``) holds the raw
scales under ``/* @family name · what it is for */`` and makes no classes. The
tokens (``--color-*`` in ``@theme``, after ``--color-*: initial``) are what a
template uses; each points at a palette value and carries its meaning in the
comment after it, grouped under ``/* @group Name */``:

    --color-danger-soft: var(--palette-red-50);  /* the tint behind a chip ... */

The styleguide, ``docs/design/COMPONENTS.md`` and the colour guard in
the component checks read them from here, so changing a colour is changing one token.
"""
from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

THEME = Path(__file__).resolve().parent / 'static' / 'foundub_ui' / 'tokens.css'
_THEME_BLOCK = re.compile(r'@theme\s*\{(.*?)\n\}', re.S)
_PALETTE_BLOCK = re.compile(r'@layer theme\s*\{\s*:root\s*\{(.*?)\n  \}', re.S)
_FAMILY = re.compile(r'/\*\s*@family\s+([a-z]+)\s*·\s*(.*?)\s*\*/', re.S)
_PALETTE = re.compile(r'--palette-([a-z]+(?:-\d+)?):\s*([^;]+);')
_GROUP = re.compile(r'/\*\s*@group\s+(.*?)\s*\*/')
_TOKEN = re.compile(r'--color-([a-z-]+):\s*([^;]+);\s*/\*\s*(.*?)\s*\*/')
_REF = re.compile(r'var\(--palette-([a-z]+(?:-\d+)?)\)(?:\s+(\d+)%)?')
_OKLCH = re.compile(r'oklch\(\s*([\d.]+)%\s+([\d.]+)\s+([\d.]+)\s*\)')
_HEX = re.compile(r'#([0-9a-f]{3}|[0-9a-f]{6})$', re.I)


@dataclass
class Shade:
    token: str
    value: str
    hex: str
    on_white: float
    on_dark: float

    @property
    def ink(self) -> str:
        """The text token that reads on this swatch."""
        return 'white' if self.on_white >= self.on_dark else 'fg'


@dataclass
class Family:
    name: str
    meaning: str
    shades: list[Shade] = field(default_factory=list)


@dataclass
class Token:
    name: str
    value: str
    meaning: str
    group: str
    source: str  # the palette value it points at, e.g. "zinc-950 at 10%"
    shade: Shade


def _linear_rgb(value: str) -> tuple[float, float, float]:
    m = _OKLCH.fullmatch(value.strip())
    if m:
        lightness, chroma, hue = float(m.group(1)) / 100, float(m.group(2)), math.radians(float(m.group(3)))
        a, b = chroma * math.cos(hue), chroma * math.sin(hue)
        l_ = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m_ = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s_ = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
        rgb = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
               -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
               -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)
        return (min(1.0, max(0.0, rgb[0])), min(1.0, max(0.0, rgb[1])), min(1.0, max(0.0, rgb[2])))
    m = _HEX.fullmatch(value.strip())
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = ''.join(c * 2 for c in h)
        srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
        return (lin[0], lin[1], lin[2])
    raise ValueError(f'foundub_ui/static/foundub_ui/tokens.css: cannot read colour value {value!r}; use oklch(), hex or var(--palette-*)')


def _hex(rgb: Sequence[float]) -> str:
    enc = [12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in rgb]
    return '#' + ''.join(f'{round(c * 255):02x}' for c in enc)


def _luminance(rgb: Sequence[float]) -> float:
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def contrast(one: float, two: float) -> float:
    hi, lo = max(one, two), min(one, two)
    return round((hi + 0.05) / (lo + 0.05), 1)


def _shade(token: str, value: str, rgb: Sequence[float], dark: float) -> Shade:
    lum = _luminance(rgb)
    return Shade(token, value, _hex(rgb), contrast(lum, 1.0), contrast(lum, dark))


def _theme() -> str:
    return THEME.read_text(encoding='utf-8')


def load() -> list[Family]:
    """The palette: every family in order, each shade with its contrast on white and zinc-950."""
    block = _PALETTE_BLOCK.search(_theme())
    if not block:
        raise ValueError('foundub_ui/static/foundub_ui/tokens.css: no palette (@layer theme { :root { --palette-* } })')
    text = block.group(1)
    raw: list[tuple[Family, str, str]] = []
    families: list[Family] = []
    marks = list(_FAMILY.finditer(text))
    for i, mark in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        family = Family(mark.group(1), ' '.join(mark.group(2).split()))
        families.append(family)
        for token, value in _PALETTE.findall(text[mark.end():end]):
            if token != family.name and not token.startswith(family.name + '-'):
                raise ValueError(f'foundub_ui/static/foundub_ui/tokens.css: --palette-{token} sits under @family {family.name}')
            raw.append((family, token, value.strip()))
    values = {token: value for _f, token, value in raw}
    dark = _luminance(_linear_rgb(values['zinc-950']))
    for family, token, value in raw:
        family.shades.append(_shade(token, value, _linear_rgb(value), dark))
    return families


def tokens() -> list[Token]:
    """The tokens a template may use, in theme order, each with its group, meaning and source."""
    block = _THEME_BLOCK.search(_theme())
    if not block or '--color-*: initial' not in block.group(1):
        raise ValueError('foundub_ui/static/foundub_ui/tokens.css: the @theme block must start its colours with --color-*: initial')
    palette = {s.token: s for f in load() for s in f.shades}
    dark = _luminance(_linear_rgb(palette['zinc-950'].value))
    out, group = [], ''
    for line in block.group(1).splitlines():
        if (g := _GROUP.search(line)):
            group = g.group(1)
            continue
        m = _TOKEN.search(line)
        if not m:
            continue
        name, value, meaning = m.group(1), m.group(2).strip(), m.group(3)
        ref = _REF.search(value)
        if ref:
            base = palette.get(ref.group(1))
            if base is None:
                raise ValueError(f'foundub_ui/static/foundub_ui/tokens.css: --color-{name} points at --palette-{ref.group(1)}, which does not exist')
            rgb, source = _linear_rgb(base.value), ref.group(1)
            if ref.group(2):
                # a translucent token, measured where it usually lands: on white
                alpha = int(ref.group(2)) / 100
                rgb = tuple(alpha * c + (1 - alpha) for c in rgb)
                source += f' at {ref.group(2)}%'
        else:
            rgb, source = _linear_rgb(value), value
        out.append(Token(name, value, meaning, group, source, _shade(name, value, rgb, dark)))
    return out


def grouped_tokens() -> list[tuple[str, list[Token]]]:
    groups: dict[str, list[Token]] = {}
    for t in tokens():
        groups.setdefault(t.group, []).append(t)
    return list(groups.items())


# Which colour does which job: (job, text token or '', ground token, sample text, classes).
# Text jobs show their sample in the text colour on the ground they are used on; a ground or
# a line shows as a swatch. The styleguide and COMPONENTS.md render this with real colours.
JOBS = [
    ('Text', 'fg', 'surface', 'Senior planner, Utrecht', 'text-fg'),
    ('Secondary text', 'fg-muted', 'surface', '32 to 40 hours · 3 days ago', 'text-fg-muted'),
    ('Quiet text, placeholders', 'fg-subtle', 'surface', 'Search vacancies', 'text-fg-subtle'),
    ('Page background', '', 'canvas', '', 'bg-canvas'),
    ('Card background', '', 'surface', '', 'bg-surface'),
    ('Band inside a card', '', 'surface-muted', '', 'bg-surface-muted'),
    ('Hairline edge, divider', '', 'border', '', 'ring-border, divide-divider'),
    ('Control edge', '', 'border-strong', '', 'ring-border-strong'),
    ('Primary action', 'primary-fg', 'primary', 'Save vacancy', 'bg-primary text-primary-fg'),
    ('Link', 'primary', 'surface', 'Open the match report', 'text-primary'),
    ('Focus ring, checked control', '', 'focus', '', 'outline-focus, bg-accent'),
    ('Danger', 'danger-fg', 'danger-soft', 'Failed', 'bg-danger-soft text-danger-fg'),
    ('Waiting', 'waiting-fg', 'waiting-soft', 'In progress', 'bg-waiting-soft text-waiting-fg'),
    ('Needs attention', 'priority-fg', 'priority-soft', 'Follow-up needed', 'bg-priority-soft text-priority-fg'),
    ('Done', 'done-fg', 'done-soft', 'Hired', 'bg-done-soft text-done-fg'),
    ('Info and new', 'info-fg', 'info-soft', 'New', 'bg-info-soft text-info-fg'),
    ('Early in the funnel, IDs', 'early-fg', 'early-soft', 'Longlist', 'bg-early-soft text-early-fg'),
    ('AI', 'ai-fg', 'ai-soft', 'Pre-selected', 'bg-ai-soft text-ai-fg'),
    ('AI action', 'white', 'ai', 'Ask the co-pilot', 'bg-ai text-white'),
    ('Count badge', 'badge-fg', 'badge', '12', 'bg-badge text-badge-fg'),
    ('Search hit', 'fg', 'highlight', 'planner', 'bg-highlight'),
]


@dataclass
class Job:
    job: str
    fg: Token | None
    ground: Token
    sample: str
    classes: str


def jobs() -> list[Job]:
    by = {t.name: t for t in tokens()}
    return [Job(job, by[fg] if fg else None, by[ground], sample, classes)
            for job, fg, ground, sample, classes in JOBS]


def names() -> set[str]:
    """Every colour name a utility may use: the tokens."""
    return {t.name for t in tokens()}


def families() -> set[str]:
    """The palette's family names, which no utility may use."""
    return {f.name for f in load()}


def as_markdown() -> list[str]:
    out = [
        '### Colours',
        '',
        'Use the tokens, never the palette: `bg-surface`, `text-fg-muted`, `ring-border`,',
        '`bg-danger-soft text-danger-fg`. Each token names a job and points at a palette value in',
        '`foundub_ui/static/foundub_ui/tokens.css`, so a colour changes in one place. Any other colour class does not',
        'compile and fails the component checks. A new colour is a decision, not a class.',
    ]
    out += ['', '**Which colour does which job**', '', '| Job | Classes | Text | Ground |', '|---|---|---|---|']
    for j in jobs():
        text = f'`{j.fg.name}` {j.fg.shade.hex}' if j.fg else ''
        out.append(f'| {j.job} | `{j.classes}` | {text} | `{j.ground.name}` {j.ground.shade.hex} |')
    out += ['', '**Every token**', '', '| Token | Means | Palette | Hex | On white |', '|---|---|---|---|---|']
    for group, toks in grouped_tokens():
        for t in toks:
            out.append(f'| `{t.name}` | {group}: {t.meaning} | {t.source} | `{t.shade.hex}` | {t.shade.on_white} |')
    out += ['', 'The palette behind the tokens (it makes no classes):', '', '| Family | For | Shades |', '|---|---|---|']
    for f in load():
        out.append(f'| `{f.name}` | {f.meaning} | ' + ' · '.join(f'{s.token} `{s.hex}`' for s in f.shades) + ' |')
    return out + ['']
