"""A dialog with `note_wrap` gives its footer note a line of its own on a phone."""
from django.template import engines
from django.test import SimpleTestCase
from django_cotton.compiler_regex import CottonCompiler


def render(props: str) -> str:
    source = (
        f'<c-dialog id="d" title="Send" {props}><c-slot name="note">Sent on working days</c-slot>'
        '<c-slot name="footer"><button>Send</button></c-slot></c-dialog>'
    )
    return engines['django'].from_string(CottonCompiler().process(source)).render({})


class DialogNoteWrapTests(SimpleTestCase):
    def test_the_note_is_one_cut_off_line_without_note_wrap(self) -> None:
        html = render('')
        self.assertIn('flex-1 truncate', html)
        self.assertNotIn('max-sm:', html[html.index('<footer'):])

    def test_note_wrap_puts_the_note_above_the_buttons_on_a_phone(self) -> None:
        html = render('note_wrap')
        self.assertIn('max-sm:flex-wrap', html)
        self.assertIn('max-sm:basis-full sm:truncate', html)
