"""What each server's knowledge base serves, counted from the published file by the base's own
code, and the two places the site shows it: a section of the home and the page "Knowledge base".

The counts are never typed: a build opens the published base, in a process of its own, and asks
it what each server's half holds."""

from __future__ import annotations

import html
import json
import re
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scry_site import example
from scry_site.sources import TAGS, Invalid, Repo, server_tag

OUT = "knowledge/index.html"
DESCRIPTION = ("What MAME and DOSBox-X call the numbers in a reply, and what their knowledge "
               "bases serve.")
#: How many of the entry's rows the visible pane shows before the whole reply is unfolded.
PANED_ROWS = 3
TITLE = "Knowledge base"
#: The heading each server's reference gives its own section on the base, as an anchor.
SECTION = "knowledge-base"
#: Where each server names the packages of its half of the base: its module and the constant.
HALVES = {"dosbox-x": ("scry_dosbox_x.knowledge", "ROWS_SOURCES"),
          "mame": ("scry_mame.knowledge.support", "SOURCES")}
#: The published base's file name, in the `scry-kb` checkout's package data.
DB_GLOB = "scry-kb-*.sqlite"
#: A source an entry cites, by the scheme of its reference: what the page calls it.
SCHEMES = {"rbil61": "Ralf Brown's Interrupt List",
           "dosbox-x": "DOSBox-X's source, at the commit the entries cite",
           "mame": "MAME's source, at the release the entries cite",
           "datasheet": "The makers' datasheets and manuals"}
#: Where a reader opens an emulator's source as a whole, at the pin the base names.
TREES = {"dosbox-x": "https://github.com/joncampbell123/dosbox-x/tree/{pin}",
         "mame": "https://github.com/mamedev/mame/tree/{pin}"}
#: The entry the home shows for each server, chosen as the prototype chose it: its kind, key and
#: scope. A base that no longer holds it is shown another entry of that server's half, one with a
#: row where the server differs.
WANTED = {"mame": ("register", "0x100", "ym2608"),
          "dosbox-x": ("call", "0x21/0x4C", "ibm-pc")}
#: The chips the section's sell names, by the base's scope and the name a person reads.
CHIPS = (("ym2608", "Yamaha YM2608"), ("ym2151", "Yamaha YM2151"),
         ("ym2612", "Yamaha YM2612"), ("ym2203", "Yamaha YM2203"),
         ("ym2610", "Yamaha YM2610"), ("ym3812", "Yamaha YM3812"),
         ("ym3526", "Yamaha YM3526"), ("ymf262", "Yamaha YMF262"),
         ("ymf278b", "Yamaha YMF278B"), ("okim6295", "OKI MSM6295"),
         ("ppu2c0x", "NES PPU"), ("sega315_5313", "Sega 315-5313"),
         ("sega315_5124", "Sega 315-5124"))
#: Where else to look when a base no longer holds the entry above, by server: the kind to search
#: and the scope to search it in (none for every scope of that kind).
FALLBACK = {"mame": tuple(("register", scope) for scope, _ in CHIPS),
            "dosbox-x": (("call", "ibm-pc"),)}

# Runs with the checkouts' `src` folders and the standard library alone on its path (`-S` leaves
# site-packages out, `-B` writes no bytecode into a checkout), so the published file's path
# arrives as an argument instead of being found by an installed package.
_ASK = """
import importlib, json, sys
from collections import Counter
sys.path[:0] = sys.argv[1:3]
from scry_core.knowledge import shared
from scry_core.knowledge.base import Base
from scry_core.knowledge.sources import SCHEMES
base = Base.open(sys.argv[5], sources=tuple(
    getattr(importlib.import_module(sys.argv[3]), sys.argv[4])))


def scheme(place):
    # A cite says where it is, not which scheme: the url it opens names the tree.
    url = place.get("url", "")
    for name in ("dosbox-x", "mame"):
        if url.startswith(SCHEMES[name].opens_at.split("{pin}")[0]):
            return name
    return "rbil61" if url == SCHEMES["rbil61"].opens_at else "datasheet"


entries = list(base.entries())
kinds = Counter(e.kind for e in entries)
cited = Counter(scheme(s) for e in entries for s in base.whole(e)["sources"])
print(json.dumps({
    "served": len(base), "kinds": kinds.most_common(), "cited": cited.most_common(),
    "opens": {name: s.opens_at for name, s in SCHEMES.items()}, "pins": dict(shared.PINS)}))
"""


#: The entry the home shows for a server: the one it is asked for, else the first entry of the
#: fallback's kind in each of its scopes whose entry has a row where the server differs. The
#: reply is the base's own, never typed here.
_PICK = """
import importlib, json, sys
sys.path[:0] = sys.argv[1:3]
from scry_core.knowledge.base import Base
base = Base.open(sys.argv[5], sources=tuple(
    getattr(importlib.import_module(sys.argv[3]), sys.argv[4])))


def differs(entry):
    return any(r.get("of") == server and r.get("vs") == "differs"
               for r in entry.get("rows", []))


def pick(kind, key, scopes):
    found = base.search(kind, key, "", "", tuple(scopes), 50)
    for e in found.entries:
        whole = dict(base.whole(e))
        if differs(whole):
            return whole, found.examined
    return None, found.examined


kind, key, scope, server = sys.argv[6:10]
whole, examined = pick(kind, key, (scope,))
if whole is None:
    for other, scope in json.loads(sys.argv[10]):
        whole, examined = pick(other, "", (scope,) if scope else ())
        if whole is not None:
            break
# The base alone decides where a cite opens, line anchor included.
cites = {}
for row in (whole or {}).get("rows", []):
    got = base.row(f"{whole['id']}#{row['n']}")
    cites[row["n"]] = got["rows"][0]["cites"] if got else []
print(json.dumps({"entry": whole, "examined": examined, "cites": cites}))
"""


@dataclass(frozen=True)
class Served:
    """What one server's base serves: how many entries, how many of each kind, and the sources
    its entries cite, each with where a reader opens it. `entry` is the one entry the home and
    the knowledge page show, `cites` the base's own cites of each of its rows (with the address
    each opens, by row number), and `examined` how many the base searched to answer with it."""

    repo: Repo
    served: int
    kinds: tuple[tuple[str, int], ...]
    sources: tuple[tuple[str, str], ...]
    entry: dict[str, Any]
    cites: dict[str, list[dict[str, Any]]]
    examined: int = 0


def database(base: Path) -> Path:
    """The published base: the file the installed `scry_kb_data` package serves, else the one the
    `scry-kb` checkout beside the three keeps as package data."""
    try:
        from scry_kb_data import DB as PUBLISHED  # type: ignore[import-untyped]
    except ModuleNotFoundError as e:
        if e.name != "scry_kb_data":
            raise
    else:
        return Path(PUBLISHED)
    found = sorted((base / "scry-kb" / "scry_kb_data").glob(DB_GLOB))
    if len(found) != 1:
        raise Invalid(f"no published knowledge base: scry_kb_data is not installed and "
                      f"{base / 'scry-kb' / 'scry_kb_data'} holds {len(found)} of {DB_GLOB}")
    return found[0]


def read(core: Repo, server: Repo) -> Served:
    """Ask `server`'s half of the published base what it serves. A base that cannot be loaded or
    serves nothing is refused: a count of nothing is not shown as a count."""
    module, attribute = HALVES[server.key]
    where = f"{server.name}: its knowledge base"
    try:
        done = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c", _ASK, str(core.root / "src"),
             str(server.root / "src"), module, attribute, str(database(server.root.parent))],
            capture_output=True, text=True, timeout=120, check=False)
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        raise Invalid(f"{where} could not be asked: {e}") from e
    if done.returncode != 0:
        last = done.stderr.strip().splitlines()[-1:] or ["no message"]
        raise Invalid(f"{where} did not load ({module}): {last[0]}")
    try:
        got = json.loads(done.stdout)
    except ValueError:
        raise Invalid(f"{where} did not answer with its counts: {done.stdout[:80]!r}") from None
    if not got["served"]:
        raise Invalid(f"{where} serves no entry")
    sources = []
    for scheme, _ in got["cited"]:
        opens = got["opens"].get(scheme, "")
        if scheme in TREES and scheme in got["pins"]:
            opens = TREES[scheme].format(pin=got["pins"][scheme])
        elif "{" in opens:
            opens = ""
        sources.append((scheme, opens))
    entry, cites, examined = chosen(core, server)
    return Served(server, got["served"], tuple((k, n) for k, n in got["kinds"]), tuple(sources),
                  entry, cites, examined)


def chosen(core: Repo, server: Repo) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]],
                                              int]:
    """The entry the home shows for `server`, read from the same published base: the entry the
    prototype chose while the base still holds it, else another entry of that server's half with
    a row where it differs, and the base's own cites of its rows. A base with no such entry is
    refused, because the home always shows one."""
    module, attribute = HALVES[server.key]
    where = f"{server.name}: its knowledge base"
    try:
        done = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c", _PICK, str(core.root / "src"),
             str(server.root / "src"), module, attribute, str(database(server.root.parent)),
             *WANTED[server.key], server.key,
             json.dumps([list(f) for f in FALLBACK[server.key]])],
            capture_output=True, text=True, timeout=120, check=False)
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        raise Invalid(f"{where} could not be asked for its example: {e}") from e
    if done.returncode != 0:
        last = done.stderr.strip().splitlines()[-1:] or ["no message"]
        raise Invalid(f"{where} did not load ({module}): {last[0]}")
    try:
        got = json.loads(done.stdout)
    except ValueError:
        raise Invalid(f"{where} did not answer with its example: {done.stdout[:80]!r}") from None
    if not got["entry"]:
        raise Invalid(f"{where} holds no {WANTED[server.key][0]} where {server.label} differs, "
                      "and the home shows one")
    return got["entry"], got["cites"], int(got["examined"])


def totals(path: Path) -> tuple[int, int, int]:
    """What the published file holds, counted from its own tables: entries, rows, documents."""
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as db:
        counts = [int(db.execute(f"select count(*) from {table}").fetchone()[0])
                  for table in ("entry", "row", "document")]
    return counts[0], counts[1], counts[2]


def _more_than(count: int) -> str:
    """`count` rounded down to a word a person writes: "more than 3,000", never the figure."""
    step = 10 if count < 1000 else 1000
    return f"more than {count // step * step:,}"


def sell(entries: int, rows: int, documents: int) -> str:
    """What the home sells the base with: what it is, what it covers and what every entry holds,
    a paragraph at a time. The figures are the published file's own, rounded down; what it covers
    is the machines and chips the sources hold."""
    counted = _more_than(documents)
    counted = counted[:1].upper() + counted[1:]
    return (
        '<p class="kb-sell">A database, not a wiki: every entry is read from a maker\'s document '
        'and held to what MAME or DOSBox-X does.</p>'
        f'<p class="kb-sell">{counted} datasheets and manuals, into '
        f'<strong>{_more_than(entries)} entries</strong> and <strong>{_more_than(rows)} rows'
        '</strong>.</p>'
        '<p class="kb-sell">The PC and its boards: the VGA and its Tseng, S3, Paradise and ATI '
        'chips, the Sound Blaster, the Gravis UltraSound and the OPL chips. The retro computers: '
        'the MSX, the TI-99/4A, the Atari 800 and the Tandy 1000.</p>'
        '<p class="kb-sell">The consoles: the NES, the Master System, the Mega Drive, the PC '
        'Engine, the Saturn and the Dreamcast. The arcade boards: Sega\'s System 16, Capcom\'s '
        'CPS, Namco\'s and Konami\'s.</p>'
        '<p class="kb-sell">The chips inside them run from the OKI MSM6295 and the Yamaha OPM, '
        'OPN and OPL family to the Sega VDPs, NES PPU and SID, through the Innovation SSI-2001. '
        'Every entry links to the maker\'s datasheet and to the line of MAME or DOSBox-X source '
        'that implements it, so you can read it outside the MCP.</p>')


def home(all_served: list[Served], counts: tuple[int, int, int]) -> str:
    """The home's section: the database's own figures, and one real entry of each server's half
    behind a switch, with where to read on."""
    if len(all_served) != 2:
        raise Invalid(f"the home switches between two servers' entries, and {len(all_served)} "
                      "are served")
    lead = ('<p class="lead">A name in a reply is explained, with the source it was checked '
            'against.</p>')
    buttons = []
    panels = []
    for i, s in enumerate(all_served):
        tab = TAGS[s.repo.key]
        away = "" if i == 0 else ' tabindex="-1"'
        buttons.append(
            f'<button type="button" role="tab" id="kb-tab-{tab}" '
            f'aria-selected="{"true" if i == 0 else "false"}" '
            f'aria-controls="kb-panel-{tab}"{away}>{html.escape(s.repo.label)}</button>')
        panels.append(
            f'<div class="kb-panel" id="kb-panel-{tab}" role="tabpanel" '
            f'aria-labelledby="kb-tab-{tab}"{" hidden" if i else ""}>'
            f"{_shown(s)}</div>")
    tabs = "".join(buttons)
    return (lead + sell(*counts)
            + f'<div class="known"><div class="kb-tabs" role="tablist" '
            f'aria-label="Choose a server">{tabs}</div>{"".join(panels)}</div>'
            f'<p class="more">Every entry in the <a href="{OUT}">{TITLE}</a> is checked against '
            'the source it cites. A number with no entry stays a number.</p>')


def line(href: str) -> str:
    """One sentence for the reference index, leading to the page."""
    return (f'<p class="muted">A reply names the numbers it shows from '
            f'<a href="{href}">the knowledge base</a>, whose entries are checked against their '
            f'source.</p>')


def column(s: Served, others: list[Served], links: list[tuple[str, str]]) -> str:
    """One server's half of the page: what its base serves, by kind and by source, one question
    asked of it, and where to read on. A source that is another emulator's is explained."""
    kinds = "".join(f"<li><code>{html.escape(k)}</code></li>" for k, _n in s.kinds)
    cited = "".join(
        "<li>" + (f'<a href="{html.escape(opens)}">{html.escape(SCHEMES.get(scheme, scheme))}</a>'
                  if opens else html.escape(SCHEMES.get(scheme, scheme))) + "</li>"
        for scheme, opens in s.sources)
    more = "".join(f'<li><a href="{href}">{text}</a></li>' for text, href in links)
    key = s.repo.key
    foreign = [o.repo.label for o in others if o.repo.key in dict(s.sources)]
    shared = (f'<p class="muted">Some of its entries name chips the other server\'s source also '
              f"implements, so they cite {html.escape(' and '.join(foreign))}'s source.</p>"
              if foreign else "")
    return (
        f'<section><h2 id="{key}">{html.escape(s.repo.label)}</h2>'
        f'<h3 id="{key}-kinds">What it names</h3><ul class="toollist kinds">{kinds}</ul>'
        f'<h3 id="{key}-sources">Checked against</h3><ul class="cited">{cited}</ul>{shared}'
        f'<h3 id="{key}-ask">Ask it</h3>{figure(s)}'
        f'<h3 id="{key}-more">Read on</h3><ul class="related">{more}</ul></section>')


def page(crumbs: str, columns: list[str]) -> str:
    return (
        f"{crumbs}<h1>{TITLE}</h1>"
        '<p class="lead">A reply calls a number by its name, and <code>knowledge_find</code> says '
        "what that number does.</p>"
        "<p>A name comes from your program's symbols first, then from the knowledge base MAME "
        "or DOSBox-X serves. Each entry is checked against the source it cites, and a number "
        "the base has no entry for stays a number.</p>"
        f'<div class="refcols">{"".join(columns)}</div>')


#: What each argument of `knowledge_find` asks for, in the words a reader needs under the call.
#: A test holds this to the signature the server's reference page prints.
EXPLAIN = {
    "id": "the entry's id, when you already know which entry you want",
    "kind": "what sort of number it is: a vector, a call, an error, a port, an IRQ, an address, "
            "an input, a device, a register or a command",
    "key": "the number itself, written as a reply prints it",
    "text": "words looked for in an entry's name, its aliases or its rows",
    "device": "a device, by its tag",
    "scope": "the chip or the system the number belongs to",
    "limit": "how many entries the answer may list",
}


def _args(call: str) -> str:
    """The call's own arguments as a short list of their own, each saying what it asks with,
    not only what the call asks."""
    names = list(dict.fromkeys(re.findall(r"(\w+)=", call)))
    items = "".join(f"<li><code>{html.escape(n)}</code> asks for {html.escape(EXPLAIN[n])}.</li>"
                    for n in names if n in EXPLAIN)
    return f'<ul class="args">{items}</ul>' if items else ""


def _cite(cite: dict[str, Any]) -> str:
    """A row's cite as the source the entry names, linked where the base gives it an address."""
    where = str(cite.get("file") or cite.get("document") or "")
    lines = str(cite.get("lines") or "")
    said = html.escape(f"{where}, lines {lines}" if lines else where)
    url = str(cite.get("url", ""))
    return f'<a href="{html.escape(url)}">{said}</a>' if url else said


def _first_cite(cites: dict[str, list[dict[str, Any]]], row: dict[str, Any]) -> dict[str, Any]:
    """The base's first cite of `row`, with its address."""
    return next(iter(cites.get(str(row.get("n")), [])), {})


def source_rows(entry: dict[str, Any], key: str, label: str,
                cites: dict[str, list[dict[str, Any]]]) -> str:
    """The three rows the entry's own sources fill: what the documents say, what the server does,
    and where the two differ. Every word is the entry's, and a cite is linked where it can be."""
    rows = [r for r in entry.get("rows", []) if isinstance(r, dict)] \
        if isinstance(entry.get("rows"), list) else []
    doc = next((r for r in rows if r.get("of", "doc") == "doc"), None)
    differs = next((r for r in rows if r.get("of") == key and r.get("vs") == "differs"), None)
    if doc is None or differs is None:
        raise Invalid(f"the knowledge base's entry {entry.get('name')!r} has no row where {label} "
                      "differs, and the home's rows are what its sources say")
    cited = next((r for r in rows if r.get("n") == differs.get("row")), doc)
    return (
        '<dl class="kb-list">'
        f'<div><dt>The documents say</dt><dd>{html.escape(str(doc.get("text", "")))} '
        f"{_cite(_first_cite(cites, doc))}.</dd></div>"
        f'<div><dt>What {html.escape(label)} does</dt>'
        f'<dd>{html.escape(str(differs.get("text", "")))} '
        f"{_cite(_first_cite(cites, differs))}.</dd></div>"
        f'<div><dt>Where they differ</dt><dd>The document says: '
        f'{html.escape(str(cited.get("text", "")))} '
        f'{html.escape(str(differs.get("text", "")))}</dd></div></dl>')


def _shown(s: Served) -> str:
    """What a server's panel shows: the entry read from the base with the rows its sources fill."""
    return figure(s) + source_rows(s.entry, s.repo.key, s.repo.label, s.cites)


def _reply(entry: dict[str, Any], examined: int) -> dict[str, Any]:
    """The reply `knowledge_find` answers with for one entry, field for field. Every value is
    the base's; only the shape of the reply is the tool's."""
    return {"summary": f"kind {entry['kind']} key {entry['key']}: {entry['name']}",
            "status": "ok",
            "query": {"kind": entry["kind"], "key": entry["key"]},
            "scope": [entry["scope"]],
            "entries_total": 1,
            "entries": [entry],
            "truncated": False,
            "examined": examined}


def _excerpt(rows: list[dict[str, Any]], key: str) -> tuple[list[dict[str, Any]], bool]:
    """The rows the pane shows and whether the excerpt stops where the server differs: through
    the first document row `key` differs on, or the first PANED_ROWS when none does."""
    stop = next((i for i, r in enumerate(rows)
                 if isinstance(r.get("verdicts"), dict) and r["verdicts"].get(key) == "differs"),
                None)
    taken = rows[:PANED_ROWS] if stop is None else rows[:stop + 1]
    shown = []
    for row in taken:
        said: dict[str, Any] = {"n": str(row.get("n", "")), "text": str(row.get("text", ""))}
        if "verdicts" in row:
            said["verdicts"] = row["verdicts"]
        shown.append(said)
    return shown, stop is not None


def _pane_reply(summary: str, name: str, rows: list[dict[str, Any]]) -> str:
    """The excerpt as the reply's own text: its summary, the entry's name and the rows shown.
    The closing brackets share a line so every excerpt the pane can hold fits its height."""
    body = ",\n".join("        " + json.dumps(r, ensure_ascii=False) for r in rows)
    return ("{\n"
            f'  "summary": {json.dumps(summary, ensure_ascii=False)},\n'
            '  "entries": [{\n'
            f'    "name": {json.dumps(name, ensure_ascii=False)},\n'
            '    "rows": [\n' + body + "\n    ]}]\n}")


_CODE = re.compile(r"`([^`]+)`")


def _inline(text: str) -> str:
    """`text` as the page shows it, a `` `code span` `` in `<code>` and everything else escaped."""
    parts, at = [], 0
    for m in _CODE.finditer(text):
        parts += [html.escape(text[at:m.start()]), f"<code>{html.escape(m[1])}</code>"]
        at = m.end()
    return "".join(parts) + html.escape(text[at:])


_DOS_CALL = re.compile(r"0x([0-9A-Fa-f]+)/0x([0-9A-Fa-f]+)")


def _call_name(key: str) -> str:
    """A DOS call's key as the programmer who calls it names it: `0x21/0x4C` is
    `INT 21h with AH=4Ch`. A key of another shape is nothing this formatter knows."""
    m = _DOS_CALL.fullmatch(key)
    return f"INT {m[1]}h with AH={m[2]}h" if m else ""


def _ask(entry: dict[str, Any], label: str) -> str:
    """The entry as a person asks about it: the thing named the way its own reader names it,
    then what the manual says and where `label` does something else."""
    key, name = str(entry["key"]), str(entry["name"])
    call = _call_name(key) if entry["kind"] == "call" else ""
    if entry["kind"] == "register":
        chip = dict(CHIPS).get(str(entry["scope"]), str(entry["scope"]))
        return (f"The {name} of the {chip} is register {key}. What does the manual say it "
                f"does, and where does {label} do something else?")
    if call:
        return (f"What does {call} do? What does the manual say it does, and where does "
                f"{label} do something else?")
    subject = f"The {name} call is {key}" if entry["kind"] == "call" \
        else f"The {name} {entry['kind']} is {key}"
    return (f"{subject}. What does the manual say it does, and where does {label} do "
            "something else?")


def figure(s: Served) -> str:
    """The example of `s`'s entry: the ask in a person's words, the call it answers, an excerpt
    of the reply headed for what it is, and the whole reply in a closed `<details>`. Not one
    word of the reply is typed here: it is the entry the base answered with."""
    entry = s.entry
    rows = [r for r in entry.get("rows", []) if isinstance(r, dict)] \
        if isinstance(entry.get("rows"), list) else []
    shown, cut = _excerpt(rows, s.repo.key)
    label = s.repo.label
    call = (f'knowledge_find(kind="{entry["kind"]}", key="{entry["key"]}", '
            f'scope="{entry["scope"]}")')
    ask = _ask(entry, label)
    if cut:
        reads = (f"The pane is an excerpt: the reply's first {len(shown)} rows, up to the first "
                 f"row where {label} differs. The whole reply is below, all {len(rows)} rows "
                 "with the line each cites.")
    else:
        reads = (f"The pane is an excerpt: the reply's first {len(shown)} rows. The whole reply "
                 f"is below, all {len(rows)} rows with the line each cites.")
    reply = _reply(entry, s.examined)
    return (
        f'<figure class="try kb-wide">'
        f'<figcaption><span class="{server_tag(s.repo.key)}">{html.escape(label)}</span>'
        f'</figcaption><div class="steps">{example.ask_html(html.escape(ask))}'
        '<div class="pair">'
        + example.pane("text", call)
        + example.pane("json", _pane_reply(str(reply["summary"]), str(entry["name"]), shown),
                       label=f"Reply, an excerpt <small>{len(shown)} of {len(rows)} rows</small>")
        + f'</div><div class="read-note"><p class="reads">{_inline(reads)}</p>'
        + f"{_args(call)}</div>"
        '<details class="whole"><summary>The whole reply</summary>'
        + example.pane("json", json.dumps(reply, indent=2, ensure_ascii=False), label="JSON")
        + "</details></div></figure>")
