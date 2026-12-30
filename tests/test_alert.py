"""The action slot of an alert wraps (alert.html)."""
from django.template import Context, Template
from django.test import SimpleTestCase
from django_cotton.compiler_regex import CottonCompiler

_compiler = CottonCompiler()


class AlertActionTests(SimpleTestCase):
    """Two buttons and a form in the action slot pushed a phone screen sideways: the row
    kept its full width. It now stays within the alert and wraps."""

    def test_the_actions_wrap_within_the_alert(self) -> None:
        source = ('<c-alert>Read it first.<c-slot name="action"><c-button size="sm">All that wait</c-button>'
                  '<c-button size="sm">Approve</c-button></c-slot></c-alert>')
        html = Template(_compiler.process(source)).render(Context({}))
        row = html[:html.index('All that wait')].rsplit('<div class="', 1)[1].split('"', 1)[0].split()
        self.assertIn('flex-wrap', row)
        self.assertIn('max-w-full', row)
