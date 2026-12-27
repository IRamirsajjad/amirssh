"""Authorized, user-provided data import helpers.

Imports are intentionally lazy so service modules can use validation without
creating a circular package-import dependency.
"""

__all__ = ["ImportReport", "ListingImporter"]


def __getattr__(name):
    if name in __all__:
        from .importer import ImportReport, ListingImporter

        return {"ImportReport": ImportReport, "ListingImporter": ListingImporter}[name]
    raise AttributeError(name)
