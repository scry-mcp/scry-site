"""The site built from the real checkouts of the three repositories, as they are, held to the
design rules' counts: contrast, the home's words, and widths measured in a headless Chrome."""

from __future__ import annotations

import contextlib
import functools
import http.server
import json
import re
import threading
from collections.abc import Iterator
from importlib import resources
from pathlib import Path

import pytest
from chrome import Chrome, binary
from conftest import checkouts
from look import Unreadable, contrast, home_limits, motion, paragraph_limits, words

from scry_site import build

CSS = resources.files("scry_site").joinpath("static", "site.css").read_text(encoding="utf-8")
#: What a page measures at a width, every fold opened: how wide the page scrolls, how many panes
#: hold a line wider than their box, and how many elements show text under 13 px.
MEASURE = """(() => {
  document.querySelectorAll('details').forEach(d => d.open = true);
  const panes = [...document.querySelectorAll('pre')].filter(
    p => p.offsetParent && p.scrollWidth > p.clientWidth + 1).length;
  let small = 0;
  for (const el of document.body.querySelectorAll('*')) {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    if (cs.display === 'none' || cs.visibility === 'hidden' || !r.width || !r.height) continue;
    if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())
        && parseFloat(cs.fontSize) < 13) small++;
  }
  return [document.documentElement.scrollWidth, panes, small];
})()"""
#: One page of each kind the site makes.
KINDS = ("index.html", "reference/index.html", "mame/index.html", "mame/reference/index.html",
         "dosbox-x/reference/run/index.html", "dosbox-x/reference/breakpoints/watch_add.html",
         "mame/reference/scan/scan.html", "dosbox-x/demos/monkey/index.html",
         "mame/demos/gridlee/index.html", "mame/demos/index.html", "mame/contributing.html",
         "core/index.html")


def test_the_real_checkouts_build(real_site: Path) -> None:
    assert (real_site / "index.html").is_file()
    assert len(list(real_site.rglob("*.html"))) > len(KINDS)


def test_every_text_meets_its_contrast_floor_as_the_stylesheet_declares_it() -> None:
    rows = contrast(CSS)
    assert len(rows) == 40
    assert [r for r in rows if r[2] < r[3]] == []


def test_the_contrast_check_fails_a_muted_text_too_dark_and_reads_nothing_as_invalid() -> None:
    dark = CSS.replace("--muted:#a9a59d", "--muted:#555555", 1)
    assert dark != CSS
    assert len([r for r in contrast(dark) if r[2] < r[3]]) == 5
    with pytest.raises(Unreadable, match="no colour token"):
        contrast("")


@pytest.mark.parametrize(("old", "message"), [
    ("--fog:193 18 31", "the fog's colour not found"),
    ("at 22% 12%,rgb(var(--fog) / 26%)", "the fog's alpha not found"),
    ("--mamebox:#12182a", "token onmame or mamebox is not"),
])
def test_a_stylesheet_missing_what_the_table_reads_is_unreadable(old: str, message: str) -> None:
    assert old in CSS
    with pytest.raises(Unreadable, match=re.escape(message)):
        contrast(CSS.replace(old, "", 1))


def test_a_checkout_directory_without_the_three_fails_the_run(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SCRY_SITE_CHECKOUTS", str(tmp_path))
    with pytest.raises(pytest.fail.Exception, match="set SCRY_SITE_CHECKOUTS"):
        checkouts()


def test_the_home_holds_its_countable_limits(real_site: Path) -> None:
    assert home_limits((real_site / "index.html").read_text()) == []


def test_a_section_lead_over_its_words_is_counted(real_site: Path) -> None:
    home = (real_site / "index.html").read_text()
    more = re.sub(r'(<p class="lead">)(.*?)(</p>)',
                  lambda m: m[1] + m[2] + " word" * 25 + m[3], home, count=1)
    assert more != home
    found = home_limits(more)
    assert len(found) == 1 and found[0].startswith("a section's lead has")
    assert "words, over 25:" in found[0]


def test_the_home_names_one_clip_a_slide(real_site: Path) -> None:
    home = (real_site / "index.html").read_text()
    start = home.index('<section class="hero wrap"')
    hero = home[start:home.index("</section>", start)]
    loaded = motion(hero, real_site)
    assert len(loaded) == 10, (
        "the carousel names one motion file a slide: " + ", ".join(ref for ref, _ in loaded))


def test_the_home_mosaic_is_ten_cards_with_a_short_sentence_each(real_site: Path) -> None:
    home = (real_site / "index.html").read_text()
    below = home[home.index('<section id="demos">'):]
    below = below[:below.index("</section>")]
    assert below.count('<div class="demo-servers">') == 1
    assert below.count('<ul class="shots">') == 2
    assert below.count('<li><a href="') == 10
    # every card carries its picture moving, over the still a reader under reduced motion gets
    assert len(motion(below, real_site)) == 10
    sentences = re.findall(r"<b>[^<]+</b><span>(.*?)</span>", below)
    assert len(sentences) == 10
    assert [s for s in sentences
            if words(" ".join(re.sub(r"<[^>]+>", " ", s).split())) > 20] == []


def test_each_home_limit_is_counted_and_a_part_missing_is_unreadable(real_site: Path) -> None:
    home = (real_site / "index.html").read_text()
    long = re.sub(r"<h1>(.*?)</h1>", r"<h1>\1 and far beyond</h1>", home, count=1)
    assert [f for f in home_limits(long) if f.startswith("the heading")] == [
        "the heading has 7 words, over 5: 'See inside the machine and far beyond'"]
    with pytest.raises(Unreadable, match="no a section's lead"):
        home_limits(home.replace('class="lead"', 'class="other"'))
    with pytest.raises(Unreadable, match="no the heading"):
        home_limits(home.replace("<h1>", "<h2>").replace("</h1>", "</h2>"))


@pytest.fixture(scope="module")
def chrome() -> Iterator[Chrome]:
    path = binary()
    if path is None:
        pytest.fail("no Chrome to measure the pages in: set SCRY_SITE_CHROME to one")
    with Chrome(path) as c:
        yield c


@pytest.mark.parametrize("width", [390, 1440])
def test_no_page_scrolls_sideways_no_pane_overflows_and_no_text_is_under_13_px(
        real_site: Path, chrome: Chrome, width: int) -> None:
    found = {}
    for page in KINDS:
        chrome.load((real_site / page).as_uri(), width, 844)
        found[page] = chrome.answer(MEASURE)
    assert found == {page: [width, 0, 0] for page in KINDS}


#: What breaks a page's one layout, each as a line: text that stops short of the block holding it,
#: a centred piece off the column's axis, a squeezed column beside a list of tools, and a fold
#: with no marker.
LAYOUT = """(() => {
  const out = [], main = document.querySelector('main');
  const held = 'details, table, nav, .pane, .crt, .slide, .carousel, .side, .menubar, .foot,'
    + ' .center, .takes, .read-note, .shots, .toollist, .cards, .asks';
  for (const el of main.querySelectorAll('p, li, dd')) {
    const box = el.parentElement, show = getComputedStyle(box).display;
    if (!el.offsetParent || el.closest(held) || show === 'flex' || show === 'grid') continue;
    const r = el.getBoundingClientRect(), outer = box.getBoundingClientRect();
    if (outer.width > 600 && outer.right - r.right > 0.1 * outer.width) {
      out.push('short text: ' + el.tagName + ' ' + Math.round(r.width) + '/'
               + Math.round(outer.width));
    }
  }
  const column = main.getBoundingClientRect(), axis = column.x + column.width / 2;
  const seen = {centred: 0, tables: 0, folds: 0};
  for (const piece of document.querySelectorAll('main.doc > .center')) {
    seen.centred++;
    if (getComputedStyle(piece).textAlign !== 'center') out.push('not centred: ' + piece.tagName);
    const lines = new Map();
    for (const el of piece.querySelector('img') ? piece.querySelectorAll('img') : [piece]) {
      const r = el.getBoundingClientRect(), key = Math.round(r.top / 40);
      const line = lines.get(key) || [r.x, r.right];
      lines.set(key, [Math.min(line[0], r.x), Math.max(line[1], r.right)]);
    }
    for (const [from, to] of lines.values()) {
      if (Math.abs((from + to) / 2 - axis) > 2) out.push('off axis by ' + ((from + to) / 2 - axis));
    }
  }
  for (const table of main.querySelectorAll('table')) {
    const head = table.querySelector('tr').children;
    if (head.length === 3 && table.querySelector('td:last-child > code:nth-of-type(4)')) {
      seen.tables++;
      const middle = head[1].getBoundingClientRect().width;
      if (middle < 280) out.push('squeezed column: ' + Math.round(middle));
    }
  }
  for (const summary of main.querySelectorAll('details > summary')) {
    seen.folds++;
    if (['none', 'normal'].includes(getComputedStyle(summary, '::before').content)) {
      out.push('fold with no marker: ' + summary.textContent);
    }
  }
  return [out, Object.keys(seen).filter(kind => seen[kind])];
})()"""


#: Each kind of page, and what of the layout it must give the measure something to look at.
LAYOUTS = {"index.html": set(), "mame/index.html": {"centred", "folds"},
           "dosbox-x/index.html": {"centred", "folds"},
           "mame/reference/index.html": {"tables"}, "dosbox-x/reference/index.html": {"tables"},
           "mame/reference/run/index.html": set(), "mame/reference/session/start.html": {"folds"},
           "knowledge/index.html": {"folds"}, "privacy.html": set(), "cookies.html": set(),
           "core/index.html": {"centred"}, "mame/demos/tekken/index.html": set()}


@pytest.mark.parametrize("page", LAYOUTS)
def test_a_page_keeps_one_layout(real_site: Path, chrome: Chrome, page: str) -> None:
    chrome.load((real_site / page).as_uri(), 1440, 900)
    settle(chrome, 300)
    broken, examined = chrome.answer(LAYOUT)
    assert broken == []
    assert LAYOUTS[page] <= set(examined), f"nothing to examine for {LAYOUTS[page] - set(examined)}"


def test_a_table_whose_text_is_long_keeps_the_width_it_needs(real_site: Path,
                                                             chrome: Chrome) -> None:
    """The share a middle column keeps beside a list of tools is for those tables alone."""
    chrome.load((real_site / "mame/reference/breakpoints/watch_add.html").as_uri(), 1440, 900)
    settle(chrome, 200)
    middle = chrome.answer("Math.round(document.querySelector('main table tr')"
                           ".children[1].getBoundingClientRect().width)")
    assert middle >= 500, middle


#: Where a reader at the end of a command page stands. On a wide screen: the side list starts
#: under the top bar, and the open command, the section being read (the last one) and the next
#: command, where there is one, show inside the list's box and the window. On a phone: the way
#: back shows, 44 px high, above the foot's last link, and lands on the folded list, opened.
REACH = """(async () => {
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  scrollTo(0, document.documentElement.scrollHeight); await frame();
  const bar = document.querySelector('.menubar').getBoundingClientRect().bottom;
  const box = e => e.getBoundingClientRect();
  const inside = (e, top = bar, bottom = innerHeight) => box(e).height > 0
    && box(e).top >= top && box(e).bottom <= bottom;
  // a list's scrollTop is a whole pixel, so its edge may cut a row by less than one
  const shows = (e, frame) => inside(e, Math.max(bar, box(frame).top) - 1,
                                     Math.min(innerHeight, box(frame).bottom) + 1);
  if (innerWidth >= 960) {
    const side = document.querySelector('.side-d'), open = side.querySelector('a[aria-current]');
    const read = side.querySelector('.sub a[aria-current]');
    const next = open.parentElement.nextElementSibling;
    const last = side.querySelector('.sub li:last-child a');
    return [box(side).top >= bar, shows(open, side), read === last && shows(read, side),
            !next || shows(next.firstElementChild, side)];
  }
  const back = document.querySelector('.tolist');
  const credits = [...document.querySelectorAll('.foot p')].at(-1);
  const shown = inside(back) && box(back).height >= 44 && box(credits).bottom <= box(back).top;
  back.click(); await frame();
  const fold = document.querySelector('.side-m');
  return [shown, inside(fold.querySelector('summary')), fold.open,
          inside(fold.querySelector('ul a'))];
})()"""
COMMANDS = [p for p in KINDS if "/reference/" in p and not p.endswith("index.html")]


@pytest.mark.parametrize(("width", "height"), [(390, 844), (1440, 900), (1440, 700)])
def test_the_end_of_a_command_page_reaches_its_side_list(
        real_site: Path, chrome: Chrome, width: int, height: int) -> None:
    found = {}
    for page in [*COMMANDS, "dosbox-x/reference/session/start.html"]:
        chrome.load((real_site / page).as_uri(), width, height)
        found[page] = chrome.answer(REACH)
    assert found == {page: [True] * 4 for page in found}


#: From the end of a tool's or a family's page, without scrolling the page back: the way up to
#: the server's reference shows, a finger's height (36 px on a desktop), and the list's last group
#: holds every family of the server, the one open marked, its last link brought into view by the
#: list's own scroll. On a phone the list is reached by its corner link (a command page) or its
#: summary (a family page).
UP = """(async () => {
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  scrollTo(0, document.documentElement.scrollHeight); await frame();
  const wide = innerWidth >= 960, tall = wide ? 36 : 44;
  if (!wide) {
    const back = document.querySelector('.tolist');
    if (back) back.click();
    else { document.querySelector('.side-m > summary').click(); await frame();
           document.querySelector('#side-list').scrollIntoView(); }
    await frame();
  }
  const bar = document.querySelector('.menubar').getBoundingClientRect().bottom;
  const shows = e => { const b = e.getBoundingClientRect();
    return b.height >= tall && b.top >= bar - 1 && b.bottom <= innerHeight + 1; };
  const up = document.querySelector(wide ? '.side-top a.up' : '.side-m a.up');
  const said = [shows(up), /reference\\/index\\.html$/.test(up.href)];
  const list = document.querySelector(wide ? '.side-d' : '.side-m');
  const grp = [...list.querySelectorAll('.grp')].at(-1);
  const fams = [...grp.nextElementSibling.querySelectorAll('a')];
  fams.at(-1).scrollIntoView({block: 'nearest'}); await frame();
  return [...said, grp.textContent, fams.length,
          fams.filter(a => a.getAttribute('aria-current')).length, shows(fams.at(-1)),
          !wide || scrollY + innerHeight >= document.documentElement.scrollHeight - 2];
})()"""


@pytest.mark.parametrize(("width", "height"), [(390, 844), (1440, 900), (1440, 700)])
def test_the_end_of_a_tool_or_family_page_reaches_the_reference_and_every_family(
        real_site: Path, chrome: Chrome, width: int, height: int) -> None:
    found = {}
    for page in [*COMMANDS, "dosbox-x/reference/session/start.html",
                 "mame/reference/breakpoints/index.html"]:
        fams = len(list((real_site / page).parent.parent.glob("*/index.html")))
        chrome.load((real_site / page).as_uri(), width, height)
        found[page] = chrome.answer(UP)
        assert fams > 10
        assert found[page][3] == fams, page
    assert found == {page: [True, True, "Families", found[page][3], 1, True, True]
                     for page in found}


#: At the end of a page, in a short window: the wide side list starts under the bar and ends at
#: least 24 px above the foot.
FITS = """(async () => {
  scrollTo(0, document.documentElement.scrollHeight);
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const side = document.querySelector('.side').getBoundingClientRect();
  return [side.top >= document.querySelector('.menubar').getBoundingClientRect().bottom - 1,
          side.bottom <= document.querySelector('.foot').getBoundingClientRect().top - 23];
})()"""


def test_the_end_of_a_family_or_document_page_fits_its_side_list_under_the_bar(
        real_site: Path, chrome: Chrome) -> None:
    found = {}
    for page in ("dosbox-x/reference/breakpoints/index.html", "core/docs/katas.html",
                 "mame/contributing.html", "dosbox-x/reference/session/start.html"):
        chrome.load((real_site / page).as_uri(), 1440, 700)
        found[page] = chrome.answer(FITS)
    assert found == {page: [True, True] for page in found}


def test_a_command_page_seen_whole_from_its_top_marks_no_section_as_read(
        real_site: Path, chrome: Chrome) -> None:
    chrome.load((real_site / "mame/reference/session/close.html").as_uri(), 1440, 4000)
    assert chrome.answer("[scrollY, document.documentElement.scrollHeight <= innerHeight, "
                         "document.querySelectorAll('.side-d .sub a[aria-current]').length]") \
        == [0, True, 0]


#: How many of a command page's controls, brought into the window at its bottom edge and focused,
#: lie under the corner link back to the side list.
UNDER = """(() => {
  const back = document.querySelector('.tolist'), k = back.getBoundingClientRect();
  const all = [...document.querySelectorAll('main a, main button, main summary')]
    .filter(e => e !== back && e.offsetParent);
  let under = 0;
  for (const e of all) {
    scrollTo(0, scrollY + e.getBoundingClientRect().bottom - innerHeight + 4);
    e.focus();
    const f = e.getBoundingClientRect();
    if (f.right > k.left && f.left < k.right && f.bottom > k.top && f.top < k.bottom) under++;
  }
  return [all.length > 0, under];
})()"""


def test_no_focused_control_hides_under_the_way_back(real_site: Path, chrome: Chrome) -> None:
    found = {}
    for page in COMMANDS:
        chrome.load((real_site / page).as_uri(), 390, 844)
        found[page] = chrome.answer(UNDER)
    assert found == {page: [True, 0] for page in COMMANDS}


#: Whether the focused link's ring (its box grown by the outline's width and offset) lies inside
#: the box of the wide side list's half that holds it, the way up or the list, which clips what
#: overflows it.
RING = """(() => {
  const a = document.activeElement, side = a.closest('.side-top, .side-d') || document.body;
  const cs = getComputedStyle(a), grow = parseFloat(cs.outlineWidth) + parseFloat(cs.outlineOffset);
  const r = a.getBoundingClientRect(), box = side.getBoundingClientRect();
  return [side.contains(a), cs.outlineStyle, r.left - grow >= box.left + side.clientLeft,
          r.right + grow <= box.left + side.clientLeft + side.clientWidth];
})()"""


def test_a_focused_link_in_the_wide_side_list_shows_its_whole_ring(
        real_site: Path, chrome: Chrome) -> None:
    chrome.load((real_site / "dosbox-x/reference/session/start.html").as_uri(), 1440, 900)
    chrome.answer("document.querySelector('.menubar nav a:last-child').focus()")
    rings = []
    for _ in range(2):
        chrome.ws.call("Input.dispatchKeyEvent", type="keyDown", key="Tab", code="Tab",
                       windowsVirtualKeyCode=9)
        rings.append([chrome.answer("document.activeElement.closest('.side-top, .side-d')"
                                    "?.className"), *chrome.answer(RING)])
    assert rings == [["side-top", True, "solid", True, True], ["side-d", True, "solid", True, True]]


def test_a_page_the_width_case_measures_exists(real_site: Path) -> None:
    assert [p for p in KINDS if not (real_site / p).is_file()] == []


def test_the_width_count_sees_a_pane_wider_than_its_box(tmp_path: Path, chrome: Chrome) -> None:
    page = tmp_path / "wide.html"
    page.write_text('<!doctype html><meta charset="utf-8"><body style="margin:0">'
                    '<div style="width:200px"><pre style="overflow:auto;font-size:12px">'
                    + "x" * 400 + "</pre></div>")
    chrome.load(page.as_uri(), 390, 844)
    assert chrome.answer(MEASURE) == [390, 1, 1]


#: The crumbs' links at a width: how many there are, and the lowest one's height.
CRUMBS = """(() => { const hs = [...document.querySelectorAll('.crumbs a')]
  .map(a => a.getBoundingClientRect().height);
  return [hs.length > 0, Math.min(...hs) >= 44]; })()"""


#: On a phone, the folded list opened from the end of the page: whether it ends above the text.
OPENED = """(async () => {
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  scrollTo(0, document.documentElement.scrollHeight); await frame();
  const fold = document.querySelector('.side-m'); fold.open = true; await frame();
  dispatchEvent(new Event('scroll')); await frame();
  return fold.getBoundingClientRect().bottom
    <= document.querySelector('main').getBoundingClientRect().top;
})()"""


def test_a_phones_opened_side_list_ends_above_the_text(real_site: Path, chrome: Chrome) -> None:
    found = {}
    for page in ("mame/reference/breakpoints/breakpoint_at.html",
                 "mame/reference/breakpoints/index.html", "mame/contributing.html"):
        chrome.load((real_site / page).as_uri(), 390, 844)
        found[page] = chrome.answer(OPENED)
    assert found == {page: True for page in found}


def test_a_finger_takes_every_crumb_on_a_phone(real_site: Path, chrome: Chrome) -> None:
    found = {}
    for page in ("reference/index.html", "mame/reference/breakpoints/index.html",
                 "mame/reference/breakpoints/breakpoint_at.html",
                 "dosbox-x/demos/monkey/index.html"):
        chrome.load((real_site / page).as_uri(), 390, 844)
        found[page] = chrome.answer(CRUMBS)
    assert found == {page: [True, True] for page in found}


# ---- measurement: what a visitor's choice does in a real browser ------------------------------

PROPERTY = "G-TESTTEST12"
STATE = """(() => ({
  banner: (() => { const b = document.getElementById('consent'); return b ? !b.hidden : null; })(),
  tags: [...document.querySelectorAll('script[src*="googletagmanager"]')].map(s => s.src),
  layer: (window.dataLayer || []).map(c => Array.from(c)),
  stored: JSON.parse(localStorage.getItem('scry-consent-v1') || 'null')
}))()"""
BANNER = """(() => {
  const b = document.getElementById('consent');
  return [document.documentElement.scrollWidth,
          [...b.querySelectorAll('button')].map(x => Math.round(x.getBoundingClientRect().height))];
})()"""
GOOGLE = ["*googletagmanager.com*", "*google-analytics.com*", "*analytics.google.com*"]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


@contextlib.contextmanager
def serving(directory: Path) -> Iterator[str]:
    """`directory` served on 127.0.0.1 at a free port, and the address it answers at: a browser
    records what a served page requests, and nothing of a `file://` one."""
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Quiet, directory=str(directory)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="module")
def measured(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """The real site built with a property id and served on 127.0.0.1, which that copy names as
    the one host that measures."""
    out = tmp_path_factory.mktemp("measured") / "site"
    with pytest.MonkeyPatch.context() as env:
        env.setenv("SCRY_GA4_ID", PROPERTY)
        build.build(checkouts(), out)
    for page in ("index.html", "cookies.html"):
        f = out / page
        text = f.read_text()
        assert 'data-host="scryai.net"' in text
        f.write_text(text.replace('data-host="scryai.net"', 'data-host="127.0.0.1"'))
    with serving(out) as host:
        yield host


def fresh(chrome: Chrome, url: str, width: int = 1440) -> None:
    """The page with no stored choice, and no request to Google able to leave the machine."""
    chrome.ws.call("Network.enable")
    chrome.ws.call("Network.setBlockedURLs", urls=GOOGLE)
    chrome.load(url, width, 900)
    chrome.answer("localStorage.clear()")
    chrome.load(url, width, 900)


def click(chrome: Chrome, choice: str) -> None:
    assert chrome.answer(f"(document.querySelector('[data-consent={choice}]').click(), true)")


def test_before_a_choice_the_banner_shows_and_nothing_is_sent_to_google(
        measured: str, chrome: Chrome) -> None:
    fresh(chrome, f"http://{measured}/index.html")
    assert chrome.answer(STATE) == {"banner": True, "tags": [], "layer": [], "stored": None}


def test_the_banner_fits_a_phone_and_both_answers_are_a_finger_high(
        measured: str, chrome: Chrome) -> None:
    fresh(chrome, f"http://{measured}/index.html", width=390)
    width, heights = chrome.answer(BANNER)
    assert width == 390
    assert len(heights) == 2 and min(heights) >= 48


def test_accepting_loads_the_tag_once_with_the_advertising_signals_denied(
        measured: str, chrome: Chrome) -> None:
    fresh(chrome, f"http://{measured}/index.html")
    click(chrome, "granted")
    state = chrome.answer(STATE)
    assert state["banner"] is False
    assert state["tags"] == [f"https://www.googletagmanager.com/gtag/js?id={PROPERTY}"]
    assert state["stored"]["decision"] == "granted"
    commands = state["layer"]
    assert commands[0] == ["consent", "default", {
        "ad_storage": "denied", "ad_user_data": "denied", "ad_personalization": "denied",
        "analytics_storage": "denied"}]
    assert commands[1] == ["consent", "update", {"analytics_storage": "granted"}]
    assert [c[:2] for c in commands[2:]] == [["js", commands[2][1]], ["config", PROPERTY]]


def test_rejecting_loads_nothing_and_is_remembered_on_the_next_visit(
        measured: str, chrome: Chrome) -> None:
    url = f"http://{measured}/index.html"
    fresh(chrome, url)
    click(chrome, "denied")
    assert chrome.answer(STATE)["banner"] is False
    chrome.load(url, 1440, 900)
    state = chrome.answer(STATE)
    assert (state["banner"], state["tags"], state["layer"]) == (False, [], [])
    assert state["stored"]["decision"] == "denied"


def test_a_visitor_who_accepted_before_is_measured_without_being_asked(
        measured: str, chrome: Chrome) -> None:
    url = f"http://{measured}/index.html"
    fresh(chrome, url)
    chrome.answer("localStorage.setItem('scry-consent-v1', JSON.stringify("
                  "{decision: 'granted', at: Date.now()}))")
    chrome.load(url, 1440, 900)
    state = chrome.answer(STATE)
    assert state["banner"] is False
    assert len(state["tags"]) == 1


@pytest.mark.parametrize("stored", [
    "{decision: 'granted', at: Date.now() - 184 * 24 * 3600 * 1000}",
    "{decision: 'granted', at: Date.now() + 60000}",
    "{decision: 'maybe', at: Date.now()}"])
def test_a_choice_that_expired_or_is_not_one_asks_again_and_loads_nothing(
        measured: str, chrome: Chrome, stored: str) -> None:
    url = f"http://{measured}/index.html"
    fresh(chrome, url)
    chrome.answer(f"localStorage.setItem('scry-consent-v1', JSON.stringify({stored}))")
    chrome.load(url, 1440, 900)
    state = chrome.answer(STATE)
    assert (state["banner"], state["tags"], state["layer"]) == (True, [], [])


def test_another_host_neither_asks_nor_measures(measured: str, chrome: Chrome) -> None:
    other = measured.replace("127.0.0.1", "localhost")
    fresh(chrome, f"http://{other}/index.html")
    assert chrome.answer(STATE) == {"banner": False, "tags": [], "layer": [], "stored": None}


def test_a_browser_that_denies_storage_still_asks_on_every_page_and_never_breaks_one(
        measured: str, chrome: Chrome) -> None:
    url = f"http://{measured}/index.html"
    fresh(chrome, url)
    denied = chrome.ws.call("Page.addScriptToEvaluateOnNewDocument", source=(
        "Object.defineProperty(window, 'localStorage', {configurable: true, get() {"
        " throw new DOMException('denied', 'SecurityError'); }});"))["identifier"]
    try:
        chrome.load(url, 1440, 900)
        assert chrome.answer("document.getElementById('consent').hidden") is False
        click(chrome, "granted")
        assert chrome.answer("document.getElementById('consent').hidden") is True
        tags = "document.querySelectorAll('script[src*=googletagmanager]').length"
        assert chrome.answer(tags) == 1
        chrome.load(url, 1440, 900)
        assert chrome.answer("document.getElementById('consent').hidden") is False
    finally:
        chrome.ws.call("Page.removeScriptToEvaluateOnNewDocument", identifier=denied)


def test_the_cookies_page_withdraws_the_choice_and_asks_again(
        measured: str, chrome: Chrome) -> None:
    url = f"http://{measured}/cookies.html"
    fresh(chrome, url)
    assert chrome.answer("document.querySelector('[data-consent=reset]').hidden") is False
    click(chrome, "granted")
    assert chrome.answer(STATE)["stored"]["decision"] == "granted"
    click(chrome, "reset")
    state = chrome.answer(STATE)
    assert state["banner"] is True and state["stored"] is None


def test_rejecting_after_accepting_in_the_same_visit_withdraws_analytics_storage(
        measured: str, chrome: Chrome) -> None:
    fresh(chrome, f"http://{measured}/cookies.html")
    click(chrome, "granted")
    click(chrome, "reset")
    click(chrome, "denied")
    last = chrome.answer(STATE)["layer"][-1]
    assert last == ["consent", "update", {"analytics_storage": "denied"}]


def test_the_cookies_and_privacy_pages_hold_the_site_s_layout_at_both_widths(
        real_site: Path, chrome: Chrome) -> None:
    for width in (390, 1440):
        for page in ("cookies.html", "privacy.html"):
            chrome.load((real_site / page).as_uri(), width, 844)
            assert chrome.answer(MEASURE) == [width, 0, 0], (page, width)


PLANT = ("document.cookie = '_ga=GA1.1.1.1; path=/'; "
         "document.cookie = '_ga_TESTTEST12=GS2.1.s1; path=/'; "
         "document.cookie = 'keep=1; path=/'; true")
JAR = "document.cookie.split('; ').map(c => c.split('=')[0]).sort()"
OFF = "window['ga-disable-" + PROPERTY + "']"


def test_the_legal_links_of_the_foot_are_a_finger_high_on_a_phone(
        real_site: Path, chrome: Chrome) -> None:
    chrome.load((real_site / "index.html").as_uri(), 390, 844)
    heights = chrome.answer("[...document.querySelectorAll('.legal a')]"
                            ".map(a => a.getBoundingClientRect().height)")
    assert len(heights) == 2 and min(heights) >= 44


@pytest.mark.parametrize(("page", "selector"), [
    ("mame/reference/read/read_memory.html", ".foot-links a"),
    ("knowledge/index.html", ".foot-links a"),
    ("index.html", ".foot .brand"),
    ("index.html", ".foot .club"),
])
def test_the_links_of_a_foot_are_a_finger_high_on_a_phone(
        real_site: Path, chrome: Chrome, page: str, selector: str) -> None:
    chrome.load((real_site / page).as_uri(), 390, 844)
    heights = chrome.answer(f"[...document.querySelectorAll('{selector}')]"
                            ".map(a => a.getBoundingClientRect().height)")
    assert heights and min(heights) >= 44, heights


def test_the_real_site_is_built_with_no_property_whatever_the_machine_exports(
        real_site: Path) -> None:
    assert "data-ga" not in (real_site / "index.html").read_text()


def test_a_hidden_button_stays_hidden_where_the_script_does_not_run(
        real_site: Path, chrome: Chrome) -> None:
    chrome.load((real_site / "cookies.html").as_uri(), 1440, 900)
    reset = "document.querySelector('[data-consent=reset]')"
    assert chrome.answer(f"getComputedStyle({reset}).display") == "none"


def test_rejecting_removes_the_analytics_cookies_an_earlier_visit_left_and_keeps_the_rest(
        measured: str, chrome: Chrome) -> None:
    fresh(chrome, f"http://{measured}/index.html")
    assert chrome.answer(PLANT)
    assert chrome.answer(JAR) == ["_ga", "_ga_TESTTEST12", "keep"]
    click(chrome, "denied")
    assert chrome.answer(JAR) == ["keep"]
    assert chrome.answer(OFF) is True


def test_withdrawing_after_accepting_stops_the_tag_and_removes_its_cookies(
        measured: str, chrome: Chrome) -> None:
    fresh(chrome, f"http://{measured}/cookies.html")
    click(chrome, "granted")
    assert chrome.answer(OFF) is False
    assert chrome.answer(PLANT)
    click(chrome, "reset")
    state = chrome.answer(STATE)
    assert state["banner"] is True and state["stored"] is None
    assert state["layer"][-1] == ["consent", "update", {"analytics_storage": "denied"}]
    assert chrome.answer(OFF) is True
    assert chrome.answer(JAR) == ["keep"]
    click(chrome, "granted")
    assert chrome.answer(OFF) is False


def test_a_choice_changed_in_another_tab_reaches_a_tab_already_measuring(
        measured: str, chrome: Chrome) -> None:
    fresh(chrome, f"http://{measured}/index.html")
    click(chrome, "granted")
    assert chrome.answer(PLANT)
    assert chrome.answer(
        "(localStorage.setItem('scry-consent-v1', JSON.stringify({decision: 'denied', "
        "at: Date.now()})), dispatchEvent(new StorageEvent('storage', "
        "{key: 'scry-consent-v1'})), true)")
    assert chrome.answer(OFF) is True
    assert chrome.answer(JAR) == ["keep"]
    assert chrome.answer("document.getElementById('consent').hidden") is True


# ---- the gateway's carousel and the knowledge switch, in a real browser ----------------------

def settle(chrome: Chrome, ms: int = 600) -> None:
    """The page's scripts, a frame and the crossfade's duration, done."""
    chrome.answer(f"new Promise(r => setTimeout(() => requestAnimationFrame("
                  f"() => requestAnimationFrame(() => r(true))), {ms}))")


def click_at(chrome: Chrome, selector: str) -> None:
    """A real pointer click, so the browser grants the user activation a sound control needs."""
    chrome.answer(f"document.querySelector({json.dumps(selector)}).scrollIntoView("
                  "{block: 'center'})")
    settle(chrome, 50)
    x, y = chrome.answer(
        "(sel => { const r = document.querySelector(sel).getBoundingClientRect();"
        " return [r.x + r.width / 2, r.y + r.height / 2]; })"
        f"({json.dumps(selector)})")
    for kind in ("mousePressed", "mouseReleased"):
        chrome.ws.call("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left",
                       clickCount=1)


SONG = """(() => {
  const b = document.querySelector("[data-carousel-sound]");
  const s = document.querySelector(".slide.is-active");
  const v = s.querySelector(".crt video");
  return [s.getAttribute("aria-label"), b.getAttribute("aria-pressed"),
          b.getAttribute("aria-label"), b.disabled, v ? v.muted : null,
          v ? !v.paused : null, Math.round(b.getBoundingClientRect().width)];
})()"""


def test_the_carousels_sound_icon_opens_the_active_clip_and_keeps_the_choice(
        real_site: Path, chrome: Chrome) -> None:
    chrome.load((real_site / "index.html").as_uri(), 1440, 900)
    settle(chrome)
    assert chrome.answer(SONG) == ["1 of 10: Minesweeper, DOSBox-X", "false",
                                   "Turn the sound on", False, True, True, 44]
    click_at(chrome, "[data-carousel-sound]")
    settle(chrome, 100)
    assert chrome.answer(SONG) == ["1 of 10: Minesweeper, DOSBox-X", "true",
                                   "Turn the sound off", False, False, True, 44]
    # the reader's choice follows to the next clip, which starts unmuted while it is on
    click_at(chrome, "[data-carousel-next]")
    settle(chrome, 900)
    assert chrome.answer(SONG) == ["2 of 10: LineUp, MAME", "true", "Turn the sound off", False,
                                   False, True, 44]
    assert chrome.answer("(() => { const v = [...document.querySelectorAll('[data-slide]')][0]"
                         ".querySelector('video'); return [v.muted, v.hasAttribute('src')]; })()"
                         ) == [True, False]
    # the control is one switch for every demo: a slide with no clip keeps it enabled and showing
    # the reader's choice, and turning it off there is heard on the next clip with sound
    click_at(chrome, '[data-pick="4"]')
    settle(chrome, 900)
    assert chrome.answer(SONG) == ["5 of 10: Deluxe Paint, DOSBox-X", "true",
                                   "Turn the sound off", False, None, None, 44]
    click_at(chrome, "[data-carousel-sound]")
    settle(chrome, 100)
    assert chrome.answer(SONG) == ["5 of 10: Deluxe Paint, DOSBox-X", "false",
                                   "Turn the sound on", False, None, None, 44]
    click_at(chrome, '[data-pick="0"]')
    settle(chrome, 900)
    assert chrome.answer(SONG) == ["1 of 10: Minesweeper, DOSBox-X", "false",
                                   "Turn the sound on", False, True, True, 44]


def away(chrome: Chrome) -> None:
    """The pointer off the carousel, where a hover would hold its clock."""
    chrome.ws.call("Input.dispatchMouseEvent", type="mouseMoved", x=1, y=1)


#: How long until the active slide is the one named: `[elapsed ms, its aria-label]`, and a
#: negative elapsed when the limit passes first.
UNTIL = """(name => limit => new Promise(resolve => {
  const start = performance.now();
  const label = () => document.querySelector('.slide.is-active').getAttribute('aria-label');
  const step = () => {
    if (label().startsWith(name)) resolve([performance.now() - start, label()]);
    else if (performance.now() - start > limit) resolve([-1, label()]);
    else requestAnimationFrame(step);
  };
  step();
}))"""


def within(chrome: Chrome, name: str, limit: int) -> tuple[float, str]:
    """The milliseconds the page took to reach slide `name`, read from the page's own clock."""
    got = chrome.answer(f"{UNTIL}({json.dumps(name)})({limit})")
    return float(got[0]), str(got[1])


#: The page's clock run this many times faster, so a whole turn of the carousel fits a test.
FAST = 8
FASTER = f"""(() => {{
  const now = performance.now.bind(performance), frame = requestAnimationFrame.bind(window);
  performance.now = () => now() * {FAST};
  window.requestAnimationFrame = f => frame(t => f(t * {FAST}));
}})();"""
#: Every slide change until the first slide is back: `[page ms, slide number, its clip's ms]`.
TURN = """new Promise(resolve => {
  const slides = [...document.querySelectorAll('[data-slide]')], seen = [];
  const limit = performance.now() + 400000;
  let at = -1;
  const step = () => {
    const k = slides.findIndex(s => s.classList.contains('is-active'));
    if (k !== at) { at = k; seen.push([performance.now(), k, Number(slides[k].dataset.clipms)]); }
    if ((k === 0 && seen.length > 1) || performance.now() > limit) resolve(seen);
    else requestAnimationFrame(step);
  };
  step();
})"""
ACTIVE = "document.querySelector('.slide.is-active').getAttribute('aria-label')"


def test_a_slide_stays_its_clips_own_length_and_the_last_returns_to_the_first(
        real_site: Path, chrome: Chrome) -> None:
    ident = chrome.ws.call("Page.addScriptToEvaluateOnNewDocument", source=FASTER)["identifier"]
    try:
        chrome.load((real_site / "index.html").as_uri(), 1200, 900)
        away(chrome)
        seen = chrome.answer(TURN)
    finally:
        chrome.ws.call("Page.removeScriptToEvaluateOnNewDocument", identifier=ident)
    assert [k for _, k, _ in seen] == [*range(10), 0], seen
    # the first slide was already running when the watch began
    for (start, k, clip), (end, _, _) in zip(seen[1:], seen[2:], strict=False):
        assert abs(end - start - clip) <= 1500, f"slide {k + 1}: {end - start:.0f} ms of {clip}"


@pytest.mark.parametrize("hold", ["hover", "focus", "choice"])
def test_a_reader_holds_the_carousel(real_site: Path, chrome: Chrome, hold: str) -> None:
    """A pointer on it, the keyboard's focus in it or a demo chosen: the slide stays past its
    clip's end, and the chosen one stays after the pointer has left."""
    ident = chrome.ws.call("Page.addScriptToEvaluateOnNewDocument", source=FASTER)["identifier"]
    try:
        chrome.load((real_site / "index.html").as_uri(), 1200, 900)
        away(chrome)
        # a reload keeps the last page's scroll, which would leave the pointer off the slide
        chrome.answer("scrollTo({top: 0, behavior: 'instant'})")
        settle(chrome, 50)
        if hold == "hover":
            x, y = chrome.answer("(() => { const r = document.querySelector('.slide.is-active')"
                                 ".getBoundingClientRect(); return [r.x + 60, r.y + 60]; })()")
            chrome.ws.call("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
        elif hold == "focus":
            chrome.answer("document.querySelector('[data-pick=\"0\"]')"
                          ".focus({focusVisible: true})")
        else:
            click_at(chrome, '[data-pick="4"]')
            away(chrome)
            chrome.answer("document.activeElement.blur()")
        before = chrome.answer(ACTIVE)
        clip = chrome.answer("Number(document.querySelector('.slide.is-active').dataset.clipms)")
        settle(chrome, (clip + 3000) // FAST)
        assert chrome.answer(ACTIVE) == before
    finally:
        chrome.ws.call("Page.removeScriptToEvaluateOnNewDocument", identifier=ident)


ROW_TOP = "document.querySelector('.carousel-row').getBoundingClientRect().top + scrollY"


@pytest.mark.parametrize("width", [390, 1200])
def test_the_controls_stay_put_and_the_active_tab_follows_the_slide(
        real_site: Path, chrome: Chrome, width: int) -> None:
    chrome.load((real_site / "index.html").as_uri(), width, 900)
    settle(chrome)
    tops = set()
    for k in range(10):
        chrome.answer(f"document.querySelector('[data-pick=\"{k}\"]').click()")
        settle(chrome, 700)
        tops.add(chrome.answer(ROW_TOP))
        assert chrome.answer(
            "(() => { const s = document.querySelector('.carousel-picker');"
            " const on = [...s.querySelectorAll('[aria-pressed=true][aria-current=true]')];"
            " const a = on[0].getBoundingClientRect(), b = s.getBoundingClientRect();"
            " return [on.length, on[0].dataset.pick,"
            " a.left >= b.left - 1 && a.right <= b.right + 1]; })()") == [1, str(k), True]
    assert len(tops) == 1, f"the row moved: {tops}"
    assert chrome.answer("document.querySelector('.carousel-row').offsetHeight") <= 46


SHELVES = """[...document.querySelectorAll('.demo-servers > div')].map(c => {
  const list = c.querySelector('.shots'), nav = c.querySelector('.shelf-nav');
  return [new Set([...list.children].map(li => li.offsetTop)).size,
          !!nav && nav.getClientRects().length > 0, Math.round(list.scrollLeft)];
})"""


def test_each_servers_demos_are_one_shelf_on_a_wide_screen_and_a_list_on_a_phone(
        real_site: Path, chrome: Chrome) -> None:
    chrome.load((real_site / "index.html").as_uri(), 1200, 900)
    settle(chrome)
    assert chrome.answer(SHELVES) == [[1, True, 0], [1, True, 0]]
    click_at(chrome, ".shelf-nav button:last-child")
    settle(chrome, 900)
    first, second = chrome.answer(SHELVES)
    assert first[2] > 0 and second[2] == 0
    chrome.load((real_site / "index.html").as_uri(), 390, 900)
    settle(chrome)
    assert chrome.answer(SHELVES) == [[5, False, 0], [5, False, 0]]


def test_the_smallest_clips_page_shows_it_across_its_column(real_site: Path,
                                                           chrome: Chrome) -> None:
    chrome.load((real_site / "mame/demos/tekken/index.html").as_uri(), 1200, 900)
    settle(chrome)
    assert chrome.answer("document.querySelector('.demo-top figure video')"
                         ".getBoundingClientRect().width") > 500
    assert chrome.answer("document.querySelectorAll('.demo-top video, .demo-top img').length") == 1


def test_reduced_motion_keeps_the_stills(real_site: Path,
                                                             chrome: Chrome) -> None:
    chrome.ws.call("Emulation.setEmulatedMedia",
                   features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
    try:
        chrome.load((real_site / "index.html").as_uri(), 1200, 900)
        settle(chrome)
        assert chrome.answer(
            "(() => { const v = document.querySelector('.slide.is-active video');"
            " return [v.hasAttribute('src'), v.paused,"
            " document.querySelector('[data-carousel-sound]').disabled]; })()") \
            == [False, True, True]
        # and no slide fades in: the one on screen changes at once
        assert chrome.answer(
            "getComputedStyle(document.querySelector('.slide.is-active')).transitionDuration") \
            == "0s"
        assert chrome.answer(BAND) == "none"
    finally:
        chrome.ws.call("Emulation.setEmulatedMedia", features=[])
    chrome.load((real_site / "index.html").as_uri(), 1200, 900)
    assert chrome.answer(BAND) == "block"


#: Whether the active slide draws the tape's band.
BAND = "getComputedStyle(document.querySelector('.slide.is-active .crt'), '::before').display"
#: The files the page fetched, as its own resource timing saw them.
FETCHED = "[...new Set(performance.getEntriesByType('resource')" \
          ".map(e => new URL(e.name).pathname))]"


def test_a_webp_slide_arriving_fetches_its_clip_unless_motion_is_reduced(
        real_site: Path, chrome: Chrome) -> None:
    """A slide change takes the still under reduced motion and nothing else: the animated WebP is
    never fetched, while the same change with motion allowed does fetch it. The page is served,
    because a browser records no resource timing for a `file://` page."""
    with serving(real_site) as host:
        url = f"http://{host}/index.html"
        chrome.load(url, 1200, 900)
        settle(chrome)
        click_at(chrome, '[data-pick="4"]')
        settle(chrome, 900)
        assert "/dosbox-x/demos/dpaint/loop.webp" in [
            f for f in chrome.answer(FETCHED) if f.endswith(".webp")]
        chrome.ws.call("Emulation.setEmulatedMedia",
                       features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
        try:
            # The reload must find the setting already in force, not applied behind its back
            # once the new document has chosen its sources, and the cache empty: a clip served
            # from the first visit's cache is no request, and would read as one here.
            assert chrome.answer("matchMedia('(prefers-reduced-motion: reduce)').matches")
            chrome.ws.call("Network.enable")
            chrome.ws.call("Network.clearBrowserCache")
            chrome.load(url, 1200, 900)
            settle(chrome)
            click_at(chrome, '[data-pick="4"]')
            settle(chrome, 900)
            clips = [f for f in chrome.answer(FETCHED) if f.endswith("/loop.webp")]
            assert clips == [], f"reduced motion fetched a clip: {clips}"
            assert chrome.answer(
                "(() => { const img = document.querySelector('.slide.is-active .crt img');"
                " return [img.getAttribute('src'), new URL(img.currentSrc).pathname]; })()") \
                == ["dosbox-x/demos/dpaint/screen.png", "/dosbox-x/demos/dpaint/screen.png"]
        finally:
            chrome.ws.call("Emulation.setEmulatedMedia", features=[])


def test_save_data_keeps_the_stills_and_fetches_no_clip(real_site: Path,
                                                        chrome: Chrome) -> None:
    ident = chrome.ws.call(
        "Page.addScriptToEvaluateOnNewDocument",
        source="Object.defineProperty(navigator, 'connection', "
               "{value: {saveData: true}, configurable: true});")["identifier"]
    try:
        chrome.load((real_site / "index.html").as_uri(), 1200, 900)
        settle(chrome)
        assert chrome.answer(
            "(() => { const v = document.querySelector('.slide.is-active video');"
            " return [v.hasAttribute('src'), v.paused,"
            " document.querySelector('[data-carousel-sound]').disabled]; })()") \
            == [False, True, True]
    finally:
        chrome.ws.call("Page.removeScriptToEvaluateOnNewDocument", identifier=ident)


def test_the_knowledge_switch_shows_one_servers_entry_at_a_time(real_site: Path,
                                                                chrome: Chrome) -> None:
    chrome.load((real_site / "index.html").as_uri(), 1440, 1200)
    panels = ("[document.querySelector('#kb-panel-mame').hidden,"
              " document.querySelector('#kb-panel-dosbox-x').hidden,"
              " document.querySelector('#kb-tab-mame').getAttribute('aria-selected'),"
              " document.querySelector('#kb-tab-dosbox-x').getAttribute('aria-selected')]")
    assert chrome.answer(panels) == [False, True, "true", "false"]
    click_at(chrome, "#kb-tab-dosbox-x")
    settle(chrome, 100)
    assert chrome.answer(panels) == [True, False, "false", "true"]
    assert chrome.answer("document.querySelector('#kb-panel-dosbox-x').textContent"
                         ".includes('What DOSBox-X does')")


def test_the_knowledge_sections_sell_paragraphs_hold_the_profiles_limits(
        real_site: Path) -> None:
    """Each paragraph the section sells the base with is at most three sentences and 60 words,
    and each of its sentences at most 30, as every page of the site is."""
    home = (real_site / "index.html").read_text()
    section = home[home.index('<section id="knowledge">'):home.index('<section id="install"')]
    sell = re.findall(r'<p class="kb-sell">(.*?)</p>', section, re.S)
    assert sell, "the knowledge section carries no paragraph to measure"
    assert paragraph_limits("".join(f"<p>{text}</p>" for text in sell)) == []


def test_the_paragraph_measure_counts_a_long_paragraph_a_long_sentence_and_nothing_at_all() -> \
        None:
    assert paragraph_limits("<p>" + "word " * 70 + "</p>")[0].startswith(
        "a paragraph has 1 sentences and 70 words")
    assert paragraph_limits("<p>One. " + "word " * 31 + ".</p>")[0].startswith(
        "a sentence has 31 words")
    assert paragraph_limits("<p>Two sentences. Seventy words.</p>") == []
    with pytest.raises(Unreadable, match="no paragraph to measure"):
        paragraph_limits("<pre>no paragraph here</pre>")


def test_the_key_of_the_open_section_is_the_one_framed_in_red(real_site: Path,
                                                            chrome: Chrome) -> None:
    chrome.load((real_site / "mame/demos/gridlee/index.html").as_uri(), 1200, 900)
    assert chrome.answer(
        "[...document.querySelectorAll('.keybar a')].map("
        "a => getComputedStyle(a).borderTopColor === 'rgb(255, 74, 64)')") == [
            False, True, False, False, False]


@pytest.mark.parametrize("width", [390, 760])
def test_the_keys_of_the_foot_are_one_row_of_whole_words_on_a_narrow_screen(
        real_site: Path, chrome: Chrome, width: int) -> None:
    chrome.load((real_site / "mame/demos/gridlee/index.html").as_uri(), width, 844)
    rows, whole, tall = chrome.answer(
        "(() => { const a = [...document.querySelectorAll('.keybar a')];"
        " return [new Set(a.map(e => e.getBoundingClientRect().top)).size,"
        " a.every(e => e.scrollWidth <= e.clientWidth),"
        " Math.min(...a.map(e => e.getBoundingClientRect().height))]; })()")
    assert (rows, whole) == (1, True) and tall >= 44
    assert chrome.answer("document.documentElement.scrollWidth") == width


#: The room between each two neighbouring words of the bar.
TEXT_GAPS = """(() => {
  const r = [...document.querySelectorAll('.menubar nav a')].map(a => {
    const text = document.createRange(); text.selectNodeContents(a);
    return text.getBoundingClientRect(); });
  return r.slice(1).map((x, i) => x.left - r[i].right);
})()"""


def test_the_bar_shows_every_link_at_a_phone_a_tablet_and_a_desktop(real_site: Path,
                                                                   chrome: Chrome) -> None:
    """At 390 and 760 px the bar is two rows, the logo and then the links; at 1200 px it is one,
    the links at its right. The words sit evenly apart, every link is whole and at least 44 px
    high, and no width scrolls sideways."""
    links = ["Install", "Demos", "Reference", "Knowledge", "GitHub"]
    for width in (390, 760, 1200):
        for page in ("index.html", "mame/demos/gridlee/index.html", "core/index.html"):
            chrome.load((real_site / page).as_uri(), width, 844)
            found = chrome.answer(
                "[...document.querySelectorAll('.menubar nav a')].map(a => {"
                " const r = a.getBoundingClientRect(); return [a.textContent.trim(),"
                " Math.round(r.width), Math.round(r.height), Math.round(r.top),"
                " Math.round(r.left), Math.round(r.right), a.scrollWidth <= a.clientWidth]; })")
            assert [f[0] for f in found] == links, (page, width)
            assert all(w > 0 and h >= 44 for _, w, h, *_ in found), (page, width, found)
            assert all(whole for *_, whole in found), ("a label is cut by its cell", page, width)
            assert len({f[3] for f in found}) == 1, ("the links share a row", page, width, found)
            assert all(left >= 0 and right <= width for *_, left, right in found), (page, width)
            assert chrome.answer("document.documentElement.scrollWidth") == width, (page, width)
            gaps = chrome.answer(TEXT_GAPS)
            assert max(gaps) - min(gaps) <= 1, ("uneven words", page, width, gaps)
            assert chrome.answer("document.querySelectorAll('.menubar a').length") == 6, page
            brand = chrome.answer("Math.round(document.querySelector('.menubar .brand')"
                                  ".getBoundingClientRect().bottom)")
            assert brand <= found[0][3] if width < 960 else brand > found[0][3], (
                "the logo and the links share a row from 960 px only", width, brand, found)
            if width >= 960:
                end = chrome.answer("(() => { const w = document.querySelector('.menubar .wrap');"
                                    " return Math.round(w.getBoundingClientRect().right"
                                    " - parseFloat(getComputedStyle(w).paddingRight)); })()")
                assert found[-1][5] == end, ("the links end at the right", page, width, found)
