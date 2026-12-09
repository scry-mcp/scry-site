"""Small git repositories in the shape the three SCRY repositories have, for the build's tests."""

from __future__ import annotations

import json
import shutil
import sqlite3
import struct
import subprocess
from contextlib import closing
from pathlib import Path

CREDITS = ("Developed by Optimiza ([the author](https://www.linkedin.com/in/the-author/)), with "
           "[friends](https://example.org/b).")
#: The demos each server's carousel adds beside its front-door one, in the order the carousel
#: shows them. The gateway's own order names the same slugs across both servers.
CAROUSEL_DEMOS = {"mame": ("lineup", "speedf", "starfire", "gridlee", "tekken"),
                  "dosbox-x": ("mines", "dpaint", "bricks", "rechip")}
CLIENTS = (("Claude Code", "sh", "claude mcp add --scope user {key} -- uv run --directory \"$PWD\" "
            "scry-{key}"),
           ("Cursor", "json", '{{\n  "mcpServers": {{\n    "{key}": {{"command": "uv"}}\n  }}\n}}'))


def webp(width: int, height: int, frames_ms: tuple[int, ...]) -> bytes:
    """An animated WebP's chunks as a reader of its size and timing sees them."""
    body = b"VP8X" + struct.pack("<I", 10) + bytes(4) + (width - 1).to_bytes(3, "little") \
        + (height - 1).to_bytes(3, "little")
    for ms in frames_ms:
        frame = bytes(12) + ms.to_bytes(3, "little") + bytes(1)
        body += b"ANMF" + struct.pack("<I", len(frame)) + frame
    return b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WEBP" + body


def install_block(key: str) -> str:
    parts = []
    for i, (name, lang, code) in enumerate(CLIENTS):
        parts.append(f"<details{' open' if i == 0 else ''}><summary>{name}</summary>\n\n"
                     f"Run this for {name}, and `x list` shows it.\n\n```{lang}\n"
                     f"{code.format(key=key)}\n```\n\n</details>")
    return "\n\n".join(parts)


def server_readme(key: str, label: str, demo: str) -> str:
    listed = list(dict.fromkeys([demo, *CAROUSEL_DEMOS[key]]))
    runs = "\n".join(f"- [`demos/{d}/`](demos/{d}/): the {d} demo, run\n  by its own script."
                     for d in listed)
    return f"""<h1 align="center">
  <img src="docs/logo.png" alt="SCRY" width="240"><br>
  scry-{key}
</h1>

<p align="center"><b>Ask your client what a {label} program is doing.</b></p>

<!-- demo-lead:begin {demo} -->
<p align="center"><a href="demos/{demo}/"><picture><source media="(prefers-reduced-motion: reduce)" srcset="demos/{demo}/screen.png"><img src="demos/{demo}/loop.webp" alt="The {demo} demo moving"></picture></a></p>

<table align="center">
<tr><th align="left">You ask</th><td>Write the line.</td></tr>
<tr><th align="left">Your client calls</th><td><code>write(ref="x")</code></td></tr>
<tr><th align="left">SCRY answers</th><td><code>{{"verified": true}}</code></td></tr>
</table>
<!-- demo-lead:end {demo} -->

scry-{key} is an MCP server for {label}.

## Install

You need git, [uv](https://docs.astral.sh/uv/) and a {label} with its debugger.

```sh
git clone https://github.com/scry-mcp/scry-{key}
cd scry-{key}
```

### Add it to your client

<!-- scry-install:begin -->
{install_block(key)}
<!-- scry-install:end -->

### Your first question

It needs only the {demo} demo:

> Start `{demo}` and show me
> the screen.

Your client calls `start`.

## What you can ask

- **"Who writes this byte?"** `watch_add`. The game stops on the write.
- **"Where is the score?"** `scan`, `watch_add`. A scan narrows it.

## See it run

{runs}

## Platforms

macOS and Windows. Each, said in [Session](REFERENCE.md#the-session).

## Credits

{CREDITS}
"""


REFERENCE = """# scry-{key}: reference

## Index

<!-- scry-reference:begin index -->
- [Session](docs/reference/session.md): Starting and ending a session. [`start`](docs/reference/session.md#start)
- [Breakpoints](docs/reference/breakpoints.md): Breakpoints and watches. [`breakpoint_at`](docs/reference/breakpoints.md#breakpoint_at), [`watch_add`](docs/reference/breakpoints.md#watch_add), [`scan`](docs/reference/breakpoints.md#scan)
- [Names](docs/reference/names.md): Names and what they mean. [`disassemble`](docs/reference/names.md#disassemble), [`knowledge_find`](docs/reference/names.md#knowledge_find), [`symbols_find`](docs/reference/names.md#symbols_find), [`read_memory`](docs/reference/names.md#read_memory)
- [Machine](docs/reference/machine.md): The machine's screen and state. [`screen_view`](docs/reference/machine.md#screen_view), [`record`](docs/reference/machine.md#record), [`state_write`](docs/reference/machine.md#state_write), [`state_list`](docs/reference/machine.md#state_list), [`perform`](docs/reference/machine.md#perform), [`promote`](docs/reference/machine.md#promote)
<!-- scry-reference:end index -->

## The session

The [README](README.md) and the [licence](LICENSE).

## Knowledge base

A reply names a number from the base. See [the tools](docs/reference/names.md).
"""


WHOLE = '{"summary": "{name} score: armed"}'
#: A `knowledge_find` reply that answers with one entry, as the whole reply of its example.
BEHAVIOUR = ("The emulator ends the current program with the return code and hands control back "
             "to the parent, as the source comment says real MS-DOS does.")
FOUND = ('{\n  "summary": "kind call key 0x21/0x4C: exit",\n  "status": "ok",\n'
         '  "entries_total": 1,\n'
         '  "entries": [{"id": "a:call:1", "kind": "call", "key": "0x21/0x4C", "name": "exit",\n'
         '               "rows": [\n'
         '                 {"n": "1", "on": "is", "of": "doc",\n'
         '                  "text": "Ends the program with return code AL.",\n'
         '                  "cites": [{"document": "the manual", "lines": "1"}]},\n'
         '                 {"n": "2", "on": "is", "of": "doc",\n'
         f'                  "text": "{BEHAVIOUR}",\n'
         '                  "cites": [{"document": "the manual", "lines": "2-3"}],\n'
         '                  "verdicts": {"mame": "differs", "dosbox-x": "differs"}},\n'
         '                 {"n": "3", "on": "does", "of": "mame", "vs": "differs", "row": "2",\n'
         '                  "text": "MAME clears the flag and leaves the buffer.",\n'
         '                  "cites": [{"file": "src/z80.cpp", "lines": "4-5"}]},\n'
         '                 {"n": "4", "on": "does", "of": "dosbox-x", "vs": "differs",\n'
         '                  "row": "2",\n'
         '                  "text": "DOSBox-X returns to the parent before it closes anything.",\n'
         '                  "cites": [{"file": "src/dos.cpp", "lines": "6-7"}]}\n'
         '               ],\n'
         '               "sources": [\n'
         '                 {"where": "the manual", "url": "https://example.org/manual"},\n'
         '                 {"where": "src/z80.cpp", "url": "https://example.org/z80"},\n'
         '                 {"where": "src/dos.cpp", "url": "https://example.org/dos"}\n'
         '               ]}],\n'
         '  "served": 3,\n  "held_back": 2\n}')


def entry(name: str, *, related: str = "", modes: bool = False, second: bool = False,
          whole: str = "", reads: str = "") -> str:
    then = ("Then let it run:\n\nCall:\n\n```text\nresume(seconds=60)\n```\n\n"
            "Reply, 1 of 9 fields:\n\n```json\n{\"verdict\": \"OTHER_STOP\"}\n```\n\n"
            if second else "")
    table = ("### The two modes\n\n| mode | what it does |\n|---|---|\n| `show` | Reads. |\n"
             "| `change` | Stops. |\n\n" if modes else "")
    return f"""<!-- scry-reference:begin {name} -->
## `{name}`

Do what {name} does, by name.

```text
{name}(ref, mode="show")
```

### Try it

On the demo, stopped.

Ask:

> Use {name} on the score.

Call:

```text
{name}(ref="score")
```

Reply, 2 of 5 fields:

```json
{{
  "summary": "{name} score: armed",
  "status": "ok",
  "length": 2
}}
```

{then}{reads or "`armed` means it is set. See [the states](#what-each-state-means)."}

<details><summary>The reply, whole</summary>

```json
{whole or WHOLE.replace("{name}", name)}
```

</details>

{table}### Arguments

- `ref` (string, required): What to use.
- `mode` (one of `"show"`, `"change"`, default `"show"`): How.

### What comes back

- `state`: `armed` when set.

<details><summary>All 1 reply fields</summary>

- `state` (string)

</details>

### What it refuses

- A name that matches several symbols (`ambiguous_ref`).

### Why it works this way

Because the debugger compares one byte.

### Related tools

- [`start`](session.md#start){related}

### Built on

It stands on the debugger's own commands.
<!-- scry-reference:end {name} -->
"""


def family(title: str, *names: str) -> str:
    return (f"# The {title} tools\n\nThese tools {title.lower()}.\n\n"
            "## What each state means\n\n`armed` is set.\n\n") + "\n".join(
        entry(n, related="\n- [`watch_add`](#watch_add)" if "watch_add" in names else "",
              modes=n == "watch_add", second=n == "watch_add") for n in names)


def names_family() -> str:
    return (family("Names", "disassemble", "knowledge_find", "symbols_find", "read_memory")
            .replace(entry("knowledge_find"),
                     entry("knowledge_find", whole=FOUND,
                           reads="One entry matches, so `entries` answers it whole. "
                                 "`served` and `held_back` count what the base serves and holds back.")
                     .replace('knowledge_find(ref="score")',
                              'knowledge_find(kind="call", key="0x21/0x4C")')))


SCHEMES = '''from dataclasses import dataclass


@dataclass(frozen=True)
class Scheme:
    opens_at: str


SCHEMES = {"rbil61": Scheme("https://example.org/list"),
           "dosbox-x": Scheme("https://example.org/dosbox/{pin}/{path}"),
           "mame": Scheme("https://example.org/mame/{pin}/{path}"),
           "datasheet": Scheme("")}
'''


def core_files() -> dict[str, str | bytes]:
    """The part of scry-core a base is read through: its sources and the pins of the emulators."""
    return {
        "README.md": f"# scry-core\n\nShared.\n\n## Credits\n\n{CREDITS}\n",
        "docs/file-names.md": "# File names\n\nOne rule. See [the README](../README.md).\n",
        "src/scry_core/__init__.py": "",
        "src/scry_core/knowledge/__init__.py": "",
        "src/scry_core/knowledge/base.py": BASE_SOURCE,
        "src/scry_core/knowledge/shared.py":
            'PINS = {"dosbox-x": "2a43c7335efd91f87bf5582245abdd5b3f18d5d4", '
            '"mame": "mame0289"}\n',
        "src/scry_core/knowledge/sources.py": SCHEMES}


#: The base a fake file serves: the entries of the packages `open` names, read out of a JSON file
#: standing in for the published `.db`, which the suite never builds. Like the real one, it
#: refuses a package the file does not hold and serves every package when none is named.
BASE_SOURCE = '''import json
import sqlite3

from scry_core.knowledge.shared import PINS
from scry_core.knowledge.sources import SCHEMES


class Entry:
    def __init__(self, entry_id, scope, key, kind, name, ref, payload):
        self.id, self.scope, self.key, self.kind = entry_id, scope, key, kind
        self.name, self.ref, self.payload = name, ref, payload


class Found:
    def __init__(self, entries, total, examined):
        self.entries, self.total, self.examined = entries, total, examined
        self.nearest = []


class Base:
    def __init__(self, path, sources=()):
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        held = [name for name, in self.db.execute("select name from package")]
        missing = [p for p in sources if p not in held]
        if missing:
            raise ValueError(f"{path} holds no dictionary of {', '.join(missing)}")
        self.packages = tuple(sources) or tuple(held)

    @classmethod
    def open(cls, path, sources=()):
        return cls(path, sources)

    def entries(self):
        marks = ",".join("?" * len(self.packages))
        return [Entry(*row) for row in self.db.execute(
            "select entry_id, scope, key_ref, kind, name, ref, payload from entry "
            f"where package in ({marks}) order by id", self.packages)]

    def search(self, kind="", key="", words="", device="", scopes=(), limit=10):
        pool = [e for e in self.entries() if (not kind or e.kind == kind)
                and (not scopes or e.scope in scopes)]
        found = [e for e in pool if not key or e.key == key]
        return Found(found[:limit], len(found), len(pool))

    def row(self, id):
        entry_id, _, n = id.rpartition("#")
        found = next((e for e in self.entries() if e.id == entry_id and e.payload), None)
        if found is None:
            return None
        whole = json.loads(found.payload)
        urls = {s["where"]: s.get("url", "") for s in whole["sources"]}
        rows = []
        for r in whole["rows"]:
            if r["n"] != n:
                continue
            cites = []
            for c in r["cites"]:
                first, _, last = c.get("lines", "").partition("-")
                anchor = (f"#L{first}-L{last}" if last else f"#L{first}") if "file" in c else ""
                url = urls.get(c.get("file") or c.get("document"), "")
                cites.append({**c, **({"url": url + anchor} if url else {})})
            rows.append({**r, "cites": cites})
        return {**whole, "rows": rows} if rows else None

    def whole(self, e):
        if e.payload:
            return json.loads(e.payload)
        scheme, locator = e.ref.split(":", 1)
        opens = SCHEMES[scheme].opens_at
        url = (opens.format(pin=PINS[scheme], path=locator)
               if "{pin}" in opens and scheme in PINS else opens)
        place = {"where": locator}
        if url:
            place["url"] = url
        return {"sources": [place]}

    def __len__(self):
        return len(self.entries())
'''

#: The package each server's half of the base holds; both halves also read `scry_core`'s.
PACKAGES = {"mame": "scry_mame", "dosbox-x": "scry_dosbox_x"}
SHARED = "scry_core"
#: The constant each server's module names those packages with, and its text.
SOURCES_NAME = {"mame": "SOURCES", "dosbox-x": "ROWS_SOURCES"}
SOURCES_CODE = {key: f'{SOURCES_NAME[key]} = ("{package}", "{SHARED}")\n'
                for key, package in PACKAGES.items()}
#: The fixture's file name, which the build's checkout fallback looks for.
DB_FILE = "scry-kb-fixture.sqlite"
#: The entries each server serves until a test says otherwise, repeated so the rounded
#: figures the home prints are not zero.
ENTRIES = (("call", "rbil61"), ("call", "dosbox-x"), ("error", "rbil61")) * 4
SCHEMA = """
create table if not exists package(name text primary key);
create table if not exists entry(id integer primary key, package text, kind text, ref text,
    entry_id text not null default '', scope text not null default '',
    key_ref text not null default '', name text not null default '',
    payload text not null default '');
create table if not exists row(id integer primary key, entry_id integer, text text);
create table if not exists document(id integer primary key, name text);
"""
#: The entries the fixture's file answers whole, by their own data: the register the home shows
#: on MAME's half, and one of another chip the section sells, for the fallback. A base with no
#: register where MAME differs is a case of its own.
ENTRY_DATA: dict[tuple[str, str, str], dict[str, object]] = {
    ("scry_mame", "register", "ym2608"): {
        "id": "ym2608:register:0x100",
        "scope": "ym2608",
        "key_ref": "0x100",
        "name": "ADPCM-B control",
        "entry": {
            "id": "ym2608:register:0x100",
            "kind": "register",
            "key": "0x100",
            "name": "ADPCM-B control",
            "scope": "ym2608",
            "rows": [
                {"n": "1", "on": "is", "of": "doc",
                 "text": "The ADPCM part is controlled by the registers $00 to $10.",
                 "cites": [{"document": "the manual", "lines": "40"}]},
                {"n": "2", "on": "is", "of": "doc",
                 "text": "Register $00 holds the reset and the start.",
                 "cites": [{"document": "the manual", "lines": "41"}],
                 "verdicts": {"mame": "as documented"}},
                {"n": "3", "on": "does", "of": "doc",
                 "text": "A reset returns synthesis to its initial state.",
                 "cites": [{"document": "the manual", "lines": "42"}],
                 "verdicts": {"mame": "differs"}},
                {"n": "101", "on": "does", "of": "mame", "vs": "differs", "row": "3",
                 "text": "MAME clears its flags and leaves the buffer alone.",
                 "cites": [{"file": "3rdparty/ymfm/src/ymfm_adpcm.cpp", "lines": "44-45"}]},
            ],
            "sources": [
                {"where": "the manual", "url": "https://example.org/manual"},
                {"where": "3rdparty/ymfm/src/ymfm_adpcm.cpp",
                 "url": "https://example.org/mame/ymfm_adpcm.cpp"},
            ],
        },
    },
    ("scry_dosbox_x", "call", "rbil61"): {
        "id": "ibm-pc:call:0x21/0x4C",
        "scope": "ibm-pc",
        "key_ref": "0x21/0x4C",
        "name": "terminate with code",
        "entry": {
            "id": "ibm-pc:call:0x21/0x4C",
            "kind": "call",
            "key": "0x21/0x4C",
            "name": "terminate with code",
            "scope": "ibm-pc",
            "rows": [
                {"n": "1", "on": "is", "of": "doc",
                 "text": "Terminate with a return code, a DOS 2+ call (EXIT).",
                 "cites": [{"document": "the manual", "lines": "1"}]},
                {"n": "2", "on": "is", "of": "doc",
                 "text": "AL holds the return code.",
                 "cites": [{"document": "the manual", "lines": "2"}],
                 "verdicts": {"dosbox-x": "as documented"}},
                {"n": "3", "on": "is", "of": "doc",
                 "text": "The call never returns.",
                 "cites": [{"document": "the manual", "lines": "3"}],
                 "verdicts": {"dosbox-x": "differs"}},
                {"n": "101", "on": "does", "of": "dosbox-x", "vs": "differs", "row": "3",
                 "text": "A process that is its own parent returns before closing anything.",
                 "cites": [{"file": "src/dos.cpp", "lines": "6-7"}]},
            ],
            "sources": [
                {"where": "the manual", "url": "https://example.org/manual"},
                {"where": "src/dos.cpp", "url": "https://example.org/dos"},
            ],
        },
    },
    ("scry_mame", "register", "ym2151"): {
        "id": "ym2151:register:0x14",
        "scope": "ym2151",
        "key_ref": "0x14",
        "name": "Timer control",
        "entry": {
            "id": "ym2151:register:0x14",
            "kind": "register",
            "key": "0x14",
            "name": "Timer control",
            "scope": "ym2151",
            "rows": [
                {"n": "1", "on": "is", "of": "doc",
                 "text": "The timer control register holds the two timers.",
                 "cites": [{"document": "the manual", "lines": "50"}]},
                {"n": "2", "on": "does", "of": "doc",
                 "text": "A timer reset clears both timers.",
                 "cites": [{"document": "the manual", "lines": "51"}],
                 "verdicts": {"mame": "differs"}},
                {"n": "101", "on": "does", "of": "mame", "vs": "differs", "row": "2",
                 "text": "MAME reloads the timers without clearing them.",
                 "cites": [{"file": "3rdparty/ymfm/src/ymfm_opm.cpp", "lines": "54-55"}]},
            ],
            "sources": [
                {"where": "the manual", "url": "https://example.org/manual"},
                {"where": "3rdparty/ymfm/src/ymfm_opm.cpp",
                 "url": "https://example.org/mame/ymfm_opm.cpp"},
            ],
        },
    },
}


def published_file(base: Path) -> Path:
    """The fixture's published base, which the build is handed in place of the installed one."""
    return base / "scry-kb" / "scry_kb_data" / DB_FILE


def set_base(base: Path, key: str, *, entries: tuple[tuple[str, str], ...] = ENTRIES) -> None:
    """Write one server's half of the fixture's published base: `entries` are the `(kind,
    source scheme)` of each entry it serves. Each non-empty half also holds the entry the home
    shows for that server, so a page built from the fixture has one entry to show."""
    path = published_file(base)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(SCHEMA)
        db.execute("insert or ignore into package(name) values(?)", (PACKAGES[key],))
        db.execute("insert or ignore into package(name) values(?)", (SHARED,))
        db.execute("delete from entry where package=?", (PACKAGES[key],))
        for entry in entries:
            _entry(db, PACKAGES[key], entry)
        if key == "mame" and entries is ENTRIES:
            _entry(db, PACKAGES[key], ("register", "ym2608"))
        # The DOSBox-X half always holds the call the home shows, so a half of any other entries
        # still has one entry there.
        if key == "dosbox-x" and entries and ("call", "rbil61") not in entries:
            _entry(db, PACKAGES[key], ("call", "rbil61"))


def _entry(db: sqlite3.Connection, package: str, entry: tuple[str, str]) -> None:
    kind, ref = entry
    data = ENTRY_DATA.get((package, kind, ref), {})
    db.execute("insert into entry(package, kind, ref, entry_id, scope, key_ref, name, payload) "
               "values(?, ?, ?, ?, ?, ?, ?, ?)",
               (package, kind, ref if ":" in ref else f"{ref}:x", data.get("id", ""),
                data.get("scope", ""), data.get("key_ref", ""), data.get("name", ""),
                json.dumps(data["entry"]) if data else ""))


def base_module(key: str) -> dict[str, str | bytes]:
    """The module of server `key` that names the packages its half of the base holds."""
    if key == "dosbox-x":
        return {"src/scry_dosbox_x/__init__.py": "",
                "src/scry_dosbox_x/knowledge.py": SOURCES_CODE[key]}
    return {"src/scry_mame/__init__.py": "", "src/scry_mame/knowledge/__init__.py": "",
            "src/scry_mame/knowledge/support.py": SOURCES_CODE[key]}


def server(key: str, label: str, demo: str) -> dict[str, str | bytes]:
    files: dict[str, str | bytes] = {
        **base_module(key),
        "docs/reference/names.md": names_family(),
        "README.md": server_readme(key, label, demo),
        "REFERENCE.md": REFERENCE.format(key=key),
        "LICENSE": "MIT\n",
        "CONTRIBUTING.md": "# Contributing\n\nRun the checks.\n",
        "docs/logo.png": b"\x89PNG",
        "docs/reference/session.md": family("Session", "start"),
        "docs/reference/breakpoints.md": family("Breakpoints", "breakpoint_at", "watch_add",
                                                "scan"),
        "docs/reference/machine.md": family("Machine", "screen_view", "record", "state_write",
                                            "state_list", "perform", "promote"),
    }
    # The front page's own lead shows the front demo's picture from the repository.
    files[f"demos/{demo}/screen.png"] = b"\x89PNG"
    files[f"demos/{demo}/loop.webp"] = webp(640, 400, (500, 500, 1000, 2000))
    return files


def git_repo(root: Path, files: dict[str, str | bytes]) -> None:
    root.mkdir(parents=True)
    for rel, body in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, bytes):
            f.write_bytes(body)
        else:
            f.write_text(body, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)


def track(repo: Path, rel: str, body: str | bytes) -> None:
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(body, bytes):
        f.write_bytes(body)
    else:
        f.write_text(body, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)


def make(base: Path) -> Path:
    git_repo(base / "scry-mame", server("mame", "MAME", "gridlee"))
    git_repo(base / "scry-dosbox-x", server("dosbox-x", "DOSBox-X", "monkey"))
    git_repo(base / "scry-core", core_files())
    for key in PACKAGES:
        set_base(base, key)
    return base


def demo_data(demo: str, *, scry: bool = True) -> dict[str, object]:
    """What a demo's `demo.json` holds: two moments, a story and a try-it sentence."""
    data: dict[str, object] = {
        "title": f"{demo.title()}: a demo of the game",
        "description": f"The {demo} demo drops a coin and reads it back.",
        "sentence": f"the {demo} demo, run by its own script.",
        "ask": f"What is the {demo} score?",
        "alt": f"{demo} in play",
        "moments": [{"text": "The input drops a coin.", "ms": 1000},
                    {"text": "The state is loaded back.", "ms": 3000}],
        "story": "SCRY read the score.",
        "try_it": f"Fetch the {demo} ROM and "
                  "[add a breakpoint](../../docs/reference/breakpoints.md).",
    }
    if scry:
        data["scry"] = "It scans the game's score and reads it back."
    return data


def write_demo(root: Path, key: str, name: str, *, video: bytes = b"", listed: bool = True) -> None:
    """A demo's folder under `root`, with its media, listed last in its server's order."""
    folder = root / key / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "demo.json").write_text(json.dumps(demo_data(name)), encoding="utf-8")
    (folder / "screen.png").write_bytes(b"\x89PNG")
    (folder / "loop.webp").write_bytes(webp(640, 400, (500, 500, 1000, 2000)))
    if video:
        (folder / "loop.webm").write_bytes(video)
    index = root / key / "index.json"
    order = json.loads(index.read_text())["order"] if index.is_file() else []
    if listed and name not in order:
        index.write_text(json.dumps({"order": [*order, name]}), encoding="utf-8")


def edit_demo(root: Path, key: str, name: str, **changes: object) -> None:
    """Set fields of a demo's `demo.json`; a value of None takes the field out."""
    f = root / key / name / "demo.json"
    data = json.loads(f.read_text())
    for field, value in changes.items():
        if value is None:
            data.pop(field, None)
        else:
            data[field] = value
    f.write_text(json.dumps(data), encoding="utf-8")


def drop_demo(root: Path, key: str, name: str) -> None:
    """Take a demo's folder and its place in the order away."""
    shutil.rmtree(root / key / name)
    index = root / key / "index.json"
    order = [n for n in json.loads(index.read_text())["order"] if n != name]
    index.write_text(json.dumps({"order": order}), encoding="utf-8")


def make_content(root: Path) -> Path:
    """The demos the fixture servers' fronts list, as the site holds them."""
    for key in ("mame", "dosbox-x"):
        front = "gridlee" if key == "mame" else "monkey"
        for name in dict.fromkeys([front, *CAROUSEL_DEMOS[key]]):
            video = b"webm" * 8 if name in ("lineup", "mines") else b""
            write_demo(root, key, name, video=video)
    return root
