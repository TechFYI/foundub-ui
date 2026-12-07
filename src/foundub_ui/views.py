from typing import Any

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.template import Context, Template
from django_cotton.compiler_regex import CottonCompiler

from foundub_ui import catalogue, foundations, palette
from foundub_ui.version import installed_version

_compiler = CottonCompiler()


def render_example(source: str, request: HttpRequest | None = None) -> str:
    """Render one catalogue example exactly as a page would."""
    template = Template('{% load i18n static %}' + _compiler.process(source))
    return template.render(Context({'request': request}))


def styleguide_context(request: HttpRequest | None = None) -> dict[str, Any]:
    """Every documented component with its examples rendered: the styleguide's data."""
    components, undocumented = catalogue.load()
    sections = []
    for group, comps in catalogue.grouped(components):
        rows = []
        for comp in comps:
            examples = [
                {'title': ex.title, 'source': ex.source, 'html': render_example(ex.source, request)}
                for ex in comp.examples
            ]
            rows.append({'comp': comp, 'examples': examples})
        sections.append({'group': group, 'components': rows})
    return {'foundub_ui_base_template': getattr(settings, 'FOUNDUB_UI_BASE_TEMPLATE', 'foundub_ui/base.html'),
            'foundub_ui_version': installed_version(), 'sections': sections, 'undocumented': undocumented,
            'palette': palette.load(), 'tokens': palette.grouped_tokens(), 'jobs': palette.jobs(),
            'text_styles': foundations.text_styles(), 'spaces': foundations.spaces(),
            'layouts': foundations.notes('layout'), 'radii': foundations.notes('radius'),
            'shadows': foundations.notes('shadow'),
            'foundation_links': [('colours', 'Colours'), ('typography', 'Typography'),
                                 ('spacing', 'Spacing, layout, radius, shadow')]}


@login_required
def styleguide(request: HttpRequest) -> HttpResponse:
    # Open to anyone signed in: it shows components with made-up data, nothing from the tenant.
    return render(request, 'foundub_ui/styleguide.html', styleguide_context(request))
