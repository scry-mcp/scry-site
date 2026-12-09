"""A server's tag: the one place that knows which look `site.css` gives each server."""

from __future__ import annotations

import html

#: The class `site.css` gives each server's tag, by server key.
LOOKS = {"mame": "mame", "dosbox-x": "dos"}


def server_tag(key: str, label: str) -> str:
    """The tag that names server `key`, wearing its look."""
    return f'<span class="tag {LOOKS[key]}">{html.escape(label)}</span>'
