"""A surface draws its edge inside its box, so a container that scrolls or clips keeps it.

A ring is a shadow outside the box: the first scrolling wrapper around a card cut it off.
"""
from django.template import engines
from django.test import SimpleTestCase
from django_cotton.compiler_regex import CottonCompiler

from foundub_ui.checks import outside_edges


def render(source: str) -> str:
    return engines['django'].from_string(CottonCompiler().process(source)).render({})


class EdgeRuleTests(SimpleTestCase):
    def test_a_ring_around_a_surface_is_reported(self) -> None:
        for classes in ('rounded-xl ring-1 ring-border', 'rounded-lg ring-2 ring-accent',
                        'rounded-xl {% if x %}ring-2{% else %}ring-1{% endif %}',
                        'rounded-xl data-selected:ring-2 data-selected:ring-accent',
                        'rounded-xl shadow-xs ring-1 {% if x %}shadow-lg{% endif %}',
                        'rounded-xl border hover:-translate-y-px',
                        'rounded-xl border has-focus-visible:outline-offset-2'):
            with self.subTest(classes=classes):
                self.assertEqual(len(outside_edges(f'<div class="{classes}"></div>')), 1)

    def test_what_nothing_clips_is_left_alone(self) -> None:
        for classes in ('rounded-xl border border-border', 'rounded-full ring-2 ring-surface',
                        'rounded-xl focus-visible:ring-2', 'rounded-xl ring-1 ring-inset ring-accent',
                        'rounded-lg shadow-lg ring-1 ring-border',
                        'rounded-xl border has-focus-visible:-outline-offset-2',
                        'rounded-full focus-visible:outline-offset-2'):
            with self.subTest(classes=classes):
                self.assertEqual(outside_edges(f'<div class="{classes}"></div>'), [])

    def test_cards_rows_and_stats_draw_a_border(self) -> None:
        for source in ('<c-card title="Card">x</c-card>', '<c-list label="Rows"><c-list.row>x</c-list.row></c-list>',
                       '<c-stat label="Placements" value="4" />'):
            with self.subTest(source=source):
                html = render(source)
                self.assertIn('border-border', html)
                self.assertNotIn('ring-border', html)
