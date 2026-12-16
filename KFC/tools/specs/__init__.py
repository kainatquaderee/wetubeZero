"""Aggregated diagram specs for wetubeZero.

Every module exposes `PAGES: dict[filename -> list[page]]`, where each page is a
`gen.page(...)`.  Add a diagram by adding data, never by hand-writing XML.
"""

from . import core, data, net, play, ui, web

ALL_PAGES = {}
for _mod in (core, data, web, net, play, ui):
    for _name, _pages in _mod.PAGES.items():
        if _name in ALL_PAGES:
            raise SystemExit(f"duplicate diagram file: {_name}")
        ALL_PAGES[_name] = _pages
