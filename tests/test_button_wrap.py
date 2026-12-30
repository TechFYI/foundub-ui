"""A button with `wrap` lets a long label take a second line."""
from django.template import engines
from django.test import SimpleTestCase
from django_cotton.compiler_regex import CottonCompiler


def render(source: str) -> str:
    return engines['django'].from_string(CottonCompiler().process(source)).render({})


class ButtonWrapTests(SimpleTestCase):
    def test_a_button_stays_on_one_line_without_wrap(self) -> None:
        html = render('<c-button size="sm">Open</c-button>')
        self.assertIn('whitespace-nowrap', html)
        self.assertIn('h-control-sm', html)

    def test_wrap_lets_the_label_take_a_second_line(self) -> None:
        html = render('<c-button size="sm" wrap>Open</c-button>')
        self.assertIn('whitespace-normal', html)
        self.assertIn('min-h-control-sm', html)
        self.assertNotIn('whitespace-nowrap', html)
