"""The styleguide as one self-contained HTML file (docs/design/components.html).

Same components, same examples, same CSS as /styleguide/, rendered without a
request and with every static asset inlined: the stylesheet, the scripts and the
icon sprite. It opens straight from disk, needs no server and no login, and an
agent can read the real markup of every variant from it.
"""
import base64
import mimetypes
import re

from django.conf import settings
from django.contrib.staticfiles import finders
from django.template.loader import render_to_string

from foundub_ui.views import styleguide_context

_STATIC = re.escape(settings.STATIC_URL)
_LINK = re.compile(r'<link rel="stylesheet" href="' + _STATIC + r'([^"]+)">')
_SCRIPT = re.compile(r'<script src="' + _STATIC + r'([^"]+)"( defer)?></script>')
_SPRITE = re.compile(_STATIC + r'foundub_ui/vendor/lucide-sprite\.svg#')


_FONT = re.compile(r'''url\(["']?\.\./(foundub_ui/fonts/[^"')]+)["']?\)''')
_ANY = re.compile(r'''(["'])''' + _STATIC + r'''([^"'#?]+)\1''')


def _data_uri(path: str) -> str:
    found = finders.find(path)
    if not found:
        raise FileNotFoundError(f'static file not found: {path}')
    mime = mimetypes.guess_type(found)[0] or 'application/octet-stream'
    with open(found, 'rb') as fh:
        return f'data:{mime};base64,' + base64.b64encode(fh.read()).decode()


def _read(path: str) -> str:
    found = finders.find(path)
    if not found:
        raise FileNotFoundError(f'static file not found: {path}')
    with open(found, encoding='utf-8') as fh:
        return fh.read()


def build() -> str:
    html = render_to_string('foundub_ui/styleguide.html', {**styleguide_context(), 'standalone': True})
    # The stylesheet's own url()s (the Inter font) are relative to it; inline them too.
    html = _LINK.sub(lambda m: '<style>\n' + _FONT.sub(lambda f: f'url({_data_uri(f.group(1))})', _read(m.group(1))) + '\n</style>', html)
    # Inline scripts keep their order; `defer` has no meaning inline, so they move to
    # the end of <body> (where deferred scripts would have run anyway).
    scripts = []

    def _take(m: re.Match[str]) -> str:
        scripts.append('<script>\n' + _read(m.group(1)).replace('</script', '<\\/script') + '\n</script>')
        return ''

    html = _SCRIPT.sub(_take, html)
    sprite = _read('foundub_ui/vendor/lucide-sprite.svg')
    sprite = re.sub(r'^<\?xml[^>]*>\s*', '', sprite)
    sprite = sprite.replace('<svg ', '<svg style="display:none" aria-hidden="true" ', 1)
    html = _SPRITE.sub('#', html)
    # Whatever is left (images, libraries a component loads lazily) becomes a data URI.
    html = _ANY.sub(lambda m: m.group(1) + _data_uri(m.group(2)) + m.group(1), html)
    html = html.replace('</body>', sprite + '\n' + '\n'.join(scripts) + '\n</body>', 1)
    return html
