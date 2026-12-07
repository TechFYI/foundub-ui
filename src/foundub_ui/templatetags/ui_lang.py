"""Interface text in two languages, for the candidate-facing pages.

The public pages swap `data-nl` / `data-en` in the browser (c-public.lang-toggle).
Most of their copy is written in the template with `{% language %}` blocks, but
some is composed in Python (vacpool/public_page.py builds it per career template)
and reaches a component as a value with `.nl`, `.en` and `.cur`. These two filters
let a component take either that value or a plain string:

    <span{{ label|lang_attrs }}>{{ label|lang_text }}</span>

A plain string (a doc example, customer data) gets no attributes and is shown as
it is, so the switch leaves it alone.
"""
from typing import Any

from django import template
from django.utils.html import format_html

register = template.Library()


def _pair(value: Any) -> tuple[str, str] | None:
    if isinstance(value, dict):
        nl, en = value.get('nl'), value.get('en')
    else:
        nl, en = getattr(value, 'nl', None), getattr(value, 'en', None)
    if nl is None or en is None:
        return None
    return str(nl), str(en)


@register.filter
def lang_attrs(value: Any) -> str:
    """` data-nl="…" data-en="…"` for a bilingual value, '' for anything else."""
    pair = _pair(value)
    if pair is None:
        return ''
    return format_html(' data-nl="{}" data-en="{}"', pair[0], pair[1])


@register.filter
def lang_text(value: Any) -> str:
    """The text to render first: the bilingual value's current language, or the
    value itself."""
    if value is None:
        return ''
    if isinstance(value, dict):
        return value.get('cur') or value.get('en') or ''
    cur = getattr(value, 'cur', None)
    return str(cur) if cur is not None else str(value)
