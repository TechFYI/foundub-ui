"""The component catalogue, read from the components themselves.

Every component in ``templates/cotton/`` opens with a doc block:

    {% comment %}
    @component button
    @group Actions
    @summary The only button in the product.
    @prop variant: primary | secondary | ghost | destructive = secondary
    @prop href: renders an <a> instead of a <button> when set
    @slot default: the label
    @rule UI4 UI5 UI23
    @example Primary
    <c-button variant="primary">Save</c-button>
    {% endcomment %}

The styleguide renders the examples, ``ui_catalogue`` writes them to
``docs/design/COMPONENTS.md`` for agents, and the checks in ``foundub_ui.testing``
fail when a component has no block or an example does not render. One source, so
the catalogue cannot drift from the code.

Which directories are read: the package's own ``templates/cotton`` plus every
directory in ``settings.FOUNDUB_UI_COMPONENT_DIRS``. When that setting is absent a
host project's ``BASE_DIR/templates/cotton`` is used if it exists.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from django.conf import settings

from foundub_ui import foundations, palette

PACKAGE_COTTON_DIR = Path(__file__).resolve().parent / 'templates' / 'cotton'
_BLOCK = re.compile(r'\{%\s*comment\s*%\}(.*?)\{%\s*endcomment\s*%\}', re.S)

GROUP_ORDER = [
    'Foundations', 'Layout', 'Actions', 'Navigation', 'Data display', 'Lists and tables',
    'Forms', 'Feedback', 'Overlays', 'Recruitment', 'Public pages',
]


@dataclass
class Example:
    title: str
    source: str


@dataclass
class Component:
    name: str
    tag: str
    path: Path
    group: str = 'Other'
    summary: str = ''
    props: list[str] = field(default_factory=list)
    slots: list[str] = field(default_factory=list)
    rules: str = ''
    examples: list[Example] = field(default_factory=list)


def component_dirs() -> list[Path]:
    """The package's components first, then the host project's."""
    extra = getattr(settings, 'FOUNDUB_UI_COMPONENT_DIRS', None)
    if extra is None:
        base = getattr(settings, 'BASE_DIR', None)
        extra = [Path(base) / 'templates' / 'cotton'] if base else []
    dirs = [PACKAGE_COTTON_DIR]
    for d in extra:
        path = Path(d)
        if path.is_dir() and path not in dirs:
            dirs.append(path)
    return dirs


def _root_of(path: Path) -> Path:
    for root in component_dirs():
        if path.is_relative_to(root):
            return root
    raise ValueError(f'{path} is not under a component directory')


def _parse(path: Path) -> Component | None:
    text = path.read_text(encoding='utf-8')
    match = _BLOCK.search(text)
    rel = path.relative_to(_root_of(path)).with_suffix('')
    parts = rel.parts[:-1] if rel.parts[-1] == 'index' else rel.parts
    tag = 'c-' + '.'.join(parts).replace('_', '-')
    if not match or '@component' not in match.group(1):
        return None
    comp = Component(name='', tag=tag, path=path)
    current: Example | None = None
    for line in match.group(1).strip('\n').splitlines():
        stripped = line.strip()
        if stripped.startswith('@example'):
            current = Example(stripped[len('@example'):].strip(), '')
            comp.examples.append(current)
            continue
        if current is not None:
            current.source += line + '\n'
            continue
        key, _sep, value = stripped.partition(' ')
        if key == '@component':
            comp.name = value
        elif key == '@group':
            comp.group = value
        elif key == '@summary':
            comp.summary = value
        elif key == '@prop':
            comp.props.append(value)
        elif key == '@slot':
            comp.slots.append(value)
        elif key == '@rule':
            comp.rules = value
        elif stripped and comp.summary and not key.startswith('@'):
            comp.summary += ' ' + stripped
    for ex in comp.examples:
        ex.source = _dedent(ex.source)
    return comp


def _dedent(source: str) -> str:
    lines = source.rstrip().splitlines()
    indent = min((len(ln) - len(ln.lstrip()) for ln in lines if ln.strip()), default=0)
    return '\n'.join(ln[indent:] for ln in lines).strip('\n')


def component_files() -> list[Path]:
    return sorted(p for root in component_dirs() for p in root.rglob('*.html') if not p.name.startswith('_'))


def load() -> tuple[list[Component], list[Path]]:
    """Every documented component, and the files that carry no doc block."""
    found, undocumented = [], []
    for path in component_files():
        comp = _parse(path)
        if comp is None:
            undocumented.append(path)
        else:
            found.append(comp)
    order = {g: i for i, g in enumerate(GROUP_ORDER)}
    found.sort(key=lambda c: (order.get(c.group, len(order)), c.name))
    return found, undocumented


def grouped(components: list[Component]) -> list[tuple[str, list[Component]]]:
    groups: dict[str, list[Component]] = {}
    for comp in components:
        groups.setdefault(comp.group, []).append(comp)
    return list(groups.items())


def as_markdown(components: list[Component]) -> str:
    out = [
        '# Components',
        '',
        '> Generated by `python manage.py ui_catalogue` from the doc block at the top of each file in',
        '> `templates/cotton/` (this project and the foundub-ui package). Do not edit by hand. Rendered live at `/styleguide/`.',
        '',
        'Build every screen from these and nothing else. If a screen needs something that is not',
        'here, add a component (with its doc block and examples) instead of styling markup in the',
        'page. The component checks fail on inline `style=`, `<style>` blocks, arbitrary Tailwind values and',
        'raw controls outside `templates/cotton/`.',
        '',
    ]
    for group, comps in grouped(components):
        out += [f'## {group}', '']
        if group == GROUP_ORDER[0]:
            out += palette.as_markdown() + foundations.as_markdown()
        for c in comps:
            out += [f'### `<{c.tag}>` {c.name}', '', c.summary, '']
            if c.rules:
                out += [f'Rules: {c.rules}', '']
            if c.props:
                out += ['| Prop | Values |', '|---|---|']
                for p in c.props:
                    k, _s, v = p.partition(':')
                    out.append(f'| `{k.strip()}` | {v.strip().replace("|", "&#124;")} |')
                out.append('')
            if c.slots:
                out += ['Slots: ' + '; '.join(c.slots), '']
            for ex in c.examples:
                out += [f'*{ex.title}*', '', '```html', ex.source, '```', '']
    return '\n'.join(out).rstrip() + '\n'
