"""Small git repositories in the shape the three SCRY repositories have, for the build's tests."""

from __future__ import annotations

import json
import shutil
import struct
import subprocess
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


def core_files() -> dict[str, str | bytes]:
    """The part of scry-core the site renders."""
    return {
        "README.md": f"# scry-core\n\nShared.\n\n## Credits\n\n{CREDITS}\n",
        "docs/file-names.md": "# File names\n\nOne rule. See [the README](../README.md).\n"}


def server(key: str, label: str, demo: str) -> dict[str, str | bytes]:
    files: dict[str, str | bytes] = {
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
