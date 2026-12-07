"""foundub-ui: the Foundub component library (cotton components, tokens, styleguide)."""
from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version('foundub-ui')
except PackageNotFoundError:  # running from a source checkout that is not installed
    __version__ = '0.1.2'
