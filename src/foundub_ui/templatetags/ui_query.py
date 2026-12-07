"""`{% url_replace request 'page' 3 as qs %}`: the querystring with one parameter set.

The pager uses it so two pagers on one page can each carry their own page parameter
while the rest of the querystring stays.
"""
from typing import Any

from django import template

register = template.Library()


@register.simple_tag
def url_replace(request: Any, name: str, value: Any) -> str:
    params = request.GET.copy()
    params[name] = str(value)
    return params.urlencode()
