"""The site's own demo pages: each demo is a folder under `scry_site/content/demos/<server>/<name>/`
holding its `demo.json` and its media, and each server's folder holds an `index.json` with the
order its demos are listed in."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from scry_site.motion import LOOP, STILL, VIDEO
from scry_site.sources import NAME, Invalid

_FIELDS = {"title", "description", "sentence", "ask", "alt", "moments", "story", "try_it", "scry"}
_REQUIRED = ("title", "description", "sentence", "ask", "alt")


def default_root() -> Path:
    return Path(str(resources.files("scry_site").joinpath("content", "demos")))


@dataclass(frozen=True)
class Motion:
    """A demo's moving picture: its alt text, its moments and how long each lasts."""

    alt: str
    moments: tuple[str, ...]
    ms: tuple[int, ...]


@dataclass(frozen=True)
class Guide:
    """What a demo's page says under its picture, as markdown; either part may be empty."""

    story: str
    try_it: str


@dataclass(frozen=True)
class Demo:
    server: str
    slug: str
    title: str
    #: The first paragraph of the page, as markdown: what a search result and `llms.txt` quote.
    description: str
    #: The one line its card carries.
    sentence: str
    ask: str
    #: What the carousel says SCRY did; empty for a demo the carousel does not show.
    scry: str
    motion: Motion
    guide: Guide
    folder: Path

    @property
    def media(self) -> tuple[str, ...]:
        return tuple(n for n in (STILL, LOOP, VIDEO) if (self.folder / n).is_file())

    def markdown(self) -> str:
        """The demo as one markdown page: the twin a model reads, and what the first paragraph
        and the title of the page are taken from."""
        moments = "\n".join(f"{i}. {t}" for i, t in enumerate(self.motion.moments, 1))
        parts = [f"# {self.title}", self.description, f"## You ask\n\n{self.ask}",
                 f"## The moments\n\n{moments}"]
        if self.guide.story:
            parts.append(f"## What SCRY did\n\n{self.guide.story}")
        if self.guide.try_it:
            parts.append(f"## Try it yourself\n\n{self.guide.try_it}")
        return "\n\n".join(parts) + "\n"


def _text(data: dict[str, Any], key: str, where: str, *, required: bool) -> str:
    value = data.get(key, "")
    if not isinstance(value, str):
        raise Invalid(f"{where}: '{key}' must be text")
    if required and not value.strip():
        raise Invalid(f"{where}: '{key}' is empty")
    return value.strip()


def _json(path: Path, where: str) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Invalid(f"{where}: cannot read it: {e}") from e
    if not isinstance(data, dict):
        raise Invalid(f"{where}: must hold one object")
    return data


def demo(server: str, slug: str, folder: Path, where: str) -> Demo:
    data = _json(folder / "demo.json", f"{where}/demo.json")
    where = f"{where}/demo.json"
    unknown = sorted(set(data) - _FIELDS)
    if unknown:
        raise Invalid(f"{where}: unknown fields {unknown}")
    for name in (STILL, LOOP):
        if not (folder / name).is_file():
            raise Invalid(f"{where}: the folder holds no {name}, and every demo is shown moving")
    moments = data.get("moments")
    if not isinstance(moments, list) or not moments:
        raise Invalid(f"{where}: 'moments' must list at least one moment")
    texts: list[str] = []
    times: list[int] = []
    for i, m in enumerate(moments, 1):
        text = m.get("text") if isinstance(m, dict) else None
        ms = m.get("ms") if isinstance(m, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise Invalid(f"{where}: moment {i} has no 'text'")
        if not isinstance(ms, int) or isinstance(ms, bool) or ms <= 0:
            raise Invalid(f"{where}: moment {i} has no positive 'ms'")
        texts.append(" ".join(text.split()))
        times.append(ms)
    fields = {k: _text(data, k, where, required=k in _REQUIRED) for k in _FIELDS - {"moments"}}
    return Demo(server, slug, fields["title"], fields["description"], fields["sentence"],
                fields["ask"], fields["scry"],
                Motion(fields["alt"], tuple(texts), tuple(times)),
                Guide(fields["story"], fields["try_it"]), folder)


def load(servers: list[str]) -> dict[str, list[Demo]]:
    """Every server's demos in its own order. A folder the order does not list, or a name it lists
    that has no folder, stops the build."""
    root = default_root()
    found: dict[str, list[Demo]] = {}
    for key in servers:
        base = root / key
        where = f"content/demos/{key}"
        order = _json(base / "index.json", f"{where}/index.json").get("order")
        if not isinstance(order, list) or not all(isinstance(s, str) for s in order):
            raise Invalid(f"{where}/index.json: 'order' must list the demos' names")
        if len(set(order)) != len(order):
            raise Invalid(f"{where}/index.json: a demo is listed twice")
        folders = sorted(p.name for p in base.iterdir() if p.is_dir()) if base.is_dir() else []
        if sorted(order) != folders:
            raise Invalid(f"{where}: the order lists {sorted(order)} and the folders are "
                          f"{folders}")
        for slug in order:
            if not re.fullmatch(NAME, slug):
                raise Invalid(f"{where}: '{slug}' is not a name of [a-z0-9_-]")
        found[key] = [demo(key, slug, base / slug, f"{where}/{slug}") for slug in order]
    return found
