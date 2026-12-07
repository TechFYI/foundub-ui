"""Write the component reference from the doc blocks, or check that it is current.

    python manage.py ui_catalogue          # write COMPONENTS.md and components.html
    python manage.py ui_catalogue --check  # fail when either is stale

Both go to settings.FOUNDUB_UI_DOCS_DIR, else BASE_DIR/docs/design. The offline components.html needs
the project's built stylesheet; set FOUNDUB_UI_STANDALONE_HTML = False to write only the Markdown.
"""
from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import translation

from foundub_ui import catalogue, standalone


def docs_dir() -> Path:
    """Where the generated reference is written."""
    configured = getattr(settings, 'FOUNDUB_UI_DOCS_DIR', None)
    return Path(configured) if configured else Path(settings.BASE_DIR) / 'docs' / 'design'


class Command(BaseCommand):
    help = ('Write COMPONENTS.md and the standalone styleguide components.html '
            'from the component doc blocks.')

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument('--check', action='store_true',
                            help='Fail when the files are stale instead of writing them.')

    def handle(self, *args: Any, check: bool = False, **options: Any) -> None:
        # The catalogue is a document for the people building screens, and those
        # are written in English. A command has no request, so without this it
        # would render in the deployment's default language.
        with translation.override('en'):
            self._handle(check)

    def _handle(self, check: bool) -> None:
        components, undocumented = catalogue.load()
        if undocumented:
            raise CommandError('No doc block: ' + ', '.join(str(p) for p in undocumented))
        target = docs_dir() / 'COMPONENTS.md'
        html_target = docs_dir() / 'components.html'
        text = catalogue.as_markdown(components)
        with_html = getattr(settings, 'FOUNDUB_UI_STANDALONE_HTML', True)
        if check:
            wanted = [(target, text)] + ([(html_target, standalone.build())] if with_html else [])
            for path, want in wanted:
                if not path.exists() or path.read_text(encoding='utf-8') != want:
                    raise CommandError(f'{path} is stale. Run: python manage.py ui_catalogue')
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        if with_html:
            html_target.write_text(standalone.build(), encoding='utf-8')
        self.stdout.write(f'{len(components)} components written to {docs_dir()}')
