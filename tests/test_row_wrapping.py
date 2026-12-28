"""A long chip or many buttons in a list row stay inside their own column.

The columns have a fixed width, so without wrapping a long label runs under the buttons.
The layout itself lives in the browser; these tests pin the classes that do it.
"""
from pathlib import Path

from django.test import SimpleTestCase

import foundub_ui

COTTON = Path(foundub_ui.__file__).resolve().parent / 'templates/cotton'


class RowWrappingTests(SimpleTestCase):
    def test_a_chip_wraps_inside_the_trailing_column(self) -> None:
        row = (COTTON / 'list/row.html').read_text()
        self.assertIn('*:max-w-full *:whitespace-normal', row)

    def test_buttons_move_to_a_next_line(self) -> None:
        row = (COTTON / 'list/row.html').read_text()
        self.assertIn('{{ actions_width }} shrink-0 flex-wrap', row)

    def test_the_tooltip_survives_a_swap_that_took_it_away(self) -> None:
        self.assertIn('this.$refs.tip?.hidePopover()', (COTTON / 'tooltip.html').read_text())
