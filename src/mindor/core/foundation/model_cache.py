from .platform_dirs import app_cache_dir

def model_cache_dir(*subpaths: str) -> str:
    """``<app cache>/models/<subpaths>`` — honors ``MINDOR_CACHE_HOME`` /
    ``XDG_CACHE_HOME`` through :func:`app_cache_dir`. Resolved at call time
    so a config parsed on one machine and executed on another (remote
    workers) still lands in the executing process's own cache."""
    return app_cache_dir("models", *subpaths)
