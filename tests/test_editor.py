"""c-form.editor in a real browser: making a list keeps the caret and replaces the paragraph.

e2e, 30 November 2026: type a line, click "Numbered list", keep typing. The caret
landed at the start of the item, so the result read "Second itemFirst item", and
on a paragraph the list nested as <p><ol>, which is invalid HTML. execCommand
loses the caret; the component puts it back by its offset in the text.

These tests drive headless Chromium through Playwright. Where Playwright or its
browser is not installed they are skipped, and say so.
"""
import os
import tempfile
import unittest
from pathlib import Path
from typing import TYPE_CHECKING

from django.template import Context, Template
from django.test import SimpleTestCase
from django.utils import translation
from django_cotton.compiler_regex import CottonCompiler

import foundub_ui

if TYPE_CHECKING:
    from playwright.sync_api import Page

try:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover  depends on the machine
    sync_playwright = None


def _page_html(value: str = '', headings: bool = True) -> str:
    source = '<c-form.editor id="ed" name="body" %s value="%s" />' % ('headings' if headings else '', value)
    with translation.override('en'):
        body = Template('{% load i18n %}' + CottonCompiler().process(source)).render(Context({}))
    alpine = (Path(foundub_ui.__file__).resolve().parent / 'static/foundub_ui/vendor/alpine.min.js').read_text()
    return f'<!doctype html><html><body>{body}<script>{alpine}</script></body></html>'


class EditorListTests(SimpleTestCase):

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        if sync_playwright is None:
            raise unittest.SkipTest('Playwright is not installed')
        cls._pw = sync_playwright().start()
        try:
            cls._browser = cls._pw.chromium.launch()
        except PlaywrightError as exc:
            cls._pw.stop()
            raise unittest.SkipTest(f'No Chromium for Playwright: {exc}') from exc
        cls._dir = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._browser.close()
        cls._pw.stop()
        cls._dir.cleanup()
        super().tearDownClass()

    def _open(self, value: str = '', headings: bool = True) -> "Page":
        path = os.path.join(self._dir.name, f'{self._testMethodName}.html')
        Path(path).write_text(_page_html(value, headings))
        page = self._browser.new_page()
        self.addCleanup(page.close)
        page.goto(Path(path).as_uri())
        return page

    def _html(self, page: "Page") -> str:
        return page.eval_on_selector('#ed', 'e => e.innerHTML')

    def test_the_caret_stays_at_the_end_of_the_line(self) -> None:
        for headings in (True, False):
            for button, tag in (('Numbered list', 'ol'), ('Bulleted list', 'ul')):
                with self.subTest(headings=headings, button=button):
                    page = self._open(headings=headings)
                    page.click('#ed')
                    page.keyboard.type('First item')
                    page.click(f'button[aria-label="{button}"]')
                    page.keyboard.type(' end')
                    page.keyboard.press('Enter')
                    page.keyboard.type('Second item')
                    self.assertEqual(self._html(page), f'<{tag}><li>First item end</li><li>Second item</li></{tag}>')
                    self.assertEqual(page.eval_on_selector('textarea[name=body]', 'e => e.value'),
                                     self._html(page))

    def test_the_list_replaces_the_paragraph(self) -> None:
        page = self._open('<p>Existing line</p>')
        page.click('#ed p')
        page.keyboard.press('End')
        page.click('button[aria-label="Numbered list"]')
        page.keyboard.type(' more')
        self.assertEqual(self._html(page), '<ol><li>Existing line more</li></ol>')

    def test_a_typed_number_goes_and_the_rest_of_the_document_stays(self) -> None:
        page = self._open('<h2>Article 1</h2><p>1. Typed number</p><p>Last</p>')
        page.click('#ed p >> nth=0')
        page.keyboard.press('End')
        page.click('button[aria-label="Numbered list"]')
        page.keyboard.type('X')
        self.assertEqual(self._html(page), '<h2>Article 1</h2><ol><li>Typed numberX</li></ol><p>Last</p>')

    def test_a_list_toggled_off_becomes_a_paragraph_with_the_caret_kept(self) -> None:
        page = self._open('<p>Dear Anna,</p><ul><li>Start Monday</li><li>Bring ID</li></ul><p>Bye</p>',
                          headings=False)
        page.click('#ed li >> nth=1')
        page.keyboard.press('End')
        page.click('button[aria-label="Bulleted list"]')
        page.keyboard.type('X')
        self.assertEqual(self._html(page),
                         '<p>Dear Anna,</p><ul><li>Start Monday</li></ul><p>Bring IDX</p><p>Bye</p>')
