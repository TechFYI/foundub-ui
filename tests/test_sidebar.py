"""The sidebar's groups open from the first paint (shell/sidebar.html, shell/nav_item.html)."""
from django.template import Context, Template
from django.test import SimpleTestCase
from django_cotton.compiler_regex import CottonCompiler

_compiler = CottonCompiler()


def render(source: str, **context: object) -> str:
    return Template('{% load i18n %}' + _compiler.process(source)).render(Context(context))


class SidebarGroupFirstPaintTests(SimpleTestCase):
    """A sidebar group holding the current page is open from the first paint (product
    owner, 9 October 2026). Alpine loads deferred, so what it does arrives after the
    page has painted once; the group used to paint closed and then open itself on
    every page load. The sidebar now marks the current page from an inline script
    right after the <aside>, which opens the group in the markup before Alpine runs.
    The marking itself is JavaScript; these pin the markup it relies on."""

    def sidebar(self) -> str:
        return render('''
<c-shell.sidebar name="Acme Staffing">
  <c-shell.nav-group>
    <c-shell.nav-item icon="briefcase" label="Jobs">
      <c-shell.nav-item sub href="/jobs/" label="All jobs" />
      <c-shell.nav-item sub href="/jobs/?status=archived" label="Archived jobs" />
    </c-shell.nav-item>
  </c-shell.nav-group>
</c-shell.sidebar>''')

    def test_the_sidebar_marks_the_current_page_before_alpine(self) -> None:
        html = self.sidebar()
        aside_end = html.index('</aside>')
        call = html.index('window.uiSidebarMark(document.currentScript.previousElementSibling)')
        self.assertGreater(call, aside_end)
        # Nothing but whitespace between the aside and the script, so previousElementSibling is it.
        self.assertEqual(html[aside_end + len('</aside>'):call].strip(), '<script>')

    def test_a_group_carries_what_the_first_mark_opens(self) -> None:
        html = self.sidebar()
        # The items the mark un-cloaks, and an aria-expanded the chevron reads before Alpine sets it.
        self.assertRegex(html, r'<div id="nav-jobs-items" data-nav-items[^>]*x-cloak')
        self.assertIn('aria-expanded="false" x-bind:aria-expanded="open.toString()"', html)
        # The chevron no longer turns from a class Alpine adds after load.
        self.assertNotIn("x-bind:class=\"open && 'rotate-180'\"", html)
        self.assertIn('in-aria-expanded:rotate-180', html)

    def test_an_open_group_renders_open(self) -> None:
        html = render('''
<c-shell.nav-item icon="briefcase" label="Jobs" open>
  <c-shell.nav-item sub href="/jobs/" label="All jobs" />
</c-shell.nav-item>''')
        self.assertIn('aria-expanded="true"', html)
        self.assertNotRegex(html, r'<div id="nav-jobs-items"[^>]*x-cloak')
