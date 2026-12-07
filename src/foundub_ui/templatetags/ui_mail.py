"""`{{ text|mail_links }}`: a mail text escaped, with every http(s) URL as a link."""
import html
import re
from typing import Any

from django import template
from django.utils.html import conditional_escape, format_html
from django.utils.safestring import SafeData, SafeString, mark_safe

register = template.Library()

_URL = re.compile(r"https?://[^\s<>\"]+", re.I)
_TRAILING = ".,;:!?)]}'"


@register.filter
def mail_links(text: Any) -> SafeString:
    """The mail text escaped, with every http(s) URL as a link to the complete URL
    (new tab, noopener). The visible text is the full URL too; the box wraps it."""
    # A component attribute arrives already escaped; undo that, everything is escaped again below.
    text = html.unescape(str(text)) if isinstance(text, SafeData) else str(text or "")
    out, pos = [], 0
    for m in _URL.finditer(text):
        stripped = m.group(0).rstrip(_TRAILING)
        out.append(conditional_escape(text[pos:m.start()]))
        out.append(format_html(
            '<a href="{0}" target="_blank" rel="noopener noreferrer" class="text-primary underline">{0}</a>',
            stripped))
        pos = m.start() + len(stripped)
    out.append(conditional_escape(text[pos:]))
    return mark_safe("".join(out))
