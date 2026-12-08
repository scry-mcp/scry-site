"""A demo's page: its title, its picture moving, what the reader asks and the moments, what SCRY
did beside how to try it, and the way on to its server's next demo."""

from __future__ import annotations

import html
from collections.abc import Callable

from scry_site import motion
from scry_site.content import Guide, Motion
from scry_site.sources import Page


def main(page: Page, m: Motion, c: motion.Clip, guide: Guide, ask: str, *, script: str,
         server: str, crumbs: str, after: str, inline: Callable[[str], str],
         block: Callable[[str], str]) -> tuple[str, str]:
    """The page, and the keyframes that light its moments. `script` is the address of the sound's
    script, empty for a demo with no video."""
    where = f"content/demos/{page.repo.key}/{page.src.split('/')[1]}/demo.json"
    tag = "mame" if page.repo.key == "mame" else "dos"
    takes = "".join(f"<li><span>{inline(t)}</span></li>" for t in m.moments)
    parts = "".join(
        f'<section><h2 id="{slug}">{title}</h2>{block(md)}</section>'
        for slug, title, md in (("what-scry-did", "What SCRY did", guide.story),
                                ("try-it-yourself", "Try it yourself", guide.try_it))
        if md)
    wide = "" if guide.story and guide.try_it else " one"
    told = f'<div class="two{wide}">{parts}</div>' if parts else ""
    sound = motion.sound_button('hidden aria-pressed="false" aria-label="Turn the sound on" '
                                'title="Turn the sound on"') if script else ""
    body = (
        f'{crumbs}<header class="cmd-head"><p class="tags"><span class="tag {tag}">'
        f"{html.escape(server)}</span></p><h1>{html.escape(page.title)}</h1></header>"
        '<div class="demo-top timed">'
        f'<figure class="shot" style="--cap:{motion.cap(c)}px">'
        f'{sound}{motion.picture("", c, m.alt, tape=True)}</figure>'
        '<div class="intro"><h2 id="your-request">You ask</h2>'
        f'<p class="requested">&ldquo;{inline(ask)}&rdquo;</p></div>'
        f'<div class="watch"><ol class="takes">{takes}</ol></div></div>'
        f"{told}{after}")
    if script:
        body += f'<script defer src="{script}"></script>'
    return body, motion.keyframes(c, m.ms, where)


def next_link(after: tuple[str, str]) -> str:
    """The way on to the server's next demo, `after` being its (name, href); after the last
    comes the first. Every server has several demos: the home's carousel shows more than one of
    each."""
    name, href = after
    return (f'<nav class="next-demo" aria-label="Next demo"><a rel="next" href="{href}">'
            f'<span>Next demo</span><b>{html.escape(name)}<i aria-hidden="true">'
            '&#9654;&#xFE0E;</i></b></a></nav>')


def index(crumbs: str, server: str, cards: str) -> str:
    """A server's demos index: each demo its moving picture, its name and its sentence."""
    return f'{crumbs}<h1>{html.escape(server)} demos</h1><ul class="shots">{cards}</ul>'
