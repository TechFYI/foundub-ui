"""`{{ who|avatar_photo }}`: the photo for whoever an avatar stands for, or ''.

The library does not know what a person is in the host project. The host names a
callable in settings, taking the object and returning a photo URL or '':

    FOUNDUB_UI_AVATAR_PHOTO = 'recruiters.photos.photo_for'

Without the setting no object has a photo, and <c-avatar> shows initials.
"""
from collections.abc import Callable
from typing import Any

from django import template
from django.conf import settings
from django.utils.module_loading import import_string

register = template.Library()


def _resolver() -> Callable[[Any], str] | None:
    path = getattr(settings, 'FOUNDUB_UI_AVATAR_PHOTO', '')
    if not path:
        return None
    resolver: Callable[[Any], str] = import_string(path)
    return resolver


@register.filter
def avatar_photo(who: Any) -> str:
    resolver = _resolver()
    if not who or resolver is None:
        return ''
    return resolver(who) or ''
