"""Build the SCRY site from checkouts of scry-core, scry-mame and scry-dosbox-x.

Prints one JSON line (pages, copied files, internal links followed) and exits 0; or writes
nothing, prints INVALID with the reason, and exits 3.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import posixpath
import re
import shutil
import sys
import tempfile
from collections.abc import Callable
from importlib import resources
from pathlib import Path

from scry_site import (
    analytics,
    content,
    demos,
    example,
    home,
    knowledge,
    motion,
    reference,
    render,
    seo,
    sources,
)
from scry_site.check import NOT_FOUND, check
from scry_site.sources import GROUPS, Family, Invalid, Page, Repo, collect, read, repos

TAGLINE = "MCP servers that hold MAME or DOSBox-X open so your AI client can debug the program " \
          "inside."
_KEY = re.compile(r"\{\{([a-z_]+)\}\}")


def template(name: str, **fill: str) -> str:
    """Fill every `{{key}}` in one pass, so a key that appears inside a value stays as text."""
    text = resources.files("scry_site").joinpath("templates", name).read_text(encoding="utf-8")
    # a line that holds only a placeholder which came out empty goes; no other line is touched
    text = re.sub(r"^[ \t]*\{\{([a-z_]+)\}\}\n", lambda m: m[0] if fill[m[1]] else "", text,
                  flags=re.M)
    return _KEY.sub(lambda m: fill[m[1]], text)


def credits_line(core: Repo) -> str:
    """The credits line every SCRY README closes with, rendered once for every page's footer.
    The site's line names Optimiza and links it to its GitHub; the README keeps the author."""
    body = sources.section(read(core, "README.md"), "Credits", "scry-core/README.md").strip()
    if "\n" in body or not body.startswith(sources.CREDITS_SITE):
        raise Invalid("scry-core/README.md: '## Credits' must hold one line that the site "
                      f"rewrites to '{sources.CREDITS_SITE}'; it holds: {body[:80]!r}")
    return inline(body)


def inline(md: str) -> str:
    return render.markdown(md).strip().removeprefix("<p>").removesuffix("</p>")


def describe(page: Page) -> str:
    """The page's first paragraph as one line of at most 200 characters, else its title."""
    md, hidden = page.markdown, sources.masked(page.markdown)
    for m in re.finditer(r"(?:^[^\n]*\S[^\n]*(?:\n|\Z))+", hidden, re.M):
        block = md[m.start():m.end()]
        if block[0].isalpha() or block[0] in "`_" or re.match(r"\*\S", block):
            text = render.plain(block)
            if not text:
                continue
            return short(text)
    return page.title


def short(text: str) -> str:
    if len(text) <= 200:
        return text
    return text[:200].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def llms_txt(rs: list[Repo], pages: list[Page]) -> str:
    """The pages that have a markdown twin, by repository and group, then the knowledge base's page,
    which is built whole and has none, as llmstxt.org lays out."""
    lines = ["# SCRY", "", f"> {TAGLINE}", ""]
    order = {g: i for i, (g, _) in enumerate((*GROUPS, ("core", "")))}
    for r in rs:
        ps = sorted((p for p in pages if p.repo is r), key=lambda p: (order[p.group], p.order))
        lines += [f"## {r.label}", ""]
        lines += [f"- [{p.title}]({twin_path(p)}): {describe(p)}" for p in ps]
        if any(p.group == "demos" for p in ps):
            lines.append(f"- [{r.label} demos]({demos_index(r.key)}): every demo of {r.label}.")
        lines.append("")
    lines += ["## Site", "", f"- [{knowledge.TITLE}]({knowledge.OUT}): {knowledge.DESCRIPTION}", ""]
    return "\n".join(lines)


def twin_path(page: Page) -> str:
    return page.out.removesuffix(".html") + ".md"


def demos_index(key: str) -> str:
    """Where a server's demos index is built."""
    return f"{key}/demos/index.html"


def rel(target: str, out: str) -> str:
    return posixpath.relpath(target, posixpath.dirname(out) or ".")


def mark_here(mark: str, current: str) -> str:
    """The attribute that marks a link as the page the reader is on."""
    return ' aria-current="page"' if mark and mark == current else ""


def crumbs(out: str, trail: list[tuple[str, str]]) -> str:
    """`... / here`: each step but the last a link. On a server's page the first step is the
    server itself, so every href of the trail stays inside its site."""
    steps = [f'<a href="{rel(href, out)}">{html.escape(text)}</a>' for text, href in trail[:-1]]
    steps.append(f"<span>{html.escape(trail[-1][0])}</span>")
    slash = '<span aria-hidden="true">/</span>'
    return f'<p class="crumbs">{slash.join(steps)}</p>'


#: A row: its text, its page, its `aria-current` value ("" for none) and its nested sections.
Item = tuple[str, str, str, list[tuple[str, str]]]


def side(title: str, about: str, summary: str, groups: list[tuple[str, list[Item]]], kind: str,
         out: str, head: str = "", named: str = "") -> str:
    """The side list: closed above the page on a phone, open beside it on a desktop. The page
    that is open carries its own sections nested under it. `head` opens it, on a desktop above
    the list's own scroll."""
    blocks = []
    for name, items in groups:
        rows = []
        for text, href, current, subs in items:
            here = f' aria-current="{current}"' if current else ""
            nested = "".join(f'<li><a href="#{i}">{html.escape(t)}</a></li>' for i, t in subs)
            sub = f'<ul class="sub">{nested}</ul>' if nested else ""
            rows.append(f'<li><a{here} href="{rel(href, out)}">{html.escape(text)}</a>{sub}</li>')
        grp = f'<p class="grp">{html.escape(name)}</p>' if name else ""
        blocks.append(f'{grp}<ul>{"".join(rows)}</ul>')
    lists = "".join(blocks)
    note = f'<p class="about">{about}</p>' if about else ""
    top = f'<div class="side-top">{head}</div>' if head else ""
    return (f'<nav class="side {kind}" id="side-list" aria-label="{html.escape(named or title)}">'
            f'<details class="side-m"><summary>{html.escape(summary)}</summary>{head}{note}{lists}'
            f'</details>{top}'
            f'<div class="side-d"><p>{html.escape(title)}</p>{note}{lists}</div></nav>')


def doc_side(pages: list[Page], current: Page, subs: list[tuple[str, str]]) -> str:
    """The side list of a repository's documents: its README, reference, demos, contributing."""
    groups = []
    named = (*GROUPS, ("core", ""))
    for group, label in named:
        ps = sorted((p for p in pages if p.repo is current.repo and p.group == group),
                    key=lambda p: p.order)
        if ps:
            items: list[Item] = [(p.label, p.out, "page" if p is current else "",
                                  subs if p is current else []) for p in ps]
            if group == "demos":
                items.insert(0, ("All demos", demos_index(current.repo.key), "", []))
            groups.append((label, items))
    count = sum(len(items) for _, items in groups)
    label = current.repo.label
    # named apart from the top bar's list of the same server, so the two landmarks differ
    return side(label, "", f"{label}: {count} pages", groups, "docs", current.out,
                named=f"{label} pages")


def tool_side(f: Family, fams: list[Family], ts: list[reference.Tool], current: str, out: str,
              subs: list[tuple[str, str]]) -> str:
    """The side list of a family: the way up to its server's reference, its sentence, its tools
    (the open one with its sections), then every family of the server."""
    server = f.page.repo
    head = (f'<a class="up" href="{rel(f"{server.key}/reference/index.html", out)}">'
            f'<span aria-hidden="true">&#9664;</span> {html.escape(server.label)} reference</a>')
    items: list[Item] = [(t.name, t.out, "page" if t.name == current else "",
                          subs if t.name == current else []) for t in ts]
    top: list[Item] = [(f"About {f.page.label}", f.page.out, "" if current else "page",
                        [] if current else subs)]
    others: list[Item] = [(g.page.label, g.page.out, "true" if g is f else "", []) for g in fams]
    return side(f.page.label, inline(f.about), f"{f.page.label}: {len(ts)} tools",
                [("", top), ("Tools", items), ("Families", others)], "tools", out, head)


def _keybar(items: list[tuple[str, str]]) -> str:
    return ('<ul class="keybar">' + "".join(
        f'<li><a href="{html.escape(href)}"><b>F{i}</b><span>{html.escape(text)}</span></a></li>'
        for i, (href, text) in enumerate(items, start=1)) + "</ul>")


def chrome(out: str, current: str) -> tuple[str, str, str]:
    """The bar, the key bar and the identity of the place `out` belongs to: the gateway (the
    home, the legal pages and the 404), a chooser of the gateway, a server's site or scry-core's
    own documents. A server's bar keeps every href inside its root; the logo is its way back."""
    site = "" if out == NOT_FOUND else rel(".", out) if posixpath.dirname(out) else "."
    key = out.split("/", 1)[0] if "/" in out else ""
    servers = [(k, n, label) for k, n, label in sources.SERVERS]
    keys = {k for k, _, _ in servers}
    brand = (f'<a class="brand" href="{site}/index.html"><img src="{site}/scry-logo.png" '
             'alt="SCRY, home" width="76" height="28"></a>')
    core_line = '<a href="https://github.com/scry-mcp/scry-core">scry-core</a>'
    if key in keys:
        name, label = next((n, text) for k, n, text in servers if k == key)
        tag = "mame" if key == "mame" else "dos"
        home = rel(key, out)
        links = [(f"{home}/index.html#install", "Install", ""),
                 (f"{home}/demos/index.html", "Demos", "demos"),
                 (f"{home}/reference/index.html", "Reference", "reference"),
                 (f"https://github.com/scry-mcp/{name}", "GitHub", "")]
        bar = (f'<header class="menubar"><div class="wrap">{brand}'
               f'<span class="srv-tag"><span class="tag {tag}">{html.escape(label)}</span></span>'
               f'<nav aria-label="{html.escape(label)}">' + "".join(
                   f'<a href="{href}"{mark_here(mark, current)}>'
                   f"{html.escape(text)}</a>" for href, text, mark in links)
               + "</nav></div></header>")
        identity = (f'MCP server for {html.escape(label)}: '
                    f'<a href="https://github.com/scry-mcp/{name}">{name}</a>, and the package '
                    f"it uses, {core_line}.")
        return bar, _keybar([(href, text) for href, text, _ in links]), identity
    here = "" if out == "index.html" else f"{site}/index.html"
    links = [(f"{here}#demos", "Demos", "demos"),
             (f"{site}/reference/index.html", "Reference", "reference"),
             (f"{site}/knowledge/index.html", "Knowledge base", ""),
             (f"{here}#install", "Install", ""),
             ("https://github.com/scry-mcp", "GitHub", "")]
    doors = "".join(f'<a href="{site}/{k}/index.html">{html.escape(label)}</a>'
                    for k, _, label in servers)
    menu = "".join(f'<a href="{href}"{mark_here(mark, current)}>'
                   f"{html.escape(text)}</a>" for href, text, mark in links)
    if key == "core":
        bar = (f'<header class="menubar"><div class="wrap">{brand}'
               f'<nav aria-label="Site">{menu}</nav></div></header>')
    else:
        bar = (f'<header class="menubar gateway"><div class="wrap">{brand}'
               '<div class="bar-doors" role="group" aria-label="Open a server&#x27;s site">'
               f'{doors}</div>'
               f'<nav aria-label="Site">{menu}</nav></div></header>')
    labels = " and ".join(label for _, _, label in servers)
    items = "".join(
        f'<a href="https://github.com/scry-mcp/{n}">{n}</a>'
        + (", " if i < len(servers) - 1 else ", and the package they share, ")
        for i, (_, n, _) in enumerate(servers)) + core_line
    identity = f"MCP servers for {labels}: {items}."
    return bar, _keybar([(f"{here}#install", "Install"),
                         *[(f"{site}/{k}/index.html", label) for k, _, label in servers],
                         (f"{site}/reference/index.html", "Reference"),
                         ("https://github.com/scry-mcp", "GitHub")]), identity


def shell(*, title: str, description: str, out: str, body: str, credits: str, head: str = "",
          nav: str = "", measurement: str = "") -> str:
    root = "" if out == NOT_FOUND else rel(".", out) if posixpath.dirname(out) else "."
    key = out.split("/", 1)[0] if "/" in out else ""
    bar, keybar, identity = chrome(out, nav)
    # The legal pages stay at the gateway: a server's site does not link out of it, and its
    # logo is the way back.
    legal = ("" if key in {k for k, _, _ in sources.SERVERS} else
             f'<p class="legal"><a href="{root}/privacy.html">Privacy</a> '
             f'<a href="{root}/cookies.html">Cookies</a></p>')
    return template("page.html", title=html.escape(title), description=html.escape(description),
                    root=root, head=f"<style>\n{head}\n</style>" if head else "", body=body,
                    credits=credits, nav=bar, keybar=keybar, foot_id=identity, legal=legal,
                    seo=seo.head(out, title, description, TAGLINE),
                    consent=analytics.banner(root, measurement),
                    tracking=analytics.script(root, measurement))



#: A command page's way back to its side list, for a reader deep in the text on a phone.
BACK = '<a class="tolist" href="#side-list"><span aria-hidden="true">&#9650;</span> Tools</a>'


def framed(side_html: str, main: str) -> str:
    return (f'<div class="wrap docframe">{side_html}<main id="content" class="doc">{main}</main>'
            "</div>")


def solo(main: str) -> str:
    return f'<main id="content" class="wrap doc solo">{main}</main>'


def guard(base: Path, out: Path) -> None:
    """`out` is replaced whole, so it may not hold the sources, nor be anything but an earlier
    build or an empty directory."""
    if out.exists() and not out.is_dir():
        raise Invalid(f"--out {out} is not a directory")
    if out.is_dir() and any(out.iterdir()) and not (out / ".nojekyll").exists():
        raise Invalid(f"--out {out} holds files no build made; replacing it would delete them")
    if out == base or out in base.parents:
        raise Invalid(f"--out {out} is or holds {base}, where the checkouts are; replacing it "
                      "would delete them")
    for r in repos(base):
        if out == r.root or r.root in out.parents:
            raise Invalid(f"--out {out} is inside the {r.name} checkout")


class Site:
    """One build: the sources read, the pages rendered, the files to copy."""

    def __init__(self, rs: list[Repo], demos: dict[str, list[content.Demo]]) -> None:
        self.rs = rs
        self.demos = {(d.server, d.slug): d for found in demos.values() for d in found}
        self.pages, self.families, self.files = collect(rs, demos)
        self.links = render.Links({(p.repo.key, p.src): p.out for p in self.pages}, self.files)
        self.tools: dict[str, list[reference.Tool]] = {}
        self.tool_pages: dict[tuple[str, str], str] = {}
        for f in self.families:
            ts = reference.tools(f)
            self.tools[f.page.out] = ts
            self.links.anchors.update(reference.anchors(f, ts))
            for t in ts:
                key = (f.page.repo.key, t.name)
                if key in self.tool_pages:
                    raise Invalid(f"{f.page.repo.name}: two entries of `{t.name}`")
                self.tool_pages[key] = t.out
        self.credits = credits_line(self.repo("core"))
        self.measurement = analytics.measurement_id(os.environ)
        self.rendered: dict[str, str] = {}
        self.served = [knowledge.read(self.repo("core"), r) for r in rs if r.key != "core"]
        self.clips: dict[str, motion.Clip] = {}

    def repo(self, key: str) -> Repo:
        return next(r for r in self.rs if r.key == key)

    def label(self, key: str) -> str:
        return self.repo(key).label

    def writers(self, page: Page, *, virtual: bool = False) -> tuple[Callable[[str], str],
                                                                      Callable[[str], str]]:
        """Inline and block markdown, rendered for `page` with its links resolved."""
        def one(md: str) -> str:
            return render.rewrite(inline(md), page, self.links, virtual=virtual)

        def many(md: str) -> str:
            return render.rewrite(render.markdown(md), page, self.links, virtual=virtual)
        return one, many

    def linked(self, key: str, name: str) -> str:
        """The page of tool `name` of server `key`, which the knowledge base page links."""
        try:
            return self.tool_pages[(key, name)]
        except KeyError:
            raise Invalid(f"{self.repo(key).name}: no entry of `{name}` in its reference, which "
                          "the knowledge base page links") from None

    def demo_of(self, page: Page) -> content.Demo:
        return self.demos[(page.repo.key, posixpath.basename(posixpath.dirname(page.src)))]

    def clip(self, page: Page) -> motion.Clip:
        d = self.demo_of(page)
        if page.out not in self.clips:
            self.clips[page.out] = motion.clip(
                d.folder / motion.LOOP, f"content/demos/{d.server}/{d.slug}/{motion.LOOP}")
        return self.clips[page.out]

    def put(self, page_out: str, title: str, description: str, body: str, *, head: str = "",
            nav: str = "") -> None:
        self.rendered[page_out] = shell(title=title, description=description, out=page_out,
                                        body=body, credits=self.credits, head=head, nav=nav,
                                        measurement=self.measurement)

    def demo_list(self) -> list[home.Demo]:
        """Every demo once, by name: each server's own order, a demo both servers run once."""
        server_order = {k: i for i, (k, _, _) in enumerate(sources.SERVERS)}

        def folder(p: Page) -> str:
            return posixpath.basename(posixpath.dirname(p.src))
        by_name: dict[str, list[Page]] = {}
        for p in sorted((p for p in self.pages if p.group == "demos"),
                        key=lambda p: (server_order[p.repo.key], p.order)):
            by_name.setdefault(folder(p), []).append(p)
        found = []
        for name, ps in by_name.items():
            first = ps[0]
            text = inline(self.demo_of(first).sentence)
            text = text[:1].upper() + text[1:]
            found.append(home.Demo(name, first.label, text, tuple(ps), self.clip(first)))
        return found

    def demo_mosaic(self, ds: list[home.Demo], slides: list[home.Slide]) -> str:
        """The home's demos below the hero: one card for each of the carousel's demos, under the
        server it is read from, in the carousel's order, each pointing at that server's page."""
        by_name = {d.name: d for d in ds}
        order = [by_name[posixpath.basename(posixpath.dirname(s.page.src))] for s in slides]
        groups = []
        for r in self.rs:
            mine = [d for d in order if d.pages[0].repo is r]
            if r.key != "core" and mine:
                groups.append((r, mine))
        return home.mosaic(groups)

    def slides(self) -> list[home.Slide]:
        """The carousel's demos, in its order: each one's page, its two blocks and the clip
        beside it. A demo the order names and the site does not hold stops the build: the home
        shows every one of them."""
        found = []
        for key, slug in home.CAROUSEL:
            page = next((p for p in self.pages if p.repo.key == key and p.group == "demos"
                         and posixpath.basename(posixpath.dirname(p.src)) == slug), None)
            if page is None:
                raise Invalid(f"content/demos/{key}/{slug}: the carousel shows it, and the site "
                              "holds no such demo")
            d = self.demo_of(page)
            where = f"content/demos/{key}/{slug}/demo.json"
            if not d.scry:
                raise Invalid(f"{where}: the carousel shows it, and it has no 'scry' sentence")
            c = self.clip(page)
            if sum(d.motion.ms) != c.ms:
                raise Invalid(f"{where}: the moments last {sum(d.motion.ms)} ms and its clip "
                              f"{c.ms} ms")
            found.append(home.Slide(
                page, page.label, page.repo.label, "mame" if key == "mame" else "dos", c,
                d.motion.alt, (("You ask", d.ask), ("SCRY", d.scry)),
                motion.VIDEO in d.media))
        return found

    def render_pages(self, ds: list[home.Demo]) -> None:
        for p in self.pages:
            if p.group == "demos":
                self.demo_page(p)
            elif p.out in self.tools:
                self.family_pages(next(f for f in self.families if f.page is p))
            else:
                one, many = self.writers(p)
                body = many(p.markdown)
                self.put(p.out, f"{p.title} · SCRY", describe(p),
                         framed(doc_side(self.pages, p, render.sections(body)), body))

    def family_pages(self, f: Family) -> None:
        p = f.page
        server = self.label(p.repo.key)
        ts = self.tools[p.out]
        fams = [g for g in self.families if g.page.repo is p.repo]
        one, many = self.writers(p, virtual=True)
        own = many(reference.without_entries(p.markdown))
        trail = [(server, f"{p.repo.key}/index.html"),
                 ("Reference", f"{p.repo.key}/reference/index.html")]
        body = reference.family_main(
            f, ts, own, crumbs(p.out, [*trail, (p.label, p.out)]), one)
        self.put(p.out, f"{p.label} · SCRY for {server}", describe(p),
                 framed(tool_side(f, fams, ts, "", p.out, render.sections(body)), body),
                 nav="reference")
        for t in ts:
            tp = t.page
            one, many = self.writers(tp, virtual=True)
            body = reference.main(t, server=server, server_key=p.repo.key,
                                  crumbs=crumbs(t.out, [*trail, (p.label, p.out), (t.name, t.out)]),
                                  inline=one, block=many)
            subs = [(reference.slug(title), title) for title, _ in t.sections]
            self.put(t.out, f"{t.name} · SCRY for {server}", render.plain(t.what),
                     framed(tool_side(f, fams, ts, t.name, t.out, subs), body + BACK),
                     nav="reference")

    def demo_page(self, p: Page) -> None:
        server = self.label(p.repo.key)
        own = self.demo_of(p)
        one, many = self.writers(p)
        here = posixpath.dirname(p.out)
        mine = self.server_demos(p.repo)
        nxt = mine[(mine.index(p) + 1) % len(mine)]
        after = demos.next_link((nxt.label, rel(nxt.out, p.out)))
        trail = [(server, f"{p.repo.key}/index.html"),
                 ("Demos", demos_index(p.repo.key)), (p.label, p.out)]
        video = motion.VIDEO in own.media
        body, keys = demos.main(
            p, own.motion, self.clip(p), own.guide, own.ask,
            script=posixpath.relpath("demo.js", here) if video else "", server=server,
            crumbs=crumbs(p.out, trail), after=after, inline=one, block=many)
        self.put(p.out, f"{p.label} · SCRY for {server}", describe(p), solo(body), head=keys,
                 nav="demos")

    def server_demos(self, r: Repo) -> list[Page]:
        """A server's demo pages, in its own order."""
        return sorted((p for p in self.pages if p.repo is r and p.group == "demos"),
                      key=lambda p: p.order)

    def own_card(self, p: Page) -> home.Demo:
        """A demo as its own server's index shows it: that server's name and sentence for it."""
        text = inline(self.demo_of(p).sentence)
        says = home.card_sentence(text[:1].upper() + text[1:])
        return home.Demo(posixpath.basename(posixpath.dirname(p.src)), p.label, says, (p,),
                         self.clip(p))

    def demos_indexes(self) -> None:
        """Each server's demos index: its own demos only, each card leading to its page there."""
        for r in self.rs:
            mine = self.server_demos(r)
            if not mine:
                continue
            out = demos_index(r.key)
            here = posixpath.dirname(out)
            cards = "".join(home.card(self.own_card(p), here) for p in mine)
            trail = [(r.label, f"{r.key}/index.html"), ("Demos", out)]
            self.put(out, f"{r.label} demos · SCRY", f"Every demo of SCRY for {r.label}.",
                     solo(demos.index(crumbs(out, trail), r.label, cards)), nav="demos")

    def reference_index(self) -> None:
        """One page listing both servers' families: where the bar's Reference leads."""
        out = "reference/index.html"
        cols = []
        for r in self.rs:
            if r.key == "core":
                continue
            fams = [f for f in self.families if f.page.repo is r]
            rows = "".join(f'<li><a href="{rel(f.page.out, out)}">{html.escape(f.page.label)}</a>'
                           f"<span>{inline(f.about)}</span></li>" for f in fams)
            n = sum(len(self.tools[f.page.out]) for f in fams)
            cols.append(f'<section><h2 id="{r.key}">{html.escape(r.label)}</h2>'
                        f'<p class="muted">{n} tools in {len(fams)} families. '
                        f'<a href="{rel(f"{r.key}/reference/index.html", out)}">The rules the '
                        f'{html.escape(r.label)} tools share</a>.</p>'
                        f'<ul class="toollist fams">{rows}</ul></section>')
        body = (crumbs(out, [("SCRY", "index.html"), ("Reference", out)])
                + '<h1>Reference</h1><p class="lead">Every tool of MAME and DOSBox-X has a page, '
                "with an example you can try.</p>" + knowledge.line(rel(knowledge.OUT, out))
                + f'<div class="refcols">{"".join(cols)}</div>')
        self.put(out, "Reference · SCRY", "Every tool of MAME and DOSBox-X, by family.",
                 solo(body), nav="reference")

    def names(self) -> None:
        """The page of what the servers name and what their bases serve, under the reference."""
        out = knowledge.OUT
        cols = []
        for s in self.served:
            key = s.repo.key
            tool = self.linked(key, "knowledge_find")
            links = [("<code>knowledge_find</code>", rel(tool, out)),
                     ("The rules of the knowledge base",
                      rel(f"{key}/reference/index.html", out) + f"#{knowledge.SECTION}"),
                     ("<code>start</code>, its <code>names</code> argument",
                      rel(self.linked(key, "start"), out) + "#arguments"),
                     ("<code>disassemble</code>, a note per line",
                      rel(self.linked(key, "disassemble"), out))]
            others = [o for o in self.served if o is not s]
            cols.append(knowledge.column(s, others, links))
        body = knowledge.page(crumbs(out, [("SCRY", "index.html"),
                                           ("Reference", "reference/index.html"),
                                           (knowledge.TITLE, out)]), cols)
        self.put(out, f"{knowledge.TITLE} · SCRY",
                 knowledge.DESCRIPTION, solo(body), nav="reference")

    def legal(self) -> None:
        """The privacy and cookies pages the foot links to."""
        self.put("privacy.html", "Privacy · SCRY", "Who runs the SCRY site and what it collects.",
                 solo(analytics.PRIVACY))
        self.put("cookies.html", "Cookies · SCRY", "The cookies the SCRY site sets, and how to "
                 "change your choice.", solo(analytics.COOKIES))

    def not_found(self) -> None:
        body = ('<h1>Page not found</h1><p class="lead">There is no page at this address. Start '
                'from the <a href="/index.html">home</a>, the '
                '<a href="/index.html#demos">demos</a> or the '
                '<a href="/reference/index.html">reference</a>.</p>')
        self.put(NOT_FOUND, "Page not found · SCRY", "There is no page at this address.",
                 solo(body))

    def home(self, slides: list[home.Slide], ds: list[home.Demo]) -> None:
        servers = []
        for r in self.rs:
            if r.key == "core":
                continue
            readme_page = next(p for p in self.pages if p.repo is r and p.src == "README.md")
            md = readme_page.markdown
            where = f"{r.name}/README.md"
            at_home = Page(r, "README.md", "index.html", "overview", md)
            one, many = self.writers(at_home)
            needs, clone = sources.get_server(md, where)
            q = sources.first_question(md, where)
            demo_pages = [p for p in self.pages if p.repo is r and p.group == "demos"]
            if not demo_pages:
                raise Invalid(f"{r.name}: no demo, and the home leads to each server's demos")
            servers.append(home.Server(
                r, sources.lede(md, where), one(needs), example.pane("sh", clone.code),
                tuple((c.name, one(c.says), c.fence.language, c.fence.code)
                      for c in sources.clients(md, where)),
                (many(q.before), one(q.ask), many(q.after)),
                f"{r.key}/reference/index.html", demo_pages[0].out))
        for _head, _says, tools in home.CAPABILITIES:
            for key in ("mame", "dosbox-x"):
                for tool in tools:
                    if (key, tool) not in self.tool_pages:
                        raise Invalid(f"{self.repo(key).name}: no entry of `{tool}` in its "
                                      "reference, which the home names")
        counts = knowledge.totals(knowledge.database(self.repo("core").root.parent))
        fill, css = home.slots(servers, slides, demos=self.demo_mosaic(ds, slides),
                               knowledge_html=knowledge.home(self.served, counts))
        body = template("landing.html", **fill)
        self.put("index.html", "SCRY: see inside the machine", TAGLINE, body, head=css)


def render_site(rs: list[Repo], into: Path) -> dict[str, int]:
    site = Site(rs, content.load([r.key for r in rs if r.key != "core"]))
    ds = site.demo_list()
    slides = site.slides()
    site.render_pages(ds)
    site.demos_indexes()
    site.reference_index()
    site.names()
    site.home(slides, ds)
    site.legal()
    site.not_found()
    twins = {twin_path(p): render.twin(p, site.links) for p in site.pages}
    if site.links.broken:
        raise Invalid("links in the sources to paths no repository tracks:\n  "
                      + "\n  ".join(sorted(site.links.broken)))
    extras = {"llms.txt": llms_txt(rs, site.pages), "robots.txt": seo.robots(),
              "sitemap.xml": seo.sitemap(site.rendered),
              f"{seo.INDEXNOW_KEY}.txt": seo.INDEXNOW_KEY}
    for path, text in {**site.rendered, **twins, **extras}.items():
        if "linkedin" in text.lower():
            raise Invalid(f"{path}: a mention of LinkedIn; the site links the author's GitHub "
                          "only, through the credits line")
        dest = into / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
    roots = {r.key: r.root for r in rs}
    for key, src in site.links.copies:
        if src not in site.files[key]:
            raise Invalid(f"{key}: {src} is not tracked, and a page links it")
    copies = [(roots[key] / src, into / dest) for (key, src), dest in site.links.copies.items()]
    for p in site.pages:
        if p.group == "demos":
            d = site.demo_of(p)
            copies += [(d.folder / name, into / posixpath.dirname(p.out) / name)
                       for name in d.media]
    for source, dest in copies:
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copyfile(source, dest)
        except OSError as e:
            raise Invalid(f"cannot copy {source}: {e}") from e
    shutil.copytree(Path(str(resources.files("scry_site").joinpath("static"))), into,
                    dirs_exist_ok=True)
    (into / ".nojekyll").write_text("", encoding="utf-8")
    return {"pages": len(site.rendered), "copied": len(copies), "links": check(into)}


def build(base: Path, out: Path) -> dict[str, int]:
    """Render into a directory beside `out`, and put it in place only once it checks."""
    base, out = base.resolve(), out.resolve()
    rs = repos(base)
    guard(base, out)
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f".{out.name}.", dir=out.parent))
    try:
        report = render_site(rs, work)
        if out.exists():
            shutil.rmtree(out)
        work.rename(out)
    finally:
        if work.exists():
            shutil.rmtree(work)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="scry-site", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("checkouts", type=Path,
                    help="the directory holding the scry-core, scry-mame and scry-dosbox-x "
                         "checkouts")
    ap.add_argument("--out", type=Path, default=Path("_site"),
                    help="where the site goes, replaced whole once it checks; default _site")
    args = ap.parse_args(argv)
    try:
        report = build(args.checkouts.expanduser(), args.out.expanduser())
    except Invalid as e:
        print(f"INVALID: {e}", file=sys.stderr)
        return 3
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
