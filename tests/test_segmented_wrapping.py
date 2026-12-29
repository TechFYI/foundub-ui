"""A segmented control wider than its place wraps instead of being cut off.

The layout itself lives in the browser; this test pins the class that does it.
"""
from pathlib import Path

from django.test import SimpleTestCase

import foundub_ui

COTTON = Path(foundub_ui.__file__).resolve().parent / 'templates/cotton'


class SegmentedWrappingTests(SimpleTestCase):
    def test_options_move_to_a_next_line(self) -> None:
        self.assertIn(' relative flex-wrap items-center', (COTTON / 'segmented.html').read_text())
