"""Nothing in a shared component is wider than a phone (alert, page header, stepper)."""
from django.template import Context, Template
from django.test import SimpleTestCase
from django_cotton.compiler_regex import CottonCompiler

_compiler = CottonCompiler()


def _render(source: str) -> str:
    return Template(_compiler.process(source)).render(Context({'steps': ['One', 'Two']}))


def _classes_before(html: str, text: str, tag: str) -> list[str]:
    return html[:html.index(text)].rsplit(f'<{tag} class="', 1)[1].split('"', 1)[0].split()


class PhoneWidthTests(SimpleTestCase):
    def test_a_long_button_in_an_alert_may_take_a_second_line(self) -> None:
        html = _render('<c-alert>Read it.<c-slot name="action"><c-button size="sm">Back to my own account'
                       '</c-button></c-slot></c-alert>')
        row = _classes_before(html, 'Back to my own account', 'div')
        self.assertIn('max-sm:[&_:is(a,button)]:whitespace-normal', row)
        self.assertIn('max-sm:[&_:is(a,button)]:h-auto', row)

    def test_the_header_actions_stay_within_the_header(self) -> None:
        html = _render('<c-page-header title="Jobs"><c-slot name="actions"><c-button>Add</c-button></c-slot>'
                       '</c-page-header>')
        row = _classes_before(html, 'Add', 'div')
        self.assertIn('max-w-full', row)
        self.assertIn('flex-wrap', row)

    def test_the_horizontal_steps_wrap_on_a_phone(self) -> None:
        html = _render('<c-stepper :steps="steps" current="1" />')
        self.assertIn('max-sm:flex-wrap', _classes_before(html, 'One', 'ol'))
        self.assertIn('max-sm:hidden', html)

    def test_the_actions_of_a_section_go_under_its_title(self) -> None:
        html = _render('<c-section title="Talents"><c-slot name="actions"><c-button>Attach</c-button></c-slot>'
                       '</c-section>')
        row = _classes_before(html, 'Attach', 'div')
        self.assertIn('flex-wrap', row)
        self.assertIn('max-w-full', row)

    def test_the_by_column_of_a_timeline_row_goes_under_the_fact(self) -> None:
        html = _render('<c-timeline.item time="10:00" fact="Approached" by="person" by_name="Jane" />')
        self.assertIn('max-sm:flex-wrap', html)
        self.assertIn('max-sm:w-full', html)

    def test_the_footer_buttons_of_a_dialog_wrap(self) -> None:
        html = _render('<c-dialog id="d" title="Report"><c-slot name="footer"><c-button>Download</c-button>'
                       '</c-slot></c-dialog>')
        self.assertIn('flex-wrap', _classes_before(html, 'Download', 'footer'))

    def test_the_actions_and_footer_of_a_card_wrap(self) -> None:
        html = _render('<c-card title="Must-haves"><c-slot name="actions"><c-button>Add</c-button></c-slot>'
                       '<c-slot name="footer"><c-button>Save</c-button></c-slot></c-card>')
        self.assertIn('flex-wrap', _classes_before(html, 'Add', 'header'))
        self.assertIn('flex-wrap', _classes_before(html, 'Save', 'footer'))

    def test_a_long_label_may_wrap_on_a_phone(self) -> None:
        html = _render('<c-button>Generate motivation letter</c-button><c-chip>Remote</c-chip>')
        self.assertEqual(html.count('max-sm:whitespace-normal'), 2)
