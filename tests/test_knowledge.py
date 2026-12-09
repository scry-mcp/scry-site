"""The knowledge page is built from the published base: the file the servers serve, opened by the
path the build passes, and the entry the page shows is the one the base answers with."""

from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import cast

import pytest
from conftest import checkouts

from scry_site import knowledge
from scry_site.sources import Invalid

#: One entry of the published base, answered as the build's own process asks it.
ASK = """
import importlib, json, sys
sys.path[:0] = sys.argv[1:3]
from scry_core.knowledge.base import Base
base = Base.open(sys.argv[5], sources=tuple(
    getattr(importlib.import_module(sys.argv[3]), sys.argv[4])))
print(json.dumps(base.whole(base.by_id(sys.argv[6])), indent=2))
"""


def shown(page: str, key: str) -> dict[str, object]:
    """The one entry the whole reply of server `key`'s half holds, as the page shows it."""
    half = page.split(f'<h2 id="{key}">', 1)[1]
    start = half.index('<details class="whole">')
    block = half[start:half.index("</details>", start)]
    code = block[block.index("<code>") + len("<code>"):block.index("</code>")]
    reply = json.loads(html.unescape(re.sub(r"<[^>]+>", "", code)))
    return cast(dict[str, object], reply["entries"][0])


def answered(base: Path, key: str, entry_id: str) -> dict[str, object]:
    """`entry_id` as the published base answers it, in a process shaped like the build's."""
    module, attribute = knowledge.HALVES[key]
    done = subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-c", ASK, str(base / "scry-core" / "src"),
         str(base / f"scry-{key}" / "src"), module, attribute,
         str(knowledge.database(base)), entry_id],
        capture_output=True, text=True, timeout=120, check=False)
    assert done.returncode == 0, done.stderr[-400:]
    return cast(dict[str, object], json.loads(done.stdout))


def test_the_page_is_built_from_the_published_file_and_shows_its_entry(
        real_site: Path) -> None:
    base = checkouts()
    db = knowledge.database(base)
    assert db.is_file() and re.fullmatch(r"scry-kb-[0-9.]+\.sqlite", db.name), db
    page = (real_site / "knowledge/index.html").read_text(encoding="utf-8")
    for key in knowledge.HALVES:
        entry = shown(page, key)
        rows = entry["rows"]
        assert isinstance(rows, list) and any(row.get("cites") for row in rows), entry["id"]
        got = answered(base, key, str(entry["id"]))
        assert got["name"] == entry["name"]
        assert got["rows"] == rows


def test_every_source_link_on_the_home_opens_at_the_lines_it_names(real_site: Path) -> None:
    home = (real_site / "index.html").read_text(encoding="utf-8")
    links = re.findall(r'<a href="(https://github\.com/[^"#]+/blob/[^"#]+)(#[^"]*)?">'
                       r"[^<]*, lines ([0-9-]+)</a>", home)
    assert len(links) >= len(knowledge.HALVES), "no source link found: the check examined nothing"
    for page, fragment, lines in links:
        first, _, last = lines.partition("-")
        assert fragment == (f"#L{first}-L{last}" if last else f"#L{first}"), (page, lines)


class NoPackage:
    """A finder that answers `scry_kb_data` as a module that is not installed."""

    def find_spec(self, name: str, path: object = None, target: object = None) -> object:
        if name == "scry_kb_data":
            raise ModuleNotFoundError(f"No module named {name!r}", name=name)
        return None


@pytest.fixture()
def without_package(monkeypatch: pytest.MonkeyPatch) -> None:
    """The package absent, even from a process that already imported it."""
    monkeypatch.delitem(sys.modules, "scry_kb_data", raising=False)
    monkeypatch.setattr(sys, "meta_path", [NoPackage(), *sys.meta_path])


def test_the_checkout_beside_the_three_stands_in_without_the_package(
        tmp_path: Path, without_package: None) -> None:
    directory = tmp_path / "repos/scry-kb/scry_kb_data"
    directory.mkdir(parents=True)
    published = directory / "scry-kb-1.2.3.sqlite"
    published.write_bytes(b"")
    assert knowledge.database(tmp_path / "repos") == published


@pytest.mark.parametrize("names", [(), ("scry-kb-1.sqlite", "scry-kb-2.sqlite")])
def test_a_checkout_with_no_single_published_file_is_refused(
        tmp_path: Path, without_package: None, names: tuple[str, ...]) -> None:
    directory = tmp_path / "repos/scry-kb/scry_kb_data"
    directory.mkdir(parents=True)
    for name in names:
        (directory / name).write_bytes(b"")
    with pytest.raises(Invalid, match=rf"no published knowledge base: .*holds {len(names)} of"):
        knowledge.database(tmp_path / "repos")
