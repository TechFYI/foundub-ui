"""The detail under a table row stays in view when the table scrolls sideways.

The layout itself lives in the browser; this test pins the classes that do it.
"""
from pathlib import Path

from django.test import SimpleTestCase

import foundub_ui

COTTON = Path(foundub_ui.__file__).resolve().parent / 'templates/cotton'


class RowDetailWidthTests(SimpleTestCase):
    def test_the_detail_is_capped_and_sticks_to_the_left(self) -> None:
        self.assertIn('<div class="sticky left-4 max-w-[calc(100cqw-2rem)]">', (COTTON / 'table/row.html').read_text())
