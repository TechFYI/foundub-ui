"""`{{ value|ui_date }}`: a date kept as text (a closing date, a date of birth) in the
project's date format. A real date or datetime needs no tag: `{{ d|date }}` already
reads the project's DATE_FORMAT."""
from datetime import date, datetime
from typing import Any

from django import template
from django.utils import timezone
from django.utils.formats import date_format

register = template.Library()

# Strings found in text fields. %y first: '26' is no year 26.
_PARSE = ('%Y-%m-%d', '%d-%m-%y', '%d-%m-%Y', '%d/%m/%Y')


@register.filter
def ui_date(value: Any) -> Any:
    """`value` in the project's date format ('' for nothing).

    Takes a date, a datetime (aware ones are shown in local time) or a date string in
    one of the formats above. A string that is not a date comes back unchanged,
    because a free-text field may hold "ASAP".
    """
    if value in (None, ''):
        return ''
    if isinstance(value, str):
        for fmt in _PARSE:
            try:
                return date_format(datetime.strptime(value.strip(), fmt).date())
            except ValueError:
                continue
        return value
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        return date_format(value, 'DATETIME_FORMAT')
    if isinstance(value, date):
        return date_format(value)
    return value


@register.filter
def iso_date(value: Any) -> str:
    """`value` as a date input wants it (2026-11-05), '' when it is not a day.
    For a form field whose value is a date before the form is posted and text
    after (`form.closing_date.value`)."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value or '').strip()[:10]
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return ''
