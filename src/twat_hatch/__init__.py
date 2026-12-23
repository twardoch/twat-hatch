# this_file: src/twat_hatch/__init__.py
"""Package initialization functionality for twat."""

from .__version__ import __version__

from twat_hatch.hatch import PackageInitializer


def main() -> None:
    """Entry point for ``twat hatch``: run the same CLI as ``twat-hatch``."""
    from twat_hatch.__main__ import main as cli_main

    cli_main()


__all__ = ["PackageInitializer", "__version__", "main"]
