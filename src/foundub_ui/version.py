from importlib.metadata import PackageNotFoundError, version


def installed_version() -> str:
    """The foundub-ui version the host project runs, or `dev` when it is not installed as a distribution."""
    try:
        return version('foundub-ui')
    except PackageNotFoundError:
        return 'dev'
