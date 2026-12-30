"""The library's own tests: every component documented and rendering, tokens sound.

The same checks a host project runs over its templates (foundub_ui.checks), run here over
the package's templates.
"""
import re
from importlib.metadata import PackageNotFoundError, version
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase

from foundub_ui import checks
from foundub_ui.catalogue import component_dirs
from foundub_ui.version import installed_version

PACKAGE_EXEMPT = (re.compile(r'^templates/foundub_ui/base\.html$'),)


class CatalogueTests(checks.CatalogueChecks):
    base_dir = checks.PACKAGE_DIR


class FilterBarTests(checks.FilterBarChecks):
    base_dir = checks.PACKAGE_DIR


class GuardTests(checks.GuardChecks):
    base_dir = checks.PACKAGE_DIR

    def project_templates(self) -> list[str]:
        return [rel for rel in super().project_templates() if rel.startswith('templates/')]


class ColourTests(checks.ColourChecks):
    base_dir = checks.PACKAGE_DIR
    skip_files = ('checks.py',)


class TypeTests(checks.TypeChecks):
    base_dir = checks.PACKAGE_DIR
    skip_files = ('checks.py',)
    # Tokens that only a host project's own screens use (the office screens and trial pages
    # in Collab Center). The package defines them because they are the shared foundations.
    host_only = {
        'text-display', 'text-screen-title', 'text-screen-number', 'text-screen-hero', 'text-screen',
        'text-heading', '--spacing-gutter', '--spacing-gutter-top', '--spacing-gutter-bottom',
        '--spacing-section',
    }


class TokenTests(checks.TokenChecks):
    pass


class LabelInkTests(checks.LabelInkChecks):
    pass


class SyncTests(checks.SyncChecks):
    base_dir = checks.PACKAGE_DIR


class ScopeTests(SimpleTestCase):
    def test_the_package_reads_only_its_own_components_in_the_test_project(self) -> None:
        self.assertEqual(component_dirs(), [checks.PACKAGE_DIR / 'templates' / 'cotton'])


class StyleguideTests(TestCase):
    def test_login_is_required(self) -> None:
        response = Client().get('/styleguide/')
        self.assertEqual(response.status_code, 302)


class VersionTests(TestCase):
    def test_the_installed_version_is_read_from_the_distribution(self) -> None:
        self.assertEqual(installed_version(), version('foundub-ui'))

    def test_the_styleguide_header_shows_the_version(self) -> None:
        user = get_user_model().objects.create_user('guide', password='x')
        self.client.force_login(user)
        response = self.client.get('/styleguide/')
        self.assertContains(response, f'foundub-ui {installed_version()}')

    def test_without_a_distribution_the_version_reads_dev(self) -> None:
        with mock.patch('foundub_ui.version.version', side_effect=PackageNotFoundError):
            self.assertEqual(installed_version(), 'dev')


class EdgeTests(checks.EdgeChecks):
    base_dir = checks.PACKAGE_DIR
