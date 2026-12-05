"""The gateway: the carousel, what it can do, the knowledge base, the doors and the install.

The section headings and their leads are `templates/landing.html`; a slide is one demo's own
README, its motion block and its lead; every word about a server is read out of its README."""

from __future__ import annotations

import html
import posixpath
import re
from dataclasses import dataclass, replace

from scry_site import example, motion
from scry_site.sources import Invalid, Page, Repo

#: The demos the carousel shows, in the order it shows them, and the server each slide is read
#: from. A demo both servers run is one slide, from the server named here. The mosaic below the
#: hero shows the same demos, one card each.
CAROUSEL = (("dosbox-x", "mines"), ("mame", "lineup"), ("dosbox-x", "monkey"),
            ("mame", "speedf"), ("dosbox-x", "dpaint"), ("dosbox-x", "bricks"),
            ("dosbox-x", "rechip"), ("mame", "starfire"), ("mame", "gridlee"),
            ("mame", "tekken"))
#: The most words one demo card's sentence carries.
DEMO_WORDS = 20
#: What a developer can do with the machine, and the tools that do it, spelled the same by every
#: server. A tool named here is in both references; a capability without a shared name names none.
CAPABILITIES = (
    ("Break where it matters",
     "Stop at an address, or on the instruction that changes a byte, and the reply names it.",
     ("breakpoint_at", "watch_add")),
    ("Ask by name",
     "With your program's symbols loaded, a name and its address are the same thing.",
     ("symbols_find", "read_memory")),
    ("Hunt a value down",
     "Scan memory and narrow it with every new value you see, until one byte is left.",
     ("scan",)),
    ("See what the machine shows",
     "Read the screen at any stop, or record exactly the frames you need.",
     ("screen_view", "record")),
    ("Go back to any moment",
     "Save the whole machine at any point, and load it back.",
     ("state_write", "state_list")),
    ("Replay it as a test",
     "Run a list of calls as one, and save what you learned into your repository.",
     ("perform", "promote")),
)


@dataclass(frozen=True)
class Demo:
    """A demo as a demo page shows the others: its name, its sentence, its pages and its picture."""

    name: str
    title: str
    says: str
    pages: tuple[Page, ...]
    clip: motion.Clip


@dataclass(frozen=True)
class Server:
    """What the gateway shows of one server, its markdown already rendered."""

    repo: Repo
    lede: str
    needs: str
    clone: str
    clients: tuple[tuple[str, str, str, str], ...]
    question: tuple[str, str, str]
    reference: str
    first_demo: str


@dataclass(frozen=True)
class Slide:
    """One demo as the carousel shows it: its page, its clip, and the pair its lead carries."""

    page: Page
    name: str
    server: str
    tag: str
    clip: motion.Clip
    alt: str
    rows: tuple[tuple[str, str], ...]
    video: bool

    @property
    def base(self) -> str:
        """Where its media sit, from the page the carousel is on."""
        return posixpath.dirname(self.page.out) + "/"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _motif(key: str) -> str:
    """The mark a server's door wears: its own box, or the site's plain one until it has one."""
    return {"mame": "mame-box", "dosbox-x": "dos-box"}.get(key, "door-plain")


def _install(servers: list[Server]) -> tuple[str, str]:
    """The machine switch and the three steps, and the rules that show the chosen blocks."""
    names = [[c[0] for c in s.clients] for s in servers]
    if any(n != names[0] for n in names):
        raise Invalid(f"the READMEs list different clients: {names}")
    switch = "".join(
        f'<label><input type="radio" name="srv" id="srv-{s.repo.key}"'
        f'{" checked" if i == 0 else ""}>{html.escape(s.repo.label)}</label>'
        for i, s in enumerate(servers))
    strip = "".join(
        f'<label><input type="radio" name="cli" id="cli-{_slug(n)}"'
        f'{" checked" if i == 0 else ""}>{html.escape(n)}</label>'
        for i, n in enumerate(names[0]))
    get = "".join(f'<div class="for-{s.repo.key}"><p>{s.needs}</p>{s.clone}</div>'
                  for s in servers)
    panels = []
    for i, n in enumerate(names[0]):
        blocks = "".join(f'<div class="for-{s.repo.key}"><p>{s.clients[i][1]}</p>'
                         f"{example.pane(s.clients[i][2], s.clients[i][3], copy=True)}</div>"
                         for s in servers)
        panels.append(f'<div class="panel" data-cli="{_slug(n)}">{blocks}</div>')
    ask = "".join(f'<div class="for-{s.repo.key}">{s.question[0]}{example.ask_html(s.question[1])}'
                  f'<div class="muted">{s.question[2]}</div></div>' for s in servers)
    css = ",\n".join(f'.install:has(#cli-{_slug(n)}:checked) .panel[data-cli="{_slug(n)}"]'
                     for n in names[0]) + "{display:block}\n"
    css += ",\n".join(f".install:has(#srv-{s.repo.key}:checked) .for-{o.repo.key}"
                      for s in servers for o in servers if o is not s) + "{display:none}"
    section = (
        f'<fieldset class="switch"><legend>Your machine</legend>{switch}</fieldset>'
        '<ol class="steps-n">'
        f"<li><h3>Get the server</h3>{get}</li>"
        f'<li><h3>Add it to your client</h3><fieldset class="clients"><legend>Your client'
        f'</legend>{strip}</fieldset>{"".join(panels)}</li>'
        f"<li><h3>Ask your first question</h3>{ask}</li></ol>")
    return section, css


def capabilities() -> str:
    """The six cards: what a developer can do, and the tools that do it."""
    cards = []
    for head, says, tools in CAPABILITIES:
        names = " ".join(f"<code>{html.escape(t)}</code>" for t in tools)
        cards.append(f'<li><h3>{html.escape(head)}</h3><p>{says}</p>'
                     f'<p class="tools">{names}</p></li>')
    return (f'<ul class="asks caps">{"".join(cards)}</ul>'
            '<p class="more">Each of these is a tool, with its own page and an example: '
            '<a href="reference/index.html">the reference</a>.</p>')


def card(d: Demo, here: str, *, lazy: bool = True) -> str:
    """A demo as a card: its picture moving, its name and its sentence, linked to its page."""
    first = d.pages[0]
    href = posixpath.relpath(first.out, here)
    base = posixpath.relpath(posixpath.dirname(first.out), here) + "/"
    return (f'<li><a href="{href}">{motion.picture(base, d.clip, "", lazy=lazy)}'
            f"<div><b>{html.escape(d.title)}</b><span>{d.says}</span></div></a></li>")


def _card_sentence(text: str) -> str:
    """A demo's sentence as its card shows it: whole when it fits the card's words, otherwise
    the clauses that do, so a long README line still reads as one sentence."""
    if len(text.split()) <= DEMO_WORDS:
        return text
    clauses = re.split(r"(?<=[,;]) ", text)
    kept = clauses[0]
    for clause in clauses[1:]:
        if len(f"{kept} {clause}".split()) > DEMO_WORDS:
            break
        kept = f"{kept} {clause}"
    return kept.rstrip(",;") + "."


def mosaic(groups: list[tuple[Repo, list[Demo]]]) -> str:
    """The demos below the hero, one column per server: each card its picture, its name and its
    sentence, linking to that server's page of it."""
    columns = []
    for repo, demos in groups:
        tag = "mame" if repo.key == "mame" else "dos"
        cards = "".join(card(replace(d, says=_card_sentence(d.says)), ".") for d in demos)
        columns.append(f'<div><h3><span class="tag {tag}">{html.escape(repo.label)}</span></h3>'
                       f'<ul class="shots">{cards}</ul></div>')
    return f'<div class="demo-servers">{"".join(columns)}</div>'


def doors(servers: list[Server]) -> str:
    """One door per server: its mark, its README lede and its own menu. Its install opens the
    install with that server chosen, so the commands match what the reader came for."""
    boxes = []
    for s in servers:
        prompt = ('<p class="prompt" aria-hidden="true">C:\\SCRY&gt;<span class="cur"></span></p>'
                  if _motif(s.repo.key) == "dos-box" else "")
        boxes.append(
            f'<article class="{_motif(s.repo.key)} door"><h3>{html.escape(s.repo.label)}</h3>'
            f'<p class="lede">{s.lede}</p><ul class="menu">'
            f'<li><a href="#install" data-srv="srv-{s.repo.key}">Install</a></li>'
            f'<li><a href="{s.first_demo}">Demos</a></li>'
            f'<li><a href="{s.reference}">Reference</a></li>'
            '<li><a href="knowledge/index.html">Knowledge base</a></li>'
            f'<li><a href="https://github.com/scry-mcp/{s.repo.name}">GitHub</a></li>'
            f"</ul>{prompt}</article>")
    return f'<div class="doors">{"".join(boxes)}</div>'


def _picture(s: Slide, first: bool) -> str:
    """The slide's moving picture: its clip as a muted video where it has one, its animated WebP
    otherwise, and the still through the reduced-motion source or the video's poster. Only the
    first animated WebP loads with the page; every other slide waits to be reached."""
    pad = (0.75 - 1 / s.clip.aspect) / 2 * 100
    style = f"--ar:{s.clip.aspect:.4f};--pad:{pad:.2f}%"
    if s.video:
        return (f'<div class="crt" style="{style}"><video muted autoplay loop playsinline '
                f'preload="none" poster="{s.base}screen.png" data-src="{s.base}loop.webm" '
                f'aria-label="{html.escape(s.alt)}"></video></div>')
    load = f' src="{s.base}loop.webp"' if first else f' data-src="{s.base}loop.webp"'
    return (f'<div class="crt" style="{style}"><picture>'
            '<source media="(prefers-reduced-motion: reduce)" '
            f'srcset="{s.base}screen.png"><img{load} width="{s.clip.width}" '
            f'height="{s.clip.height}" alt="{html.escape(s.alt)}"></picture></div>')


def _pair(s: Slide) -> str:
    """The slide's two blocks, in the demo's own words: what was asked, and what SCRY did."""
    return ('<ol class="exchange slide-exchange" aria-label="One request about the game above: '
            'what you ask and what SCRY does">' + "".join(
                f'<li><b>{html.escape(label)}</b><div class="said">{cell}</div></li>'
                for label, cell in s.rows) + "</ol>")


def carousel(slides: list[Slide]) -> str:
    """The demos of both servers, one at a time: its clip and its two blocks, with the deck that
    steps them and the sound control that opens the active clip."""
    if not slides:
        raise Invalid("the carousel shows no demo")
    shown, picks = [], []
    count = len(slides)
    first = slides[0]
    first_s = (first.clip.ms + 999) // 1000
    for n, s in enumerate(slides, 1):
        active = n == 1
        head = (f'<p class="slide-head"><span class="tag {s.tag}">'
                f"{html.escape(s.server)}</span><b>{html.escape(s.name)}</b></p>")
        shown.append(
            f'<article class="slide{" is-active" if active else ""}" role="group" data-slide '
            f'data-clipms="{s.clip.ms}" aria-roledescription="slide" '
            f'aria-label="{n} of {count}: {html.escape(s.name)}, {html.escape(s.server)}" '
            f'aria-hidden="{"false" if active else "true"}">{_picture(s, n == 1)}'
            f'<div class="slide-copy">{head}{_pair(s)}</div></article>')
        picks.append(
            f'<li><button type="button" data-pick="{n - 1}" '
            f'aria-current="{"true" if active else "false"}">'
            f'<span class="n" aria-hidden="true">{n:02d}</span>'
            f'<span class="name">{html.escape(s.name)}</span>'
            f'<span class="tag {s.tag}">{html.escape(s.server)}</span></button></li>')
    sound = (
        '<button type="button" class="sound-btn" data-carousel-sound aria-pressed="false" '
        f'aria-label="{"Turn the sound on" if first.video else "This clip has no sound"}" '
        f'title="{"Turn the sound on" if first.video else "This clip has no sound"}"'
        f'{" disabled" if not first.video else ""}>'
        '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
        '<path d="M11 5 6 9H3v6h3l5 4z" fill="currentColor"/>'
        '<g stroke="currentColor" stroke-width="2" stroke-linecap="round" fill="none">'
        '<path class="on-waves" d="M15.5 9a4.2 4.2 0 0 1 0 6M18.5 6.5a8.4 8.4 0 0 1 0 11"/>'
        '<path class="off-slash" d="M16 9.5l5 5M21 9.5l-5 5"/></g></svg></button>')
    return (
        '<div class="carousel" role="region" data-carousel aria-roledescription="carousel" '
        'aria-label="Demos of MAME and DOSBox-X">\n'
        '<div class="carousel-stage">\n' + sound + "\n" + "\n".join(shown) + "\n</div>\n"
        '<div class="carousel-ctl">\n'
        '<div class="carousel-deck">\n'
        '<div class="carousel-buttons">\n'
        '<button type="button" class="c-btn" data-carousel-prev aria-label="Previous demo">'
        '&#9664;&#xFE0E; Previous</button>\n'
        '<button type="button" class="c-btn" data-carousel-play aria-label="Pause the carousel">'
        '<span data-carousel-play-label>Pause</span></button>\n'
        '<button type="button" class="c-btn" data-carousel-next aria-label="Next demo">'
        'Next &#9654;&#xFE0E;</button>\n'
        '</div>\n'
        '<div class="carousel-meter">\n'
        f'<span class="carousel-count"><b data-carousel-count>01</b> / {count:02d}</span>\n'
        '<div class="carousel-progress" role="progressbar" aria-label="Time until the next demo" '
        'aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" '
        f'aria-valuetext="Next demo in {first_s} s" data-carousel-progress><span></span></div>\n'
        f'<span class="carousel-time" data-carousel-time>Next demo in {first_s} s</span>\n'
        '</div>\n</div>\n'
        '<div>\n'
        '<p class="pick-head" id="pick-label">Choose a demo</p>\n'
        '<ol class="carousel-picker" aria-labelledby="pick-label">\n' + "\n".join(picks) +
        "\n</ol>\n</div>\n</div>\n</div>")


def slots(servers: list[Server], slides: list[Slide], *, demos: str, knowledge_html: str
          ) -> tuple[dict[str, str], str]:
    """What the gateway's template is filled with, and the style its install switches need."""
    install, css = _install(servers)
    labels = [s.repo.label for s in servers]
    return {"install": install, "carousel": carousel(slides), "demos": demos,
            "capabilities": capabilities(), "doors": doors(servers),
            "knowledge": knowledge_html,
            "kicker": f"MCP servers for {' and '.join(labels)}",
            "pick": f"Pick {' or '.join(labels)}"}, css
