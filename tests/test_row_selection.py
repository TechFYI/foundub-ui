"""A clickable table row must not open its page when the click ends a text selection.

Support ST-20261013-8HBT1Y / #1198: dragging over a reference number in a list row ended in a click
on the row, which navigated away, so nothing in a list could be copied. The behaviour itself lives in
the browser (ui.js, uiRowOpen); these tests pin that the row uses it and that it keeps the guards.
"""
from pathlib import Path

from django.test import SimpleTestCase

import foundub_ui

ROOT = Path(foundub_ui.__file__).resolve().parent


class RowSelectionTests(SimpleTestCase):
    def test_the_row_goes_through_uirowopen_and_never_navigates_by_itself(self) -> None:
        row = (ROOT / 'templates/cotton/table/row.html').read_text()
        self.assertIn('uiRowOpen($event', row)
        self.assertNotIn('window.location.assign', row)

    def test_uirowopen_skips_only_a_selection_made_by_dragging(self) -> None:
        js = (ROOT / 'static/foundub_ui/ui.js').read_text()
        start = js.index('window.uiRowOpen = function')
        body = js[start:js.index('x-data="uiScrollEdges"', start)]
        self.assertIn('dragged && sel && !sel.isCollapsed', body)
        self.assertIn('e.detail > 1', body)

    def test_a_middle_click_reaches_uirowopen_too(self) -> None:
        row = (ROOT / 'templates/cotton/table/row.html').read_text()
        self.assertIn('@auxclick="uiRowOpen($event', row)
