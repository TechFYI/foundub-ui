"""The component library's checks, for the library's own tests and for host projects.

A host project subclasses the checks it wants and sets what is its own:

    from foundub_ui import checks

    class GuardTests(checks.GuardChecks):
        exempt = (re.compile(r'(^|/)emails?/'),)
        legacy_list = BASE_DIR / 'ui' / 'legacy_templates.txt'

What the checks hold, so every Foundub screen stays on the same components:

    CatalogueChecks     every component has a doc block and an example that renders
    GuardChecks         no template styles itself (no style=, <style>, arbitrary value, raw
                        control, Bootstrap, emoji); a legacy list that may only shrink
    ColourChecks        every colour class is a token, never a raw Tailwind scale
    TypeChecks          large type is a named style; every style and space is used
    TokenChecks         the tokens point at the palette and meet their contrast (library only)
    LabelInkChecks      initials on a label colour stay readable (library only)
    SyncChecks          hx-sync="this:drop" does not leak into the children
    EdgeChecks          a surface draws its edge inside its box, so no container cuts it off

The checks scan `base_dir` (default: settings.BASE_DIR). Files under `.claude/` are skipped:
agent worktrees are full copies of the repository.
"""
import re
from collections.abc import Iterator
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import SimpleTestCase

from foundub_ui import catalogue
from foundub_ui.views import render_example

PACKAGE_DIR = Path(__file__).resolve().parent

CHECKS = [
    ('inline style', re.compile(r'\sstyle\s*=\s*["\'](?!\s*--)', re.I)),
    ('<style> block', re.compile(r'<style[\s>]', re.I)),
    ('arbitrary Tailwind value', re.compile(r'class\s*=\s*"[^"]*\b[\w:-]+-\[[^\]]+\]', re.I)),
    ('raw control (use a component)', re.compile(r'<(button|select|textarea|table)[\s>]', re.I)),
    ('raw input (use a component)', re.compile(r'<input(?![^>]*type=["\']hidden)', re.I)),
    ('inline event handler (use Alpine or ui.js)', re.compile(r'\son(click|change|submit|input|keyup|keydown|load)\s*=', re.I)),
    ('external script (vendor it in ui/static)', re.compile(r'<script[^>]+src=["\']https?://', re.I)),
    ('emoji (use <c-icon>)', re.compile('[\U0001F300-\U0001FAFF☀-➿]')),
    ('Bootstrap JS attribute', re.compile(r'\sdata-(bs-[\w-]+|toggle|dismiss)\s*=', re.I)),
    ('Bootstrap asset', re.compile(r'(src|href)=["\'][^"\']*bootstrap', re.I)),
    ('old base (extend templates/layouts/*)', re.compile(
        r'\{%\s*extends\s+["\'](base|_foundub_base|base_careerpage|prompts/base|sourcing/base)\.html["\']')),
    ('Bootstrap class', re.compile(
        r'class\s*=\s*"[^"]*(?<![\w:-])('
        r'btn|btn-[a-z-]+|form-control|form-select|form-check[\w-]*|form-label|input-group[\w-]*'
        r'|d-(?:flex|none|block|inline[\w-]*|grid)|col-(?:sm-|md-|lg-|xl-)?\d+|container-fluid'
        r'|modal(?:-[a-z]+)?|card-(?:body|header|footer|title)|dropdown-(?:menu|item|toggle)'
        r'|nav-(?:tabs|pills|link|item)|alert-[a-z]+|badge|table-(?:striped|hover|bordered|responsive)'
        r'|text-(?:muted|end|start)|fw-[a-z]+|me-\d|ms-\d|offcanvas[\w-]*|spinner-border'
        r')(?![\w-])', re.I)),
]




TAILWIND_FAMILIES = {
    'slate', 'gray', 'zinc', 'neutral', 'stone', 'red', 'orange', 'amber', 'yellow', 'lime',
    'green', 'emerald', 'teal', 'cyan', 'sky', 'blue', 'indigo', 'violet', 'purple', 'fuchsia',
    'pink', 'rose', 'mauve', 'olive', 'mist', 'taupe',
}
COLOUR_UTILITY = re.compile(
    r'(?<![\w/-])(?:[\w\[\]&*>@.-]+:)*'
    r'(?:bg|text|border(?:-[xytrblse])?|ring-offset|ring|inset-ring|fill|stroke|outline|divide'
    r'|from|to|via|shadow|inset-shadow|drop-shadow|text-shadow|accent|caret|decoration|placeholder)'
    r'-([a-z]+(?:-[a-z]+)*?)(?:-(50|[1-9]00|950|450))?(?:/\d+)?(?![\w-])')
NOT_A_COLOUR = {'transparent', 'current', 'inherit'}



FONT_SIZE = re.compile(r'(?<![\w/-])(?:[\w\[\]&*>@.-]+:)*text-(base|lg|xl|[2-9]xl)(?:/\d+)?(?![\w-])')
FONT_SIZE_EXEMPT = {
    'templates/cotton/avatar.html',  # initials scale with the avatar (size-16 carries text-xl)
}
_DOC_BLOCK = re.compile(r'\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}', re.S)

# A ring is a shadow outside the box: a container that scrolls or clips cuts it off.
_CLASS_ATTR = re.compile(r'\bclass\s*=\s*"((?:\{%.*?%\}|\{\{.*?\}\}|[^"])*)"', re.S)
_SURFACE = re.compile(r'(?<![\w-])rounded(?:-(?:md|lg|xl|2xl|3xl))?(?![\w-])')
# Dialogs, menus and popovers float in the top layer, where nothing clips them.
_FLOATS = re.compile(r'(?<![\w-])shadow-(?:lg|xl|2xl)(?![\w-])')
_RESTS = re.compile(r'(?<![\w-])shadow-(?:xs|sm)(?![\w-])')
_LIFT = re.compile(r'(?<![\w-])(?:group-)?hover:-translate-y')
_FOCUS_OUT = re.compile(r'(?<![\w-])(?:[\w-]+:)+outline-offset-[1-9]')
_CARD = re.compile(r'(?<![\w-])rounded-(?:xl|2xl|3xl)(?![\w-])')
_RING = re.compile(r'(?<![\w-])((?:[\w-]+:)*)ring-[12](?![\w/-])')


def outside_edges(source: str) -> list[str]:
    """The class lists in `source` with which a container can cut off the edge of a surface.

    That is a resting ring outside the box, a lift on hover, or a focus outline outside a card.
    A focus ring is left alone, and so is a ring that says `ring-inset` with the same prefix.
    """
    found = []
    for match in _CLASS_ATTR.finditer(_DOC_BLOCK.sub('', source)):
        classes = match.group(1)
        if not _SURFACE.search(classes) or (_FLOATS.search(classes) and not _RESTS.search(classes)):
            continue
        words = set(classes.split())
        if _LIFT.search(classes) or (_CARD.search(classes) and _FOCUS_OUT.search(classes)):
            found.append(' '.join(classes.split()))
            continue
        for ring in _RING.finditer(classes):
            prefix = ring.group(1)
            if 'focus' not in prefix and 'ring-inset' not in words and f'{prefix}ring-inset' not in words:
                found.append(' '.join(classes.split()))
                break
    return found


class Scan(SimpleTestCase):
    """Where to look. Set these on the test class."""

    base_dir: Path = Path(getattr(settings, 'BASE_DIR', '.'))
    #: Paths (relative, posix) that are not browser pages, so the component layer does not apply.
    exempt: tuple[re.Pattern[str], ...] = ()
    #: One template path per line; may only shrink. None means no legacy list.
    legacy_list: Path | None = None
    #: Directories (relative to base_dir) skipped when looking for sources.
    skip_dirs: tuple[str, ...] = ('docs/', 'e2e/', '.venv/', 'node_modules/', 'staticfiles/', 'static/', 'locale/')
    #: Python directories skipped for the colour and type checks (CSS selectors for other sites).
    skip_py: tuple[str, ...] = ('scrapers/',)
    #: Single files skipped by those checks (a test module that quotes forbidden classes).
    skip_files: tuple[str, ...] = ()

    def walk(self, pattern: str) -> Iterator[Path]:
        for path in self.base_dir.rglob(pattern):
            parts = path.relative_to(self.base_dir).parts
            if not any(part == 'node_modules' or part.startswith(('.venv', '.claude')) for part in parts):
                yield path

    def project_templates(self) -> list[str]:
        out = []
        for path in self.walk('*.html'):
            rel = path.relative_to(self.base_dir).as_posix()
            if '/templates/' not in '/' + rel or rel.startswith(('staticfiles/', 'docs/')):
                continue
            out.append(rel)
        return sorted(out)

    def is_exempt(self, rel: str) -> bool:
        return any(rx.search(rel) for rx in self.exempt)

    def read(self, rel: str) -> str:
        return (self.base_dir / rel).read_text(encoding='utf-8', errors='replace')

    def colour_sources(self) -> Iterator[str]:
        """Every file whose classes reach a page: templates, page scripts and Python that builds markup."""
        for rel in self.project_templates():
            if not self.is_exempt(rel):
                yield rel
        for path in sorted(self.walk('*.js')):
            rel = path.relative_to(self.base_dir).as_posix()
            if (not rel.startswith(self.skip_dirs) and '/static/' in '/' + rel
                    and '/vendor/' not in rel and not rel.endswith('.min.js')):
                yield rel
        for path in sorted(self.walk('*.py')):
            rel = path.relative_to(self.base_dir).as_posix()
            if (not rel.startswith(self.skip_dirs + self.skip_py) and '/migrations/' not in rel
                    and rel not in self.skip_files):
                yield rel

    def violations(self, rel: str) -> list[str]:
        if rel.startswith(('templates/cotton/', 'templates/layouts/')):
            checks = [c for c in CHECKS if not c[0].startswith(('raw ', 'inline event'))]
        else:
            checks = CHECKS
        # Doc blocks quote examples; they are not markup.
        text = _DOC_BLOCK.sub('', self.read(rel))
        return [name for name, rx in checks if rx.search(text)]

    def legacy(self) -> set[str]:
        if self.legacy_list is None or not self.legacy_list.exists():
            return set()
        return {line.strip() for line in self.legacy_list.read_text().splitlines()
                if line.strip() and not line.startswith('#')}


# Import this module, not its classes (`from foundub_ui import checks`), and subclass
# `checks.GuardChecks`: a class imported by name into a test module is collected, and run,
# once more as itself.

class CatalogueChecks(Scan):
    def test_every_component_has_a_doc_block(self) -> None:
        _components, undocumented = catalogue.load()
        self.assertEqual(undocumented, [], 'Add an @component doc block to these files')

    def test_every_component_has_an_example_that_renders(self) -> None:
        components, _ = catalogue.load()
        self.assertTrue(components)
        for comp in components:
            self.assertTrue(comp.examples, f'{comp.tag} has no @example')
            for ex in comp.examples:
                with self.subTest(component=comp.tag, example=ex.title):
                    html = render_example(ex.source)
                    self.assertNotIn('<c-', html, 'an unknown component tag survived rendering')

    def test_named_slots_are_declared_in_c_vars(self) -> None:
        # A component sees the page's context. An optional slot that is not declared
        # in <c-vars> falls back to a page variable of the same name (a page with
        # `{% url ... as action %}` printed its URL in <c-state>).
        components, _ = catalogue.load()
        missing = []
        for comp in components:
            src = comp.path.read_text(encoding='utf-8')
            m = re.search(r'<c-vars([^>]*?)\s*/?>', src)
            attrs = m.group(1) if m else ''
            for slot in comp.slots:
                name = slot.split(':')[0].strip().split()[0]
                if name in ('default', '(none)') or not re.fullmatch(r'[a-z_]\w*', name):
                    continue
                if not re.search(r'(^|\s)' + name + r'(=|\s|$)', attrs):
                    missing.append(f'{comp.tag}: {name}')
        self.assertEqual(missing, [], 'Declare these slots in <c-vars> with name=""')

    def test_the_generated_reference_is_current(self) -> None:
        call_command('ui_catalogue', check=True)


class FilterBarChecks(Scan):
    """With a target the bar sits inside the region a search replaces, so the search box is
    kept across the swap (hx-preserve) instead of being rebuilt from the request's text.
    That needs an id; without one the letters vanish again."""

    def test_with_a_target_the_search_box_is_preserved(self) -> None:
        html = render_example('<c-filter-bar id="f" target="#r" q="programma " />')
        self.assertRegex(html, r'<div id="f-search" hx-preserve="true"[^>]*>\s*<span[^>]*x-data')
        self.assertIn('id="f-q"', html)
        self.assertIn('value="programma "', html)

    def test_without_a_target_nothing_is_preserved(self) -> None:
        html = render_example('<c-filter-bar id="f" q="planner" />')
        self.assertNotIn('hx-preserve', html)
        self.assertNotIn('hx-get', html)
        self.assertIn('id="f-q"', html)

    def test_every_bar_with_a_target_has_an_id(self) -> None:
        tag = re.compile(r'<c-filter-bar\b[^>]*>', re.S)
        for rel in self.project_templates():
            for m in tag.finditer(self.read(rel)):
                if re.search(r'\starget=', m.group(0)):
                    with self.subTest(template=rel):
                        self.assertRegex(m.group(0), r'\sid="[^"{]',
                                         'give c-filter-bar an id when it has a target')


class GuardChecks(Scan):
    def test_no_template_styles_itself(self) -> None:
        listed = self.legacy()
        failures, stale = [], []
        for rel in self.project_templates():
            if self.is_exempt(rel):
                continue
            found = self.violations(rel)
            if found and rel not in listed:
                failures.append(f'{rel}: {", ".join(found)}')
            if not found and rel in listed:
                stale.append(rel)
        self.assertEqual(failures, [], 'Build these from components (COMPONENTS.md)')
        self.assertEqual(stale, [], 'These pass now: remove them from the legacy list')

    def test_no_multiline_hash_comment(self) -> None:
        # Django's {# #} only works on one line; across lines it renders as visible text.
        # Use {% comment %} instead.
        bad = [rel for rel in self.project_templates()
               if re.search(r'\{#(?:(?!#\}).)*\n', self.read(rel))]
        self.assertEqual(bad, [], 'Multi-line {# #} renders as text: use {% comment %}')

    def test_legacy_list_names_real_files(self) -> None:
        missing = sorted(p for p in self.legacy() if not (self.base_dir / p).exists())
        self.assertEqual(missing, [], 'Deleted templates must leave the legacy list too')


class ColourChecks(Scan):
    def test_every_colour_class_is_a_token(self) -> None:
        from foundub_ui import palette
        allowed = palette.names() | NOT_A_COLOUR
        raw = TAILWIND_FAMILIES | palette.families()
        roots = {t.split('-')[0] for t in allowed}
        found = []
        for rel in self.colour_sources():
            for m in COLOUR_UTILITY.finditer(self.read(rel)):
                name, shade = m.group(1), m.group(2)
                if shade or (name not in allowed and (name in raw or name.split('-')[0] in roots)):
                    found.append(f'{rel}: {m.group(0)}')
        self.assertEqual(sorted(set(found)), [],
                         'Use a colour token (/styleguide/#colours, tokens.css), not a raw scale')


class TokenChecks(SimpleTestCase):
    def test_every_token_points_at_the_palette_and_says_what_it_is_for(self) -> None:
        from foundub_ui import palette
        families = palette.load()
        tokens = palette.tokens()
        self.assertTrue({'zinc', 'brand', 'red', 'amber', 'violet'} <= {f.name for f in families})
        self.assertTrue({'surface', 'fg', 'border', 'primary', 'danger', 'focus'} <= {t.name for t in tokens})
        for family in families:
            with self.subTest(family=family.name):
                self.assertTrue(family.meaning, 'say what the family is for after @family')
        for token in tokens:
            with self.subTest(token=token.name):
                self.assertTrue(token.meaning, 'say what the token means in the comment after it')
                self.assertTrue(token.group, 'put the token under an @group')
        by = {t.name: t.shade for t in tokens}
        self.assertGreaterEqual(by['badge'].on_white, 4.5, 'white text on the count badge')
        for name in ('fg', 'fg-muted', 'fg-subtle', 'primary', 'danger-fg', 'waiting-fg', 'priority-fg',
                     'done-fg', 'info-fg', 'early-fg', 'ai-fg'):
            self.assertGreaterEqual(by[name].on_white, 4.5, f'{name} is text: 4.5:1 on white')
        self.assertGreaterEqual(by['border-strong'].on_white, 3, 'a control edge needs 3:1')


class TypeChecks(Scan):
    #: Where the styles may also be used: the package's templates, when a host scans its own.
    extra_roots: tuple[Path, ...] = (PACKAGE_DIR,)
    #: Tokens that nothing in this project uses on purpose (another project's screens do).
    host_only: frozenset[str] | set[str] = frozenset()

    def test_large_type_is_a_named_style(self) -> None:
        found = []
        for rel in self.colour_sources():
            if rel in FONT_SIZE_EXEMPT:
                continue
            found += [f'{rel}: {m.group(0)}' for m in FONT_SIZE.finditer(self.read(rel))]
        self.assertEqual(sorted(set(found)), [],
                         'Use a text style (text-title, text-number, text-section; /styleguide/#typography)')

    def test_every_style_and_space_is_used(self) -> None:
        # Tailwind only builds a utility it finds in a template; the styleguide renders them by
        # name, so one that nothing else uses would show up there as unstyled text.
        from foundub_ui import foundations
        texts = [self.read(rel) for rel in self.colour_sources()]
        for root in self.extra_roots:
            if root != self.base_dir:
                texts += [p.read_text(encoding='utf-8', errors='replace')
                          for ext in ('*.html', '*.js') for p in root.rglob(ext)]
        text = '\n'.join(texts)
        unused = [f'text-{s.name}' for s in foundations.text_styles()
                  if not re.search(rf'(?<![\w-])text-{s.name}(?![\w-])', text)]
        unused += [f'--spacing-{s.name}' for s in foundations.spaces()
                   if not re.search(rf'(?<![\w/-])(?:[\w-]+:)*-?(?:p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap|gap-x|gap-y|h|w|size|min-h)'
                                 rf'-{s.name}(?![\w-])', text)]
        unused = [u for u in unused if u not in self.host_only]
        self.assertEqual(unused, [], 'Use it, or drop it from tokens.css')


class LabelInkChecks(SimpleTestCase):
    """A label colour can be anything; the initials on it must stay readable."""

    def test_light_colours_get_dark_ink_and_dark_colours_white(self) -> None:
        from foundub_ui.templatetags.ui_ink import label_ink_for
        for colour in ('#99ff99', '#ccff33', '#ffff00', '#ffffff', '#9acd32'):
            self.assertEqual(label_ink_for(colour), 'fg', colour)
        for colour in ('#000000', '#0f766e', '#b45309', '#1e3a8a', '#7c3aed'):
            self.assertEqual(label_ink_for(colour), 'white', colour)

    def test_the_chosen_ink_reaches_4_5_to_1_on_every_grey(self) -> None:
        from foundub_ui import palette
        from foundub_ui.templatetags.ui_ink import _fg_luminance, label_ink_for
        fg = _fg_luminance()
        for v in range(0, 256, 5):
            colour = f'#{v:02x}{v:02x}{v:02x}'
            lum = palette._luminance(palette._linear_rgb(colour))
            ink = 1.0 if label_ink_for(colour) == 'white' else fg
            self.assertGreaterEqual(palette.contrast(lum, ink), 4.5, colour)

    def test_avatar_renders_the_ink(self) -> None:
        html = render_example('<c-avatar name="Anna Wit" label_color="#99ff99" />'
                              '<c-avatar name="Jane Doe" label_color="#0f766e" />')
        first, second = html.split('Jane Doe', 1)
        self.assertIn('text-fg', first)
        self.assertNotIn('text-white', first)
        self.assertIn('text-white', second)

    def test_the_browser_twin_uses_the_same_fg(self) -> None:
        from foundub_ui.templatetags.ui_ink import _fg_luminance
        js = (PACKAGE_DIR / 'static' / 'foundub_ui' / 'ui.js').read_text(encoding='utf-8')
        m = re.search(r'var FG_LUMINANCE = ([\d.]+);', js)
        self.assertIsNotNone(m, 'ui.js lost FG_LUMINANCE')
        assert m is not None
        self.assertAlmostEqual(float(m.group(1)), _fg_luminance(), places=4,
                               msg='--color-fg changed: update FG_LUMINANCE in foundub_ui/static/foundub_ui/ui.js')


class SyncChecks(Scan):
    """htmx 2 inherits hx-sync. A list that polls itself with hx-sync="this:drop" passed
    that rule to every button in its rows, so a row action was dropped without a word while
    a poll was on its way. The drop rule belongs to the poll alone: such an element also
    says hx-disinherit="hx-sync", and a button that swaps the list names its own."""

    # Only drop: a form's this:replace is meant for its fields (a newer keystroke
    # replaces the older search), which is exactly what they inherit it for.
    TAG = re.compile(r'<[^<>]*\bhx-sync="this:drop"[^<>]*>', re.S)

    def test_a_self_syncing_element_does_not_pass_its_sync_on(self) -> None:
        offenders = []
        for rel in self.project_templates():
            for tag in self.TAG.findall(self.read(rel)):
                if not re.search(r'\bhx-disinherit="[^"]*\b(hx-sync|\*)', tag):
                    offenders.append(rel)
        self.assertEqual(offenders, [], 'add hx-disinherit="hx-sync" next to hx-sync="this:drop"')



class EdgeChecks(Scan):
    def test_no_surface_draws_its_edge_outside_its_box(self) -> None:
        found = [f'{rel}: {classes[:120]}' for rel in self.project_templates() if not self.is_exempt(rel)
                 for classes in outside_edges(self.read(rel))]
        self.assertEqual(found, [], 'A container that scrolls or clips cuts this off. Edge: `border border-border`, not a '
                                    'ring; no `hover:-translate-y`; focus inside with `-outline-offset-2`')
