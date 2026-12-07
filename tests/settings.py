"""The smallest settings that render every component: the package's own test project."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = 'foundub-ui-tests'  # noqa: S105 - test project only
DEBUG = False
ALLOWED_HOSTS = ['testserver']
USE_TZ = True
LANGUAGE_CODE = 'en'
LANGUAGES = [('en', 'English'), ('nl', 'Dutch')]
USE_I18N = True
ROOT_URLCONF = 'tests.urls'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
STATIC_URL = '/static/'

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_cotton',
    'foundub_ui',
]

MIDDLEWARE = [
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
]

# django-cotton installs its own loader and builtins when it is in INSTALLED_APPS.
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.request',
            'django.contrib.auth.context_processors.auth',
            'django.contrib.messages.context_processors.messages',
        ],
    },
}]

DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}

# Where `ui_catalogue` writes, and the base the styleguide extends.
FOUNDUB_UI_DOCS_DIR = BASE_DIR / 'docs'
FOUNDUB_UI_BASE_TEMPLATE = 'foundub_ui/base.html'
FOUNDUB_UI_STANDALONE_HTML = False  # needs a built stylesheet, which this project has none of
