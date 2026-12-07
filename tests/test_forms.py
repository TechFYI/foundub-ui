"""c-form.auto renders a real Django form field completely.

The catalogue examples render without a view context, so they use raw props.
These tests feed it real BoundFields and check that what Django needs to read
the post back (name, id, value, choices, required) survives, and that errors
and help text land where c-form.field puts them.
"""
import datetime
import re
from pathlib import Path
from typing import Never

from django import forms
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template import Context, Template
from django.test import SimpleTestCase
from django_cotton.compiler_regex import CottonCompiler

import foundub_ui

_compiler = CottonCompiler()

CONTRACTS = [('perm', 'Permanent'), ('temp', 'Temporary')]
SKILLS = [('py', 'Python'), ('dj', 'Django'), ('pg', 'PostgreSQL')]


class SampleForm(forms.Form):
    name = forms.CharField(label='Full name', max_length=40, help_text='As on the passport',
                           widget=forms.TextInput(attrs={'placeholder': 'Anna de Vries'}))
    email = forms.EmailField(label='Email')
    hours = forms.IntegerField(label='Hours', required=False, min_value=0, max_value=40)
    password = forms.CharField(label='Password', widget=forms.PasswordInput, required=False)
    note = forms.CharField(label='Note', widget=forms.Textarea(attrs={'rows': 5}), required=False)
    client = forms.ChoiceField(label='Client', choices=[('', '---------'), ('1', 'Acme'), ('2', 'Northwind')])
    skills = forms.MultipleChoiceField(label='Skills', choices=SKILLS, required=False)
    contract = forms.ChoiceField(label='Contract', choices=CONTRACTS, widget=forms.RadioSelect)
    days = forms.MultipleChoiceField(label='Days', choices=[('mon', 'Monday'), ('tue', 'Tuesday')],
                                     widget=forms.CheckboxSelectMultiple, required=False)
    open_to_work = forms.BooleanField(label='Open to work', required=False)
    start = forms.DateField(label='Start', required=False, widget=forms.DateInput)
    interview = forms.DateTimeField(label='Interview', required=False, widget=forms.DateTimeInput)
    cv = forms.FileField(label='CV', required=False, help_text='PDF or DOCX · max 10 MB',
                         widget=forms.ClearableFileInput(attrs={'accept': '.pdf,.docx'}))
    token = forms.CharField(widget=forms.HiddenInput, required=False)
    source = forms.CharField(label='Source', disabled=True, required=False)

    def clean(self) -> Never:
        raise forms.ValidationError('These dates overlap. Change the start date.')


def render(source: str, **context: object) -> str:
    return Template('{% load i18n %}' + _compiler.process(source)).render(Context(context))


def auto(form: forms.Form, name: str) -> str:
    return render('<c-form.auto :field="form.%s" />' % name, form=form)


class AutoFieldTests(SimpleTestCase):
    def setUp(self) -> None:
        self.form = SampleForm(initial={
            'name': 'Anna', 'hours': 32, 'client': '2', 'skills': ['py', 'pg'], 'contract': 'temp',
            'days': ['tue'], 'open_to_work': True, 'start': datetime.date(2026, 11, 1),
            'interview': datetime.datetime(2026, 10, 8, 14, 30), 'token': 'abc', 'source': 'LinkedIn',
        })

    def test_no_component_tag_survives(self) -> None:
        for name in self.form.fields:
            with self.subTest(field=name):
                self.assertNotIn('<c-', auto(self.form, name))

    def test_text_input_keeps_name_id_value_label_help_and_widget_attrs(self) -> None:
        html = auto(self.form, 'name')
        self.assertIn('name="name"', html)
        self.assertIn('id="id_name"', html)
        self.assertIn('value="Anna"', html)
        self.assertIn('for="id_name"', html)
        self.assertIn('Full name', html)
        self.assertIn('As on the passport', html)
        self.assertIn('id="id_name-help"', html)
        self.assertIn('aria-describedby="id_name-help"', html)
        self.assertIn('placeholder="Anna de Vries"', html)
        self.assertIn('maxlength="40"', html)
        self.assertRegex(html, r'<input[^>]*\srequired')

    def test_input_types(self) -> None:
        self.assertIn('type="email"', auto(self.form, 'email'))
        number = auto(self.form, 'hours')
        self.assertIn('type="number"', number)
        self.assertIn('value="32"', number)
        self.assertIn('max="40"', number)
        self.assertNotRegex(number, r'<input[^>]*\srequired')
        self.assertIn('type="password"', auto(self.form, 'password'))

    def test_password_value_is_not_rendered(self) -> None:
        form = SampleForm(data={'password': 'secret'})
        self.assertNotIn('secret', auto(form, 'password'))

    def test_textarea(self) -> None:
        html = auto(self.form, 'note')
        self.assertIn('<textarea', html)
        self.assertIn('rows="5"', html)

    def test_select_marks_initial_and_replaces_dashes(self) -> None:
        html = auto(self.form, 'client')
        self.assertIn('<select', html)
        self.assertIn('name="client"', html)
        self.assertRegex(html, r'<option value="2"\s+selected>Northwind</option>')
        self.assertNotIn('---', html)
        self.assertIn('>Select</option>', html)

    def test_select_multiple_becomes_tags_with_selected_options(self) -> None:
        html = auto(self.form, 'skills')
        self.assertIn('<select multiple', html)
        self.assertIn('name="skills"', html)
        self.assertRegex(html, r'<option value="py"\s+selected>Python</option>')
        self.assertRegex(html, r'<option value="dj">Django</option>')

    def test_radio_select(self) -> None:
        html = auto(self.form, 'contract')
        self.assertIn('<fieldset', html)
        self.assertIn('<legend', html)
        self.assertEqual(len(re.findall(r'type="radio"', html)), 2)
        self.assertRegex(html, r'value="temp"[^>]*\schecked\s')
        self.assertNotRegex(html, r'value="perm"[^>]*\schecked\s')
        self.assertIn('id="id_contract_0"', html)

    def test_checkbox_select_multiple(self) -> None:
        html = auto(self.form, 'days')
        self.assertEqual(len(re.findall(r'type="checkbox"', html)), 2)
        self.assertRegex(html, r'value="tue"[^>]*\schecked\s')

    def test_checkbox(self) -> None:
        html = auto(self.form, 'open_to_work')
        self.assertIn('type="checkbox"', html)
        self.assertIn('name="open_to_work"', html)
        self.assertRegex(html, r'<input type="checkbox"[^>]*\schecked\s')
        self.assertIn('Open to work', html)

    def test_dates_render_iso(self) -> None:
        start = auto(self.form, 'start')
        self.assertIn('type="date"', start)
        self.assertIn('value="2026-11-01"', start)
        interview = auto(self.form, 'interview')
        self.assertIn('type="datetime-local"', interview)
        self.assertIn('value="2026-10-08T14:30"', interview)

    def test_file_becomes_dropzone(self) -> None:
        html = auto(self.form, 'cv')
        self.assertIn('type="file"', html)
        self.assertIn('name="cv"', html)
        self.assertIn('accept=".pdf,.docx"', html)
        self.assertIn('PDF or DOCX · max 10 MB', html)

    def test_hidden(self) -> None:
        html = auto(self.form, 'token')
        self.assertIn('type="hidden"', html)
        self.assertIn('value="abc"', html)
        self.assertNotIn('<label', html)

    def test_disabled(self) -> None:
        self.assertRegex(auto(self.form, 'source'), r'<input[^>]*\sdisabled')

    def test_bound_errors_show_under_the_field(self) -> None:
        form = SampleForm(data={'name': '', 'email': 'anna@', 'contract': 'nope'},
                          files={'cv': SimpleUploadedFile('cv.pdf', b'%PDF')})
        self.assertFalse(form.is_valid())
        email = auto(form, 'email')
        self.assertIn('value="anna@"', email)
        self.assertIn('aria-invalid="true"', email)
        self.assertIn('id="id_email-error"', email)
        self.assertIn('aria-describedby="id_email-error"', email)
        self.assertIn('Enter a valid email address.', email)
        self.assertIn('ring-danger/60', email)
        self.assertIn('This field is required.', auto(form, 'name'))
        self.assertIn('Select a valid choice.', auto(form, 'contract'))

    def test_label_override(self) -> None:
        html = render('<c-form.auto :field="form.email" label="Work email" />', form=self.form)
        self.assertIn('Work email', html)

    def test_non_field_errors(self) -> None:
        form = SampleForm(data={})
        form.is_valid()
        html = render('<c-form.errors :errors="form.non_field_errors" />', form=form)
        self.assertIn('role="alert"', html)
        self.assertIn('These dates overlap. Change the start date.', html)
        self.assertNotIn('role="alert"', render('<c-form.errors :errors="form.non_field_errors" />', form=self.form))


class CalendarScopeTests(SimpleTestCase):
    """The month grid (cotton/form/_calendar.html) is shared by c-form.date and
    c-form.daterange, so every name it reads has to exist in both pickers' Alpine data.
    A name only the range picker defined (dpStart) threw "dpStart is not defined" each
    time the mouse left the grid of a single date picker, for example the interview date
    in the contact-moment dialog (#1384)."""

    # Read only behind `dpRange ? ... : ...` in the grid, so only the side that runs needs them.
    _GUARDED_BY_RANGE = frozenset({'dpFrom', 'dpTo', 'dpValue'})

    @staticmethod
    def _keys(block: str) -> set[str]:
        return set(re.findall(r'\b(dp[A-Z]\w*)\s*:', block))

    def test_every_name_the_grid_reads_is_defined_by_both_pickers(self) -> None:
        root = Path(foundub_ui.__file__).resolve().parent
        grid = (root / 'templates/cotton/form/_calendar.html').read_text(encoding='utf-8')
        js = (root / 'static/foundub_ui/date.js').read_text(encoding='utf-8')
        shared = self._keys(js.split('function calendar()')[1].split('function uiDatePicker(')[0])
        single = self._keys(js.split('function uiDatePicker(')[1].split('function uiDateRange(')[0])
        ranged = self._keys(js.split('function uiDateRange(')[1])

        read = set(re.findall(r'\b(dp[A-Z]\w*)', grid)) - self._GUARDED_BY_RANGE
        self.assertEqual(sorted(read - (shared | single)), [], 'c-form.date leaves these undefined')
        self.assertEqual(sorted(read - (shared | ranged)), [], 'c-form.daterange leaves these undefined')


class CheckedControlColourTests(SimpleTestCase):
    """#1441 (Acme Staffing, ST-20261027-GV9BAH): a checked radio, checkbox, switch
    or choice card is drawn in the accent, never the primary. A tenant's primary
    is exactly its main colour and may be white (accounts/theme.py); the accent
    keeps 3:1 on white, so the checked state stays visible on every theme."""

    CONTROLS = {
        'radio': '<c-form.radio name="r" value="a" label="A" checked />',
        'checkbox': '<c-form.checkbox name="c" label="C" checked />',
        'toggle': '<c-form.toggle name="t" label="T" checked />',
        'choice-card': '<c-form.choice-card name="k" value="a" title="A" checked />',
    }
    PRIMARY_STATE = re.compile(r'\b(?:checked|indeterminate|has-checked|peer-checked):'
                               r'(?:bg|border|ring)-primary(?![\w-])')  # the soft tint may stay

    def test_the_checked_state_reads_the_accent(self) -> None:
        for name, source in self.CONTROLS.items():
            with self.subTest(control=name):
                html = render(source)
                self.assertEqual(self.PRIMARY_STATE.findall(html), [])
                self.assertRegex(html, r'(?:checked|has-checked|peer-checked):(?:bg|border|ring)-accent\b')

    def test_the_tick_is_white_on_the_accent(self) -> None:
        # The button text colour may be dark green on a white primary; on the
        # accent it would not read. White reaches 3:1 on any accent.
        self.assertNotIn('text-primary-fg', render(self.CONTROLS['checkbox']))
