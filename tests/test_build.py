from __future__ import annotations

import html
import json
import os
import posixpath
import re
import sqlite3
import struct
import subprocess
from contextlib import closing
from pathlib import Path

import pytest
from fixtures import (
    CREDITS,
    base_module,
    drop_demo,
    edit_demo,
    entry,
    family,
    make,
    make_content,
    published_file,
    set_base,
    track,
    webp,
    write_demo,
)
from look import paragraph_limits, words

from scry_site import build, content, example, knowledge, motion, render, seo, sources
from scry_site.check import check
from scry_site.sources import Invalid


@pytest.fixture()
def demos_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The site's own demos, small ones: the build reads these, never the package's."""
    root = make_content(tmp_path / "content")
    monkeypatch.setattr(content, "default_root", lambda: root)
    return root


@pytest.fixture()
def repos(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, demos_root: Path) -> Path:
    """Small checkouts, and the published file beside them: the build opens the fixture's file,
    never the package the suite has installed."""
    base = make(tmp_path / "repos")
    monkeypatch.setattr(knowledge, "database", lambda _base: published_file(base))
    return base


def side_of(page: str) -> str:
    """The desktop half of a page's side list."""
    start = page.index('<div class="side-d">')
    return page[start:page.index("</nav>", start)]


def built(repos: Path, tmp_path: Path, page: str) -> str:
    build.build(repos, tmp_path / "site")
    return (tmp_path / "site" / page).read_text()


def replace(f: Path, old: str, new: str) -> None:
    text = f.read_text()
    assert text.count(old) >= 1, old
    f.write_text(text.replace(old, new, 1))


def test_builds_every_page_and_lands_every_link(repos: Path, tmp_path: Path) -> None:
    report = build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    assert report["pages"] == 62
    assert report["links"] > 0
    for page in ("index.html", "404.html", "reference/index.html", "mame/index.html",
                 "mame/reference/index.html", "mame/reference/breakpoints/index.html",
                 "mame/reference/breakpoints/watch_add.html", "mame/reference/session/start.html",
                 "mame/reference/machine/perform.html",
                 "mame/demos/gridlee/index.html", "dosbox-x/demos/mines/index.html",
                 "mame/contributing.html", "core/index.html", "core/docs/file-names.html"):
        assert (site / page).is_file(), page
    assert (site / "dosbox-x/demos/monkey/loop.webp").read_bytes()[:4] == b"RIFF"
    assert (site / "dosbox-x/demos/mines/loop.webm").read_bytes() == b"webm" * 8
    assert (site / "fonts/fraunces-latin.woff2").is_file()
    assert (site / ".nojekyll").is_file()
    (site / "stale.html").write_text("old")
    assert build.build(repos, site) == report
    assert not (site / "stale.html").exists()


def test_main_reports_and_exits(repos: Path, tmp_path: Path,
                                capsys: pytest.CaptureFixture[str]) -> None:
    assert build.main([str(repos), "--out", str(tmp_path / "site")]) == 0
    assert json.loads(capsys.readouterr().out)["pages"] == 62
    assert build.main([str(tmp_path / "none"), "--out", str(tmp_path / "x")]) == 3
    assert capsys.readouterr().err.startswith("INVALID: no scry-mame checkout")


# ---- the credits line ------------------------------------------------------------------------

REAL_CREDITS = (
    "Developed by Optimiza ([Marcos Hernández](https://www.linkedin.com/in/optimiza/)), in "
    "collaboration with [MS-DOS Club](https://msdos.club) and its "
    "[podcast](https://www.ivoox.com/podcast-ms-dos-club_sq_f11160693_1.html).")


def with_real_credits(repos: Path) -> None:
    for name in ("scry-mame", "scry-dosbox-x", "scry-core"):
        replace(repos / name / "README.md", CREDITS, REAL_CREDITS)


def test_the_site_drops_the_authors_name_and_links_optimiza_to_its_github(
        repos: Path, tmp_path: Path) -> None:
    with_real_credits(repos)
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    line = ('<p>Developed by <a href="https://github.com/Optimiza">Optimiza</a>, in '
            "collaboration with <a href=\"https://msdos.club\">MS-DOS Club</a> and its "
            '<a href="https://www.ivoox.com/podcast-ms-dos-club_sq_f11160693_1.html">podcast</a>.'
            "</p>")
    for built_page in sorted(site.rglob("*")):
        if built_page.suffix not in (".html", ".md", ".txt"):
            continue
        text = built_page.read_text()
        assert "linkedin" not in text.lower(), built_page
        assert "Marcos" not in text, built_page
    for name in ("index.html", "mame/index.html", "dosbox-x/index.html", "core/index.html",
                 "mame/index.md", "core/index.md"):
        assert "https://github.com/Optimiza" in (site / name).read_text(), name
    assert line in (site / "index.html").read_text()
    # the sources keep their own line, with the author and the link the site drops
    assert "https://www.linkedin.com/in/optimiza/" in (repos / "scry-core/README.md").read_text()
    assert "Marcos Hernández" in (repos / "scry-core/README.md").read_text()


@pytest.mark.parametrize("source", [
    "scry-mame/README.md", "scry-mame/CONTRIBUTING.md",
    "scry-mame/docs/reference/session.md", "scry-core/docs/file-names.md"])
@pytest.mark.parametrize("link", [
    "[x](https://www.linkedin.com/in/someone-else/)",
    "[x](https://www.linkedin&#46;com/in/someone-else/)",
    "[me](https://www.linkedin.com/in/optimiza/)"])
def test_a_linkedin_link_outside_the_credits_line_is_invalid(
        repos: Path, tmp_path: Path, source: str, link: str) -> None:
    with_real_credits(repos)
    f = repos / source
    f.write_text(f.read_text() + f"\n{link}\n")
    with pytest.raises(Invalid, match="a mention of LinkedIn"):
        build.build(repos, tmp_path / "site")


def test_a_linkedin_link_in_a_demo_s_story_is_invalid(repos: Path, demos_root: Path,
                                                      tmp_path: Path) -> None:
    with_real_credits(repos)
    edit_demo(demos_root, "mame", "gridlee",
              story="Read at [x](https://www.linkedin.com/in/someone-else/).")
    with pytest.raises(Invalid, match="a mention of LinkedIn"):
        build.build(repos, tmp_path / "site")


# ---- the home ------------------------------------------------------------------------------


def test_the_home_reads_every_word_about_a_server_from_its_readme(repos: Path,
                                                                 tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    assert "You need git, <a href=\"https://docs.astral.sh/uv/\">uv</a> and a MAME with its " \
           "debugger." in home
    assert '<span class="p">$ </span>git clone https://github.com/scry-mcp/scry-dosbox-x' in home
    # the prompt of the first question is the README's, its two lines joined
    assert "<p>Start <code>gridlee</code> and show me the screen.</p>" in home
    # the six capabilities name the tools both references hold, spelled the same
    for tool in ("breakpoint_at", "watch_add", "symbols_find", "read_memory", "scan",
                 "screen_view", "record", "state_write", "state_list", "perform", "promote"):
        assert f"<code>{tool}</code>" in home, tool
    assert '<a href="reference/index.html">the reference</a>' in home


def test_the_install_shows_each_client_block_the_readme_carries(repos: Path,
                                                               tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    assert home.count('name="cli"') == 2
    assert 'id="cli-claude-code" checked>Claude Code' in home and 'id="cli-cursor">Cursor' in home
    assert 'claude mcp add <span class="nb">--scope</span> user mame' in home
    assert '<span class="k">&quot;mcpServers&quot;</span>' in home
    assert '.install:has(#cli-cursor:checked) .panel[data-cli="cursor"]' in home
    assert ".install:has(#srv-mame:checked) .for-dosbox-x" in home


def test_two_readmes_listing_different_clients_are_invalid(repos: Path, tmp_path: Path) -> None:
    replace(repos / "scry-mame/README.md", "<summary>Cursor</summary>", "<summary>Zed</summary>")
    with pytest.raises(Invalid, match="different clients"):
        build.build(repos, tmp_path / "site")


def test_the_home_sections_are_the_validated_order(repos: Path, tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    order = [home.index(f'id="{i}"') for i in
             ("capabilities", "demos", "knowledge", "install")]
    assert order == sorted(order)
    assert 'id="ask"' not in home and 'id="emulators"' not in home
    assert "symbols_load" not in home
    assert "See it in action" in home and "What it can do" in home


def test_the_hero_carries_the_carousel_and_no_section_heading(repos: Path,
                                                              tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    start = home.index('<section class="hero wrap"')
    hero = home[start:home.index("</section>", start)]
    assert 'class="carousel"' in hero
    assert 'class="section-h"' not in hero and "See it in action" not in hero
    assert 'id="demos"' not in hero
    # the demos section is below the hero and opens with its number and title
    below = home[home.index('<section id="demos">'):]
    below = below[:below.index("</section>")]
    assert ('<div class="section-h"><span class="n" aria-hidden="true">02</span>'
            "<h2>See it in action</h2></div>") in below
    assert home.index('class="carousel"') < home.index('id="demos"')


def test_the_demos_section_lists_the_mosaic_of_cards(repos: Path,
                                                     tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    below = home[home.index('<section id="demos">'):]
    below = below[:below.index("</section>")]
    assert below.count('<div class="demo-servers">') == 1
    assert below.count('<ul class="shots">') == 2
    assert below.count('<li><a href="') == 10
    # each server's cards sit under its own tag and link to its own page of the demo
    assert '<h3><span class="tag mame">MAME</span></h3>' in below
    assert '<h3><span class="tag dos">DOSBox-X</span></h3>' in below
    assert '<a href="dosbox-x/demos/mines/index.html"><div class="crt"' in below
    # a card is its picture moving with its still behind reduced motion, its name, its sentence
    assert 'src="dosbox-x/demos/mines/loop.webp"' in below
    assert 'srcset="dosbox-x/demos/mines/screen.png"' in below
    assert "<b>Mines</b><span>The mines demo, run by its own script.</span>" in below
        # every card's sentence fits the card's words
    sentences = re.findall(r"<b>[^<]+</b><span>(.*?)</span>", below)
    assert len(sentences) == 10
    assert [s for s in sentences
            if words(" ".join(re.sub(r"<[^>]+>", " ", s).split())) > 20] == []


def test_the_mosaic_is_the_carousels_ten_and_no_other_demo(repos: Path, demos_root: Path,
                                                             tmp_path: Path) -> None:
    """A demo the carousel does not show is not a card either, however many the site holds."""
    for name in ("extra1", "extra2", "extra3"):
        write_demo(demos_root, "mame", name)
    home = built(repos, tmp_path, "index.html")
    below = home[home.index('<section id="demos">'):]
    below = below[:below.index("</section>")]
    assert below.count('<li><a href="') == 10
    assert "extra1" not in below


def test_no_built_page_carries_the_banned_phrases(repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    for page in sorted(site.rglob("*.html")):
        text = page.read_text()
        for phrase in ('class="twin"', "MAME · DOSBox-X", "both emulators", "both servers",
                       "Two emulators", "Also in "):
            assert phrase not in text, (page, phrase)


def test_the_carousel_shows_each_demo_once_with_its_clip_and_its_two_blocks(
        repos: Path, tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    assert home.count("data-slide ") == 10
    assert home.count('class="sound-btn"') == 1
    assert home.count('data-pick="') == 10
    # the first slide is Minesweeper, from DOSBox-X, with its clip and its own two blocks
    first = home[home.index('<article class="slide is-active"'):]
    first = first[:first.index("</article>")]
    assert 'aria-label="1 of 10: Mines, DOSBox-X"' in first
    assert 'data-src="dosbox-x/demos/mines/loop.webm"' in first
    assert 'role="img" aria-label="' in first, "the video's picture is named for who cannot see it"
    assert 'poster="dosbox-x/demos/mines/screen.png"' in first
    assert '<b>You ask</b><div class="said">What is the mines score?</div>' in first
    assert ('<b>SCRY</b><div class="said">It scans the game\'s score and reads it back.'
            "</div>") in first
    # two blocks only: no numbered moments and no call and reply rows
    assert 'class="takes' not in first
    assert first.count("<li><b>") == 2
    assert "Your client calls" not in first and "SCRY answers" not in first
    # a slide's picture takes the demo's own alt
    speedf = home[home.index("aria-label=\"4 of 10: Speedf, MAME\""):]
    speedf = speedf[:speedf.index("</article>")]
    assert 'alt="speedf in play"' in speedf
    # the next demo is the first slide's next, and its clip is a video too
    lineup = home[home.index("aria-label=\"2 of 10: Lineup, MAME\""):]
    assert 'data-src="mame/demos/lineup/loop.webm"' in lineup


def test_every_slide_of_the_carousel_wears_the_tapes_band(repos: Path, tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    tubes = re.findall(r'data-slide [^>]*>\s*<div class="([^"]+)"', home)
    assert tubes == ["crt tape"] * home.count("data-slide ")
    assert len(tubes) == 10


def test_each_slide_lasts_its_own_clip_with_no_rest_after_it(repos: Path,
                                                            tmp_path: Path) -> None:
    """A slide's time is its clip's own: the markup carries that clip's milliseconds."""
    home = built(repos, tmp_path, "index.html")
    clips = [int(ms) for ms in re.findall(r'data-clipms="(\d+)"', home)]
    assert clips == [4000] * 10


def test_the_carousels_controls_are_one_row_of_two_arrows_and_the_demos(repos: Path,
                                                                        tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    assert home.count('<div class="carousel-row" role="group" aria-label="Demos">') == 1
    row = home[home.index('<div class="carousel-row"'):]
    row = row[:row.index("</section>")]
    assert row.count("data-carousel-prev") == 1 and row.count("data-carousel-next") == 1
    assert row.count("data-pick=") == 10
    assert ('<button type="button" data-pick="0" aria-current="true" aria-pressed="true" '
            'aria-label="Mines, DOSBox-X">Mines</button>') in row
    for gone in ("data-carousel-play", "data-carousel-progress", "data-carousel-time",
                 "data-carousel-count", "Choose a demo"):
        assert gone not in home, gone


@pytest.mark.parametrize(("width", "shown"), [(160, 640), (400, 640), (640, 640), (960, 960),
                                              (1280, 960)])
def test_a_pictures_cap_follows_its_file_between_two_bounds(width: int, shown: int) -> None:
    tube = motion.picture("", motion.Clip(width, width * 3 // 4, (1000,)), "a run")
    assert f'--cap:{shown}px"' in tube
    assert f'width="{width}" height="{width * 3 // 4}"' in tube


def test_a_small_clip_is_not_shown_small_on_its_page_or_its_card(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    (demos_root / "mame/gridlee/loop.webp").write_bytes(webp(160, 120, (500, 500, 1000, 2000)))
    page = built(repos, tmp_path, "mame/demos/gridlee/index.html")
    assert '<figure class="shot" style="--cap:640px">' in page
    assert "--cap:160px" not in page
    assert "--cap:160px" not in (tmp_path / "site/index.html").read_text()


def test_a_slide_whose_moments_are_not_its_clip_is_invalid(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    edit_demo(demos_root, "mame", "lineup", moments=[{"text": "One.", "ms": 1000},
                                                     {"text": "Two.", "ms": 2000}])
    with pytest.raises(Invalid, match="the moments last 3000 ms and its clip 4000 ms"):
        build.build(repos, tmp_path / "site")


def test_a_demo_the_carousel_does_not_show_names_its_own_file_when_its_moments_miss_its_clip(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    write_demo(demos_root, "mame", "extra")
    edit_demo(demos_root, "mame", "extra", moments=[{"text": "One.", "ms": 1000}])
    with pytest.raises(Invalid, match=r"content/demos/mame/extra/demo\.json: the moments last"):
        build.build(repos, tmp_path / "site")


def test_a_demo_both_servers_run_is_one_slide_of_the_server_the_carousel_names(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    write_demo(demos_root, "dosbox-x", "lineup")
    home = built(repos, tmp_path, "index.html")
    start = home.index('<section class="hero wrap"')
    hero = home[start:home.index("</section>", start)]
    assert hero.count("<b>Lineup</b>") == 1
    assert 'aria-label="2 of 10: Lineup, MAME"' in home
    # the mosaic shows it once too, under the server it is read from
    below = home[home.index('<section id="demos">'):]
    below = below[:below.index("</section>")]
    assert below.count("<b>Lineup</b>") == 1
    assert 'href="mame/demos/lineup/index.html"' in below
    assert 'href="dosbox-x/demos/lineup/index.html"' not in below
    # both servers still have the demo's own page, inside its own site
    assert (tmp_path / "site/dosbox-x/demos/lineup/index.html").is_file()


def test_a_demo_the_order_does_not_list_is_invalid(repos: Path, demos_root: Path,
                                                   tmp_path: Path) -> None:
    write_demo(demos_root, "mame", "extra", listed=False)
    with pytest.raises(Invalid, match="the order lists .* and the folders are .*'extra'"):
        build.build(repos, tmp_path / "site")


def test_a_client_with_two_code_blocks_is_invalid(repos: Path, tmp_path: Path) -> None:
    replace(repos / "scry-mame/README.md", "</details>",
            "\n\nOr this.\n\n```json\n{}\n```\n\n</details>")
    with pytest.raises(Invalid, match="read as a name, a sentence and a fenced block"):
        build.build(repos, tmp_path / "site")


def test_a_slide_whose_demo_has_no_scry_sentence_is_invalid(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    edit_demo(demos_root, "mame", "lineup", scry=None)
    with pytest.raises(Invalid, match="the carousel shows it, and it has no 'scry' sentence"):
        build.build(repos, tmp_path / "site")


def test_a_demo_the_carousel_names_and_the_site_lacks_is_invalid(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    drop_demo(demos_root, "mame", "speedf")
    with pytest.raises(Invalid, match="content/demos/mame/speedf: the carousel shows it"):
        build.build(repos, tmp_path / "site")


@pytest.mark.parametrize(("path", "old", "new", "message"), [
    ("scry-mame/README.md", "## Install", "## Setup", "no section '## Install'"),
    ("scry-mame/README.md", "```sh\ngit clone", "```bash\ngit clone",
     "does not open with a sentence and a ```sh block"),
    ("scry-mame/README.md", "<!-- scry-install:begin -->", "",
     "no '<!-- scry-install:begin -->'"),
    ("scry-mame/README.md", "### Your first question", "### First",
     "no section '### Your first question'"),
    ("scry-mame/README.md", "> Start", "Start", "holds 0 quoted prompts"),
    ("scry-mame/README.md", "<h1 align=\"center\">", "<div>", "no level-one heading"),
    ("scry-mame/README.md", "</details>\n<!-- scry-install:end", "\n<!-- scry-install:end",
     "holds 2 clients and 1 read"),
    ("scry-mame/REFERENCE.md", "scry-reference:begin index", "index",
     "no '<!-- scry-reference:begin index -->'"),
    ("scry-mame/CONTRIBUTING.md", "# Contributing", "Contributing", "no level-one heading"),
    ("scry-core/README.md", "## Credits", "## Thanks", "no section '## Credits'"),
    ("scry-core/README.md", "Developed by", "Made by", "must hold one line"),
    ("scry-mame/docs/reference/session.md", "### Try it", "Words.\n\n### Try it",
     "holds text before its first '### '"),
    ("scry-mame/docs/reference/session.md", "### What it refuses",
     "#### A note\n\n### What it refuses", "holds headings other than"),
    ("scry-mame/docs/reference/session.md", "- [`start`](session.md#start)",
     "- [`start`](/session.md#start)", "(outside the repository)"),
    ("scry-mame/README.md", "cd scry-mame\n```", "cd scry-mame\n``` trailing",
     "a fenced block was expected"),
])
def test_a_source_the_site_reads_from_is_required(repos: Path, tmp_path: Path, path: str,
                                                  old: str, new: str, message: str) -> None:
    replace(repos / path, old, new)
    with pytest.raises(Invalid, match=re.escape(message)):
        build.build(repos, tmp_path / "site")


def test_a_missing_checkout_is_invalid(repos: Path, tmp_path: Path) -> None:
    (repos / "scry-core/README.md").unlink()
    with pytest.raises(Invalid, match="no scry-core checkout"):
        build.build(repos, tmp_path / "site")


# ---- a tool's page -------------------------------------------------------------------------


def test_a_tool_has_its_own_page_with_the_example_first(repos: Path, tmp_path: Path) -> None:
    page = built(repos, tmp_path, "dosbox-x/reference/breakpoints/watch_add.html")
    assert '<span class="tag dos">DOSBox-X</span><span class="tag">Breakpoints</span>' in page
    assert '<h1 class="cmd-name">watch_add</h1>' in page
    assert '<p class="sig">watch_add(ref, mode=&quot;show&quot;)</p>' in page
    order = [page.index(f'<h2 id="{i}">') for i in (
        "try-it", "the-two-modes", "arguments", "what-comes-back", "what-it-refuses",
        "why-it-works-this-way", "related-tools")]
    assert order == sorted(order)
    assert '<figcaption>On the demo, stopped.</figcaption>' in page
    assert '<span class="tag">Ask</span><p>Use watch_add on the score.</p>' in page
    assert '<div class="pane-h">Reply <small>2 of 5 fields</small></div>' in page
    assert '<pre><code><span class="c">watch_add</span>(ref=&quot;score&quot;)' in page \
        or '<pre><code><span class="c">watch_add</span>(ref="score")' in page
    assert '<p class="then">Then let it run:</p>' in page
    assert '<dt>ref <small>string, <span class="req">required</span></small></dt>' in page
    assert '<ul class="related">' in page


def test_the_side_list_nests_the_open_tools_sections_under_it(repos: Path,
                                                             tmp_path: Path) -> None:
    page = built(repos, tmp_path, "mame/reference/breakpoints/scan.html")
    side = side_of(page)
    current = side[side.index('aria-current="page"'):]
    assert current.index(">scan</a>") < current.index('<ul class="sub"><li><a href="#try-it">')
    assert side.index(">watch_add</a>") < side.index(">scan</a>")
    assert "Breakpoints and watches." in side
    assert '<summary>Breakpoints: 3 tools</summary>' in page
    assert 'class="toc"' not in page


def test_a_command_page_links_back_to_its_side_list_and_a_family_page_does_not(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    tool = (tmp_path / "site/mame/reference/breakpoints/scan.html").read_text()
    assert '<nav class="side tools" id="side-list" aria-label="Breakpoints">' in tool
    main = tool[tool.index('<main id="content"'):tool.index("</main>")]
    assert main.endswith('<a class="tolist" href="#side-list">'
                         '<span aria-hidden="true">&#9650;</span> Tools</a>')
    family = (tmp_path / "site/mame/reference/breakpoints/index.html").read_text()
    assert 'id="side-list"' in family and 'class="tolist"' not in family


def test_a_tool_side_list_opens_on_the_servers_reference_and_ends_on_every_family(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    up = '<a class="up" href="../index.html"><span aria-hidden="true">&#9664;</span> ' \
         'MAME reference</a>'
    fams = ('<p class="grp">Families</p><ul><li><a href="../session/index.html">Session</a></li>'
            '<li><a aria-current="true" href="index.html">Breakpoints</a></li>'
            '<li><a href="../names/index.html">Names</a></li>'
            '<li><a href="../machine/index.html">Machine</a></li></ul>')
    for page in ("scan.html", "index.html"):
        text = (site / "mame/reference/breakpoints" / page).read_text()
        # on a phone, first inside the folded list; on a desktop, above the list's own scroll
        assert '<summary>Breakpoints: 3 tools</summary><a class="up"' in text
        assert f'<div class="side-top">{up}</div><div class="side-d"><p>Breakpoints</p>' in text
        assert text.count(up) == 2
        assert side_of(text).endswith(f"{fams}</div>")
    docs = (site / "mame/contributing.html").read_text()
    assert 'class="up"' not in docs and "side-top" not in docs


def test_the_families_are_named_and_ordered_by_the_servers_own_index(
        repos: Path, tmp_path: Path) -> None:
    f = repos / "scry-mame/REFERENCE.md"
    replace(f, "- [Names](docs/reference/names.md): Names and what they mean.",
            "- [Knowledge](docs/reference/names.md): Names and what they mean.")
    page = built(repos, tmp_path, "mame/reference/session/index.html")
    assert side_of(page).split('<p class="grp">Families</p>')[1].startswith(
        '<ul><li><a aria-current="true" href="index.html">Session</a></li>'
        '<li><a href="../breakpoints/index.html">Breakpoints</a></li>'
        '<li><a href="../names/index.html">Knowledge</a></li>'
        '<li><a href="../machine/index.html">Machine</a></li></ul>')


def test_no_server_page_links_the_other_server(repos: Path, tmp_path: Path) -> None:
    """A server's site is complete on its own: no page of it names the other server's pages,
    and the crumbs start at its own root. Besides the logo, the one way out is its half of the
    knowledge base."""
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    for page in sorted(site.glob("mame/**/*.html")) + sorted(site.glob("dosbox-x/**/*.html")):
        rel = page.relative_to(site).as_posix()
        key = rel.split("/", 1)[0]
        text = page.read_text()
        assert 'class="twin"' not in text, rel
        for tag in re.findall(r"<a\b[^>]*>", text):
            href = re.search(r'\bhref="([^"]+)"', tag)
            if not href or 'class="brand"' in tag:
                continue
            url = html.unescape(href[1])
            if re.match(r"[a-z][a-z0-9+.-]*:|//", url, re.I):
                continue
            target = posixpath.normpath(posixpath.join(
                posixpath.dirname(rel), url.split("#")[0]))
            half = target == "knowledge/index.html" and url.endswith(f"#{key}")
            assert half or target == key or target.startswith(key + "/"), \
                f"{rel}: {url} leaves its server"
    crumb = re.search(r'<p class="crumbs">(.*?)</p>',
                      (site / "mame/reference/breakpoints/scan.html").read_text())
    assert crumb and "MAME" in crumb[1] and "Reference" in crumb[1]


def test_a_link_to_a_tools_heading_lands_on_the_tools_page(repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    scan = (site / "mame/reference/breakpoints/scan.html").read_text()
    assert 'href="watch_add.html"' in scan and 'href="../session/start.html"' in scan
    # a family heading stays on the family's page
    assert 'href="index.html#what-each-state-means"' in scan
    index = (site / "mame/reference/index.html").read_text()
    assert 'href="session/start.html"' in index and 'href="breakpoints/scan.html"' in index


def test_a_link_to_a_section_of_a_tool_lands_on_that_section(repos: Path,
                                                             tmp_path: Path) -> None:
    track(repos / "scry-mame", "docs/reference/session.md",
          (repos / "scry-mame/docs/reference/session.md").read_text()
          + "\nSee [its arguments](breakpoints.md#arguments-1).\n")
    page = built(repos, tmp_path, "mame/reference/session/index.html")
    assert 'href="../breakpoints/watch_add.html#arguments"' in page


def test_the_family_page_lists_its_tools_and_keeps_its_own_text(repos: Path,
                                                               tmp_path: Path) -> None:
    page = built(repos, tmp_path, "mame/reference/breakpoints/index.html")
    assert '<h2 id="what-each-state-means">' in page
    assert '<a href="watch_add.html"><code>watch_add</code></a>' in page
    assert "<span>Do what scan does, by name.</span>" in page
    assert "Try it" not in page[page.index('<main'):]


@pytest.mark.parametrize(("old", "new", "message"), [
    ("### Arguments", "### Parameters", "has the sections"),
    ("### What it refuses\n\n- A name that matches several symbols (`ambiguous_ref`).\n\n"
     "### Why it works this way", "### Why it works this way", None),
    ("- `ref` (string, required): What to use.", "- ref: what", "is not '- `name` ...'"),
    ("Do what scan does, by name.\n\n", "", "does not open with"),
])
def test_a_tool_entry_out_of_shape_is_invalid(repos: Path, tmp_path: Path, old: str, new: str,
                                             message: str | None) -> None:
    f = repos / "scry-mame/docs/reference/breakpoints.md"
    text = f.read_text()
    at = text.index("<!-- scry-reference:begin scan -->")
    f.write_text(text[:at] + text[at:].replace(old, new, 1))
    if message is None:
        build.build(repos, tmp_path / "site")
        page = (tmp_path / "site/mame/reference/breakpoints/scan.html").read_text()
        assert 'id="what-it-refuses"' not in page
        return
    with pytest.raises(Invalid, match=re.escape(message)):
        build.build(repos, tmp_path / "site")


def test_a_tool_that_takes_no_argument_says_so(repos: Path, tmp_path: Path) -> None:
    replace(repos / "scry-mame/docs/reference/session.md",
            "- `ref` (string, required): What to use.\n"
            "- `mode` (one of `\"show\"`, `\"change\"`, default `\"show\"`): How.",
            "Takes no argument.")
    page = built(repos, tmp_path, "mame/reference/session/start.html")
    assert "<p>Takes no argument.</p>" in page


def test_two_entries_of_one_tool_are_invalid(repos: Path, tmp_path: Path) -> None:
    track(repos / "scry-mame", "docs/reference/session.md",
          (repos / "scry-mame/docs/reference/session.md").read_text() + "\n" + entry("scan"))
    with pytest.raises(Invalid, match="two entries of `scan`"):
        build.build(repos, tmp_path / "site")


# ---- a demo's page -------------------------------------------------------------------------


def test_a_demo_page_moves_with_its_moments_and_tells_what_was_asked_and_done(
        repos: Path, tmp_path: Path) -> None:
    page = built(repos, tmp_path, "mame/demos/gridlee/index.html")
    assert '<source media="(prefers-reduced-motion: reduce)" srcset="screen.png">' in page
    assert '<img src="loop.webp" width="640" height="400" alt="gridlee in play">' in page
    assert '<div class="crt tape" style="--ar:1.3333;--pad:0.00%;--cap:640px">' in page
    assert ('<h2 id="your-request">You ask</h2><p class="requested">&ldquo;What is the gridlee '
            "score?&rdquo;</p>") in page
    assert "<li><span>The state is loaded back.</span></li>" in page
    assert '<div class="two"><section><h2 id="what-scry-did">What SCRY did</h2>' in page
    assert "<p>SCRY read the score.</p>" in page
    assert '<h2 id="try-it-yourself">Try it yourself</h2><p>Fetch the ' in page
    assert 'href="../../reference/breakpoints/index.html"' in page
    assert "@keyframes take-1{0%{color:var(--fg)}0.00%{color:var(--fg)}25.00%" in page
    main = page[page.index("<main"):page.index('<nav class="next-demo"')]
    for gone in ("PLAY", "demo-transcript", "Run it", "uv run", "Find the credits",
                 "Tools this demo", "drops a coin and reads"):
        assert gone not in main


@pytest.mark.parametrize(("demo", "after"), [
    ("gridlee", "lineup"), ("speedf", "starfire"), ("tekken", "gridlee")])
def test_a_demo_page_ends_on_its_servers_next_demo_and_the_last_on_the_first(
        repos: Path, tmp_path: Path, demo: str, after: str) -> None:
    build.build(repos, tmp_path / "site")
    page = (tmp_path / f"site/mame/demos/{demo}/index.html").read_text()
    ways = re.findall(r'<nav class="next-demo" aria-label="Next demo"><a rel="next" '
                      r'href="([^"]+)">', page)
    assert ways == [f"../{after}/index.html"]
    assert "more-demos" not in page and "More demos" not in page
    assert page.index("next-demo") > page.index('id="what-scry-did"')


def test_a_demo_both_servers_run_shows_each_servers_own_words_on_its_index(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    write_demo(demos_root, "dosbox-x", "lineup")
    edit_demo(demos_root, "dosbox-x", "lineup", title="Lineup on DOS: a demo",
              sentence="the DOS lineup, its own words.")
    page = built(repos, tmp_path, "dosbox-x/demos/index.html")
    card = re.search(r'<li><a href="lineup/index.html">.*?</li>', page, re.S)
    assert card and "The DOS lineup, its own words." in card[0], card


def test_a_demo_pages_crumbs_and_bar_lead_to_its_servers_demos_index(
        repos: Path, tmp_path: Path) -> None:
    page = built(repos, tmp_path, "mame/demos/gridlee/index.html")
    crumb = re.search(r'<p class="crumbs">(.*?)</p>', page)
    assert crumb and '<a href="../index.html">Demos</a>' in crumb[1]
    bar = page[page.index('<header class="menubar"'):page.index("</header>")]
    assert '<a href="../../demos/index.html" aria-current="page">Demos</a>' in bar
    assert "see-it-run" not in page


def test_each_server_has_a_demos_index_of_its_own_demos_only(repos: Path,
                                                             tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    for key, mine in (("mame", ["gridlee", "lineup", "speedf", "starfire", "tekken"]),
                      ("dosbox-x", ["monkey", "mines", "dpaint", "bricks", "rechip"])):
        page = (site / f"{key}/demos/index.html").read_text()
        main = page[page.index("<main"):page.index("</main>")]
        cards = re.findall(r'<li><a href="([a-z-]+)/index.html">', main)
        assert cards == mine, key
        for d in mine:
            assert f'src="{d}/loop.webp"' in main
            assert f"The {d} demo, run by its own script." in main
        assert "../../" not in main.split('<ul class="shots">', 1)[1]
        assert f"{key}/demos/index.html" in (site / "sitemap.xml").read_text()
        assert f"({key}/demos/index.html)" in (site / "llms.txt").read_text()


def test_a_servers_documents_list_its_demos_index(repos: Path, tmp_path: Path) -> None:
    side = side_of(built(repos, tmp_path, "mame/index.html"))
    assert '<a href="demos/index.html">All demos</a>' in side


@pytest.mark.parametrize(("heading", "field"), [("Try it yourself", "try_it"),
                                                ("What SCRY did", "story")])
def test_a_demo_page_with_one_of_the_two_parts_is_one_column(
        repos: Path, demos_root: Path, tmp_path: Path, heading: str, field: str) -> None:
    edit_demo(demos_root, "mame", "gridlee", **{field: ""})
    page = built(repos, tmp_path, "mame/demos/gridlee/index.html")
    assert '<div class="two one">' in page
    assert f">{heading}</h2>" not in page


def test_a_demo_with_a_video_offers_its_sound_and_one_without_it_does_not(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site/mame/demos"
    heard = (site / "lineup/index.html").read_text()
    assert '<button type="button" class="sound-btn" hidden aria-pressed="false"' in heard
    assert '<script defer src="../../../demo.js"></script>' in heard
    assert (tmp_path / "site/demo.js").is_file()
    silent = (site / "gridlee/index.html").read_text()
    assert "sound-btn" not in silent and "demo.js" not in silent


def test_a_demos_video_the_carousel_does_not_show_is_copied_for_its_page(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    write_demo(demos_root, "mame", "extra", video=b"extra")
    build.build(repos, tmp_path / "site")
    assert (tmp_path / "site/mame/demos/extra/loop.webm").read_bytes() == b"extra"


def test_a_picture_that_is_not_an_animated_webp_is_invalid(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    (demos_root / "mame/gridlee/loop.webp").write_bytes(b"RIFF\0\0\0\0WEBPVP8 ")
    with pytest.raises(Invalid, match="not an animated WebP: 0 frames"):
        build.build(repos, tmp_path / "site")


@pytest.mark.parametrize(("setup", "message"), [
    ("still", r"content/demos/mame/gridlee/demo\.json: the folder holds no screen\.png"),
    ("unreadable", r"cannot copy .*gridlee/screen\.png"),
    ("deleted", r"content/demos/mame/gridlee/demo\.json: the folder holds no loop\.webp"),
    ("not_webp", r"content/demos/mame/gridlee/loop\.webp is not a WebP file"),
])
def test_a_demo_whose_files_cannot_be_shown_is_invalid(
        repos: Path, demos_root: Path, tmp_path: Path, setup: str, message: str) -> None:
    gridlee = demos_root / "mame/gridlee"
    if setup == "still":
        (gridlee / "screen.png").unlink()
    elif setup == "unreadable":
        (gridlee / "screen.png").chmod(0)
    elif setup == "deleted":
        (gridlee / "loop.webp").unlink()
    else:
        (gridlee / "loop.webp").write_bytes(b"GIF89a")
    try:
        with pytest.raises(Invalid, match=message):
            build.build(repos, tmp_path / "site")
    finally:
        if setup == "unreadable":
            (gridlee / "screen.png").chmod(0o644)


def test_an_index_that_links_no_family_is_invalid(repos: Path, tmp_path: Path) -> None:
    f = repos / "scry-mame/REFERENCE.md"
    text = f.read_text()
    begin, end = "<!-- scry-reference:begin index -->", "<!-- scry-reference:end index -->"
    f.write_text(text[:text.index(begin) + len(begin)] + "\nNone yet.\n" + text[text.index(end):])
    with pytest.raises(Invalid, match="links no 'docs/reference/<family>.md'"):
        build.build(repos, tmp_path / "site")


@pytest.mark.parametrize(("change", "message"), [
    ({"surprise": "x"}, r"unknown fields \['surprise'\]"),
    ({"title": ""}, "'title' is empty"),
    ({"ask": 3}, "'ask' must be text"),
    ({"moments": []}, "'moments' must list at least one moment"),
    ({"moments": [{"text": "One."}]}, "moment 1 has no positive 'ms'"),
    ({"moments": [{"text": "One.", "ms": 0}]}, "moment 1 has no positive 'ms'"),
    ({"moments": [{"text": "One.", "ms": True}]}, "moment 1 has no positive 'ms'"),
    ({"moments": [{"text": "One.", "ms": "1000"}]}, "moment 1 has no positive 'ms'"),
    ({"moments": [{"ms": 4000}]}, "moment 1 has no 'text'"),
])
def test_a_demo_file_that_breaks_the_shape_is_invalid(
        repos: Path, demos_root: Path, tmp_path: Path, change: dict[str, object],
        message: str) -> None:
    edit_demo(demos_root, "mame", "gridlee", **change)
    with pytest.raises(Invalid, match=f"content/demos/mame/gridlee/demo.json: .*{message}"):
        build.build(repos, tmp_path / "site")


def test_a_demo_file_that_is_not_json_is_invalid(repos: Path, demos_root: Path,
                                                 tmp_path: Path) -> None:
    (demos_root / "mame/gridlee/demo.json").write_text("{", encoding="utf-8")
    with pytest.raises(Invalid, match="demo.json: cannot read it"):
        build.build(repos, tmp_path / "site")


def test_a_demo_folder_named_outside_the_site_s_names_is_invalid(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    write_demo(demos_root, "mame", "Big Demo")
    with pytest.raises(Invalid, match="'Big Demo' is not a name of"):
        build.build(repos, tmp_path / "site")


def test_a_demo_listed_twice_or_with_no_folder_is_invalid(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    index = demos_root / "mame/index.json"
    order = json.loads(index.read_text())["order"]
    index.write_text(json.dumps({"order": [*order, "ghost"]}), encoding="utf-8")
    with pytest.raises(Invalid, match="the order lists .*'ghost'.* and the folders are"):
        build.build(repos, tmp_path / "site")
    index.write_text(json.dumps({"order": [*order, order[0]]}), encoding="utf-8")
    with pytest.raises(Invalid, match="a demo is listed twice"):
        build.build(repos, tmp_path / "site")


def test_an_example_of_three_calls_is_invalid() -> None:
    pair = 'Call:\n\n```text\nresume()\n```\n\nReply:\n\n```json\n{"a": 1}\n```\n\n'
    md = (f"Here.\n\nAsk:\n\n> Run it.\n\n{pair}Then:\n\n{pair}Then:\n\n{pair}"
          "It ran.\n\n<details><summary>All</summary>\n\nx\n\n</details>\n")
    with pytest.raises(Invalid, match="one or two 'Call:'"):
        example.parse(md, "x")
    two = md.replace(f"Then:\n\n{pair}", "", 1)
    assert len(example.parse(two, "x").calls) == 2


def test_an_example_with_nothing_in_it_is_invalid() -> None:
    with pytest.raises(Invalid, match="the example is not where, 'Ask:'"):
        example.parse("", "x")


def test_a_reply_value_and_a_line_that_is_no_call_keep_their_colours() -> None:
    assert example.json_code('{"status": "INVALID"}') == \
        '{<span class="k">&quot;status&quot;</span>: <span class="bad">&quot;INVALID&quot;</span>}'
    assert example.call_code("10 items") == "10 items"
    assert example.pane("text", "plain words") == (
        '<div class="pane"><div class="pane-h">Text</div><pre><code>plain words</code></pre>'
        "</div>")


@pytest.mark.parametrize(("width", "height", "aspect"), [
    (960, 600, 4 / 3), (512, 480, 4 / 3), (1024, 760, 4 / 3), (960, 432, 50 / 27)])
def test_a_full_screen_fills_a_4_3_tube_and_a_band_keeps_its_pixel_shape(
        width: int, height: int, aspect: float) -> None:
    assert motion.Clip(width, height, (1000,)).aspect == pytest.approx(aspect)


def test_a_clip_is_read_from_its_chunks(tmp_path: Path) -> None:
    f = tmp_path / "a.webp"
    f.write_bytes(webp(960, 432, (40, 60, 4608)))
    c = motion.clip(f, "a.webp")
    assert (c.width, c.height, c.ms) == (960, 432, 4708)


# ---- sources, links, twins ------------------------------------------------------------------


def test_a_chunk_of_odd_length_is_padded_to_the_next_one(tmp_path: Path) -> None:
    data = webp(320, 200, (1000, 2000))
    exif = b"EXIF" + struct.pack("<I", 3) + b"abc" + b"\0"
    body = data[12:]
    vp8x_end = 8 + 10
    odd = body[:vp8x_end] + exif + body[vp8x_end:]
    f = tmp_path / "odd.webp"
    f.write_bytes(b"RIFF" + struct.pack("<I", 4 + len(odd)) + b"WEBP" + odd)
    c = motion.clip(f, "odd.webp")
    assert (c.width, c.height, c.frames_ms) == (320, 200, (1000, 2000))


def test_an_out_that_holds_something_no_build_made_is_refused_and_kept(
        repos: Path, tmp_path: Path) -> None:
    """`--out` is replaced whole: a directory a build did not make (the site's own checkout, a
    home) would be deleted with everything in it."""
    out = tmp_path / "mine"
    out.mkdir()
    (out / "keep.txt").write_text("mine")
    with pytest.raises(Invalid, match=r"--out .*mine holds files no build made"):
        build.build(repos, out)
    assert (out / "keep.txt").read_text() == "mine"
    build.build(repos, tmp_path / "site")
    build.build(repos, tmp_path / "site")
    (tmp_path / "empty").mkdir()
    build.build(repos, tmp_path / "empty")


def test_a_tracked_symlink_is_not_followed_into_the_site(repos: Path, tmp_path: Path) -> None:
    """A tracked link is copied as the file it points at, which can be the checkout's own
    `.git/config` with the workflow's token in it."""
    mame = repos / "scry-mame"
    still = mame / "demos/gridlee/screen.png"
    still.unlink()
    still.symlink_to("../../.git/config")
    subprocess.run(["git", "-C", str(mame), "add", "-A"], check=True)
    with pytest.raises(Invalid, match=r"no repository tracks:\n.*gridlee/screen.png"):
        build.build(repos, tmp_path / "site")
    assert not (tmp_path / "site").exists()


def test_a_link_to_an_untracked_path_is_invalid(repos: Path, tmp_path: Path) -> None:
    f = repos / "scry-mame/docs/reference/session.md"
    f.write_text(f.read_text() + "\nSee [gone](../../nowhere.md).\n")
    with pytest.raises(Invalid, match=r"scry-mame/docs/reference/session.md: \.\./\.\./nowhere.md"):
        build.build(repos, tmp_path / "site")
    assert not (tmp_path / "site").exists()


def test_a_link_only_the_markdown_twin_resolves_is_invalid_too(repos: Path,
                                                               tmp_path: Path) -> None:
    """An unused reference definition is no link of the HTML page, but the page's markdown twin
    and `llms.txt` carry it as written."""
    f = repos / "scry-mame/docs/reference/session.md"
    f.write_text(f.read_text() + "\n[gone]: ../../nowhere.md\n")
    with pytest.raises(Invalid, match=r"scry-mame/docs/reference/session.md: \.\./\.\./nowhere.md"):
        build.build(repos, tmp_path / "site")
    assert not (tmp_path / "site").exists()


def test_a_reference_page_the_index_misses_is_invalid_and_a_folder_under_it_is_not(
        repos: Path, tmp_path: Path) -> None:
    track(repos / "scry-dosbox-x", "docs/reference/tour/TRANSCRIPT.md", "# The tour\n")
    build.build(repos, tmp_path / "site")
    track(repos / "scry-dosbox-x", "docs/reference/extra.md", "# Extra\n")
    with pytest.raises(Invalid, match="does not list: \\['docs/reference/extra.md'\\]"):
        build.build(repos, tmp_path / "site")


def test_an_index_naming_an_untracked_page_is_invalid(repos: Path, tmp_path: Path) -> None:
    subprocess.run(["git", "-C", str(repos / "scry-mame"), "rm", "-q", "--cached",
                    "docs/reference/session.md"], check=True)
    with pytest.raises(Invalid, match="names docs/reference/session.md, which is not tracked"):
        build.build(repos, tmp_path / "site")


def test_a_family_with_no_entry_is_invalid(repos: Path, tmp_path: Path) -> None:
    track(repos / "scry-mame", "docs/reference/session.md", "# The Session tools\n\nNone.\n")
    with pytest.raises(Invalid, match="no '<!-- scry-reference:begin <tool> -->' entry"):
        build.build(repos, tmp_path / "site")


def test_a_family_named_index_is_invalid(repos: Path, tmp_path: Path) -> None:
    dx = repos / "scry-dosbox-x"
    replace(dx / "REFERENCE.md", "<!-- scry-reference:end index -->",
            "- [Index](docs/reference/index.md): All. [`i`](docs/reference/index.md#i)\n"
            "<!-- scry-reference:end index -->")
    track(dx, "docs/reference/index.md", "# Index\n")
    with pytest.raises(Invalid, match="'index'"):
        build.build(repos, tmp_path / "site")


@pytest.mark.parametrize("breaks", ["home", "check"])
def test_a_failed_build_leaves_the_previous_site(repos: Path, demos_root: Path, tmp_path: Path,
                                                 breaks: str) -> None:
    site = tmp_path / "site"
    build.build(repos, site)
    (site / "marker").write_text("previous")
    if breaks == "home":
        edit_demo(demos_root, "mame", "lineup", scry=None)
    else:
        f = repos / "scry-mame/docs/reference/session.md"
        f.write_text(f.read_text() + "\n[gone](breakpoints.md#nowhere)\n")
    with pytest.raises(Invalid):
        build.build(repos, site)
    assert (site / "marker").read_text() == "previous"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["content", "repos", "site"]


@pytest.mark.parametrize("where", [".", "repos", "repos/scry-mame", "file"])
def test_out_never_replaces_the_sources_or_a_file(repos: Path, tmp_path: Path,
                                                  where: str) -> None:
    out = tmp_path / where
    if where == "file":
        out.write_text("x")
    with pytest.raises(Invalid, match="--out"):
        build.build(repos, out)
    assert (repos / "scry-mame/README.md").is_file()


@pytest.mark.parametrize(("setup", "message"), [
    ("not_git", "not a git checkout"),
    ("deleted", "cannot read scry-mame/CONTRIBUTING.md"),
    ("no_reference", "cannot read scry-mame/REFERENCE.md"),
])
def test_an_unreadable_source_is_invalid(repos: Path, tmp_path: Path, setup: str,
                                         message: str) -> None:
    mame = repos / "scry-mame"
    if setup == "not_git":
        subprocess.run(["rm", "-rf", str(mame / ".git")], check=True)
    elif setup == "deleted":
        (mame / "CONTRIBUTING.md").unlink()
    else:
        (mame / "REFERENCE.md").unlink()
    with pytest.raises(Invalid, match=message):
        build.build(repos, tmp_path / "site")


def test_names_with_digits_and_hyphens_are_pages(repos: Path, demos_root: Path,
                                                 tmp_path: Path) -> None:
    dx = repos / "scry-dosbox-x"
    write_demo(demos_root, "dosbox-x", "speed-fight")
    replace(dx / "REFERENCE.md", "<!-- scry-reference:end index -->",
            "- [Gfx2](docs/reference/gfx-2.md): Pictures. [`g`](docs/reference/gfx-2.md#g)\n"
            "<!-- scry-reference:end index -->")
    track(dx, "docs/reference/gfx-2.md", family("Gfx2", "g"))
    build.build(repos, tmp_path / "site")
    assert (tmp_path / "site/dosbox-x/demos/speed-fight/index.html").is_file()
    assert (tmp_path / "site/dosbox-x/reference/gfx-2/g.html").is_file()


def test_links_land_on_the_page_the_repository_means(repos: Path, tmp_path: Path) -> None:
    mame = repos / "scry-mame"
    track(mame, "docs/diagram.svg", "<svg/>")
    f = mame / "CONTRIBUTING.md"
    f.write_text(f.read_text() + "\n[home](.) [top](./#install) [demo](demos/gridlee/) "
                 "[spaced](docs/reference/session.md#start) ![d](docs/diagram.svg) "
                 "[up](HTTPS://example.org/)\n")
    page = built(mame.parent, tmp_path, "mame/contributing.html")
    assert 'href="index.html"' in page
    assert 'href="index.html#install"' in page
    assert 'href="demos/gridlee/index.html"' in page
    assert 'href="reference/session/start.html"' in page
    assert 'src="docs/diagram.svg"' in page
    assert (tmp_path / "site/mame/docs/diagram.svg").read_text() == "<svg/>"
    assert 'href="HTTPS://example.org/"' in page


def test_a_readme_picture_and_its_still_are_copied_beside_the_page(repos: Path,
                                                                  tmp_path: Path) -> None:
    page = built(repos, tmp_path, "dosbox-x/index.html")
    assert 'srcset="demos/monkey/screen.png"' in page
    assert 'src="demos/monkey/loop.webp"' in page
    assert (tmp_path / "site/dosbox-x/demos/monkey/screen.png").is_file()


def test_a_template_key_inside_a_page_is_left_alone(repos: Path, tmp_path: Path) -> None:
    f = repos / "scry-mame/CONTRIBUTING.md"
    f.write_text(f.read_text() + "\nLiteral `{{credits}}` and {{body}}.\n")
    page = built(repos, tmp_path, "mame/contributing.html")
    assert "<code>{{credits}}</code> and {{body}}." in page


def test_a_blank_line_inside_a_code_block_keeps_its_spaces(repos: Path, tmp_path: Path) -> None:
    f = repos / "scry-mame/CONTRIBUTING.md"
    f.write_text(f.read_text() + "\n```python\nif a:\n    b()\n    \n    c()\n```\n")
    page = built(repos, tmp_path, "mame/contributing.html")
    assert "    b()\n    \n    c()" in page


def test_the_build_lists_each_checkout_with_its_own_index_whatever_git_set_for_the_caller(
        repos: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A git hook runs with this repository's index and directory set; read with them, every other
    checkout would be listed through the wrong repository."""
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "somebody-elses-index"))
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "somebody-elses-dir"))
    build.build(repos, tmp_path / "site")
    assert (tmp_path / "site/index.html").is_file()


@pytest.mark.parametrize(("written", "shown"), [
    ('<p align="center">a</p>', '<p class="center">a</p>'),
    ("<div align='center'>a</div>", '<div class="center">a</div>'),
    ('<p id="x" align="center">a</p>', '<p id="x" class="center">a</p>'),
    ('<h2 align=center>a</h2>', '<h2 class="center">a</h2>'),
    ('<p align="center" class="wide">a</p>', '<p class="center wide">a</p>'),
    ('<p class="wide" align="center">a</p>', '<p class="center wide">a</p>'),
])
def test_whatever_a_readme_centres_is_centred_by_a_class(written: str, shown: str) -> None:
    assert shown in render.markdown(written + "\n")


def test_a_wav_a_page_links_is_copied_so_the_site_plays_it(
        repos: Path, demos_root: Path, tmp_path: Path) -> None:
    edit_demo(demos_root, "mame", "gridlee", story="Held to [music.wav](music.wav).")
    track(repos / "scry-mame", "demos/gridlee/music.wav", b"RIFF")
    build.build(repos, tmp_path / "site")
    page = (tmp_path / "site/mame/demos/gridlee/index.html").read_text()
    assert 'href="music.wav"' in page
    assert (tmp_path / "site/mame/demos/gridlee/music.wav").read_bytes() == b"RIFF"


def test_a_demo_s_twin_is_what_its_page_says_with_its_links_resolved(
        repos: Path, tmp_path: Path) -> None:
    twin = built(repos, tmp_path, "mame/demos/gridlee/index.md")
    assert twin.startswith("# Gridlee: a demo of the game\n\nThe gridlee demo drops a coin")
    assert "## You ask\n\nWhat is the gridlee score?" in twin
    assert "1. The input drops a coin.\n2. The state is loaded back." in twin
    assert "## What SCRY did\n\nSCRY read the score." in twin
    assert "## Try it yourself\n\nFetch the gridlee ROM" in twin
    assert "](../../reference/breakpoints/index.md)" in twin


def test_every_source_page_has_a_markdown_twin_and_llms_txt_lists_them(repos: Path,
                                                                       tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    twin = (site / "mame/reference/breakpoints/index.md").read_text()
    assert twin.startswith("# The Breakpoints tools") and "(../session/index.md#start)" in twin
    readme = (site / "mame/index.md").read_text()
    assert "(demos/gridlee/index.md)" in readme
    assert "[Session](reference/index.md#the-session)" in readme
    assert not (site / "mame/reference/breakpoints/scan.md").exists()
    llms = (site / "llms.txt").read_text()
    assert llms.startswith("# SCRY\n\n> ")
    assert "- [The Breakpoints tools](mame/reference/breakpoints/index.md): " in llms
    assert "## MAME\n" in llms and "## scry-core\n" in llms


def test_the_page_doc_side_lists_the_repositorys_pages_with_the_open_ones_sections(
        repos: Path, tmp_path: Path) -> None:
    page = built(repos, tmp_path, "mame/index.html")
    side = side_of(page)
    assert '<a aria-current="page" href="index.html">scry-mame</a><ul class="sub">' in side
    assert '<a href="#install">Install</a>' in side
    assert side.index(">Overview<") < side.index(">Demos<") < side.index(">Reference<")


def test_no_page_says_the_readme_as_a_link_or_an_entry(repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    for page in sorted(site.rglob("*.html")):
        assert ">The README</a>" not in page.read_text(), page
    core = (site / "core/docs/file-names.html").read_text()
    assert '<a href="../index.html">scry-core</a>' in side_of(core)


def keys_and_bar(page: str, out: str) -> dict[str, list[tuple[str, str, bool]]]:
    """The bar's and the key bar's links: label, target from the site's root, marked or not.
    A page with the reading foot has no key bar."""
    found = {}
    for part, pattern in (("bar", r"<nav aria-label=[^>]*>(.*?)</nav></div></header>"),
                          ("keys", r'<ul class="keybar">(.*?)</ul>')):
        block = re.search(pattern, page, re.S)
        if part == "keys" and not block:
            continue
        assert block, (out, part)
        links = []
        for href, attrs, inner in re.findall(r'<a href="([^"]*)"([^>]*)>(.*?)</a>', block[1]):
            path, mark, fragment = href.partition("#")
            if not path.startswith("https://"):
                path = (posixpath.normpath(posixpath.join(posixpath.dirname(out), path))
                        if path else out).lstrip("/")
            label = re.sub(r"<b>F\d</b>|<[^>]+>", "", inner)
            links.append((label, path + mark + fragment, 'aria-current="page"' in attrs))
        found[part] = links
    return found


@pytest.mark.parametrize(("out", "server", "current"), [
    ("index.html", "", ""), ("privacy.html", "", ""), ("404.html", "", ""),
    ("core/index.html", "", ""), ("reference/index.html", "", "Reference"),
    ("knowledge/index.html", "", "Knowledge"), ("mame/index.html", "mame", ""),
    ("mame/demos/index.html", "mame", "Demos"),
    ("mame/demos/gridlee/index.html", "mame", "Demos"),
    ("dosbox-x/demos/index.html", "dosbox-x", "Demos"),
    ("mame/reference/index.html", "mame", "Reference"),
    ("mame/reference/breakpoints/index.html", "mame", "Reference"),
    ("mame/reference/breakpoints/scan.html", "mame", "Reference"),
])
def test_the_bar_and_the_keys_are_the_same_five_with_the_section_marked(
        repos: Path, tmp_path: Path, out: str, server: str, current: str) -> None:
    root = f"{server}/" if server else ""
    targets = [f"{root}index.html#install",
               f"{server}/demos/index.html" if server else "index.html#demos",
               f"{root}reference/index.html",
               f"knowledge/index.html#{server}" if server else "knowledge/index.html",
               "https://github.com/scry-mcp" + (f"/scry-{server}" if server else "")]
    five = [(label, target, label == current) for label, target in zip(
        ("Install", "Demos", "Reference", "Knowledge", "GitHub"), targets, strict=True)]
    page = built(repos, tmp_path, out)
    full = out in FULL_FOOT
    assert keys_and_bar(page, out) == ({"bar": five, "keys": five} if full else {"bar": five})
    assert re.findall(r"<b>(F\d)</b>", page) == (["F1", "F2", "F3", "F4", "F5"] if full else [])


FULL_FOOT = ("index.html", "privacy.html", "cookies.html", "404.html", "mame/index.html",
             "dosbox-x/index.html", "mame/demos/index.html", "mame/demos/gridlee/index.html",
             "dosbox-x/demos/index.html")
READING_FOOT = ("core/index.html", "core/docs/file-names.html", "mame/contributing.html",
                "reference/index.html", "knowledge/index.html", "mame/reference/index.html",
                "mame/reference/breakpoints/index.html", "mame/reference/breakpoints/scan.html")


def foot_of(page: str) -> str:
    found = re.search(r"<footer.*?</footer>", page, re.S)
    assert found
    return found[0]


def sentence(foot: str) -> str:
    found = re.search(r'<p class="who">(.*?)</p>', foot)
    assert found
    return re.sub(r"<[^>]+>", "", found[1])


@pytest.mark.parametrize("out", FULL_FOOT)
def test_a_full_foot_carries_the_key_bar_and_both_logos_with_their_links(
        repos: Path, tmp_path: Path, out: str) -> None:
    foot = foot_of(built(repos, tmp_path, out))
    root = "" if out == "404.html" else posixpath.relpath(".", posixpath.dirname(out) or ".")
    assert 'class="keybar"' in foot
    assert (f'<a class="brand" href="{root}/index.html"><img src="{root}/scry-logo.png" '
            'alt="SCRY, home"') in foot
    assert (f'<a class="club" href="https://msdos.club/"><img src="{root}/msdos-club.webp" '
            'alt="MS-DOS Club"') in foot
    assert (tmp_path / "site" / "msdos-club.webp").is_file()


@pytest.mark.parametrize("out", READING_FOOT)
def test_a_reading_foot_is_links_and_credits_with_no_picture_and_no_keys(
        repos: Path, tmp_path: Path, out: str) -> None:
    foot = foot_of(built(repos, tmp_path, out))
    assert "<img" not in foot and "keybar" not in foot
    server = out.split("/")[0] if out.startswith(("mame/", "dosbox-x/")) else ""
    names = [f"scry-{server}"] if server else ["scry-mame", "scry-dosbox-x"]
    links = re.search(r'<div class="foot-links"><p>(.*?)</p>', foot)
    assert links
    assert re.findall(r">([^<>]+)</a>", links[1]) == [*names, "scry-core"]
    assert ("privacy.html" in foot) is (not server)


def test_the_foots_sentence_says_in_plain_words_what_the_site_is(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    assert sentence(foot_of((site / "index.html").read_text())) == (
        "SCRY lets your AI client look inside MAME and DOSBox-X. "
        "Code: scry-mame, scry-dosbox-x and scry-core.")
    assert sentence(foot_of((site / "mame/index.html").read_text())) == (
        "SCRY lets your AI client look inside MAME. Code: scry-mame and scry-core.")


def test_the_home_numbers_four_sections_and_its_hero_has_one_button(
        repos: Path, tmp_path: Path) -> None:
    """The home has no section of its own for the servers and no button that leads to one."""
    home = built(repos, tmp_path, "index.html")
    assert re.findall(r'<section id="([^"]+)"[^>]*>\n<div class="section-h">'
                      r'<span class="n" aria-hidden="true">(\d+)</span>', home) == [
        ("capabilities", "01"), ("demos", "02"), ("knowledge", "03"), ("install", "04")]
    cta = re.search(r'<p class="cta">(.*?)</p>', home, re.S)
    assert cta and re.findall(r'href="([^"]+)"', cta[1]) == ["#install"]
    assert 'class="menu"' not in home


def test_a_page_describes_itself_by_its_first_paragraph(repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    core = (tmp_path / "site/core/index.html").read_text()
    assert '<meta name="description" content="Shared.">' in core
    tool = (tmp_path / "site/mame/reference/breakpoints/scan.html").read_text()
    assert '<meta name="description" content="Do what scan does, by name.">' in tool


def test_a_hash_line_inside_a_fence_is_no_heading_and_no_section_edge() -> None:
    md = "```sh\n# a comment, not a title\n## Not a section\n```\n\n# Real title\n\n" \
         "## Real\nbody\n```\n## inside\n```\nstill real\n\n## Next\n"
    assert sources.title_of(md, "x") == "Real title"
    assert sources.section(md, "Real", "x") == "body\n```\n## inside\n```\nstill real\n\n"
    with pytest.raises(Invalid):
        sources.section(md, "Not a section", "x")
    with pytest.raises(Invalid):
        sources.title_of("```\n# only in a fence\n```\n", "x")


def test_a_front_door_is_titled_by_the_text_of_its_h1() -> None:
    md = '<h1 align="center">\n  <img src="logo.png" alt="SCRY"><br>\n  scry-mame\n</h1>\n'
    assert sources.title_of(md, "x") == "scry-mame"


def test_a_line_break_character_that_is_not_a_newline_ends_no_line() -> None:
    md = "# T\n\nword\x0b```x\n\n## Section\nbody\n"
    assert sources.section(md, "Section", "x") == "body\n"


def test_a_fence_in_a_list_item_is_code_however_far_it_is_indented() -> None:
    md = "- item\n\n    ```\n    [home](README.md)\n    ```\n\n[home](README.md)\n"
    assert sources.masked(md).count("[home](README.md)") == 1


def _page(markdown: str) -> sources.Page:
    repo = sources.Repo("mame", "scry-mame", "MAME", Path("."))
    return sources.Page(repo, "README.md", "mame/index.html", "overview", markdown,
                        title="Title")


def test_a_bullet_list_is_no_description_and_emphasis_is() -> None:
    assert build.describe(_page("# Title\n\n* only a list\n")) == "Title"
    assert build.describe(_page("# Title\n\n*Emphasised* words\n")) == "Emphasised words"


@pytest.mark.parametrize("rule", ["***", "___"])
def test_a_thematic_break_is_no_description(rule: str) -> None:
    assert build.describe(_page(f"# Title\n\n{rule}\n\nThe real paragraph.\n")) \
        == "The real paragraph."


def test_a_long_first_paragraph_is_cut_at_a_word_and_a_page_without_one_has_its_title() -> None:
    words = " ".join(["word"] * 80)
    cut = build.describe(_page(f"# Title\n\n```\ncode\n```\n\n{words}.\n"))
    assert len(cut) <= 201 and cut.endswith("word…"), cut
    assert build.describe(_page("# Title\n\n- only a list\n")) == "Title"


def test_a_fenced_block_is_a_pane_and_a_shell_line_hangs_under_its_command() -> None:
    out = render.markdown("```sh\nclaude mcp add --scope user x\n# a note\n```\n")
    assert out.startswith('<div class="pane"><div class="pane-h">Shell</div><pre data-copy>')
    assert '<span class="l"><span class="p">$ </span>claude mcp add <span class="nb">--scope' \
           "</span> user x</span>" in out
    assert '<span class="l d"># a note</span>' in out
    reply = render.markdown('```json\n{"a": 1, "ok": "ok", "s": "x"}\n```\n')
    assert '<span class="k">&quot;a&quot;</span>: <span class="n">1</span>' in reply
    assert '<span class="ok">&quot;ok&quot;</span>' in reply and ': &quot;x&quot;}' in reply


def test_a_details_block_folds_like_every_other() -> None:
    assert '<details class="whole"><summary>' in render.markdown(
        "<details><summary>More</summary>\n\nText.\n\n</details>\n")


# ---- twins and the link check ---------------------------------------------------------------


def test_a_code_block_s_language_is_text_in_its_title() -> None:
    out = render.markdown("```<b>x\ny\n```\n")
    assert '<div class="pane-h">&lt;B&gt;X</div>' in out
    assert '<div class="pane-h">Shell</div>' in render.markdown("```sh\tlabel\ny\n```\n")


def test_html_shown_in_a_code_block_is_text_and_no_link(repos: Path, tmp_path: Path) -> None:
    replace(repos / "scry-mame/CONTRIBUTING.md", "Run the checks.",
            'Run the checks.\n\n```html\n<img src="nope.png" id="here"><a href="#top">x</a>\n```')
    build.build(repos, tmp_path / "site")
    page = (tmp_path / "site/mame/contributing.html").read_text()
    assert "&lt;img src=&quot;nope.png&quot; id=&quot;here&quot;&gt;" in page


def test_a_link_in_a_fenced_block_of_a_twin_is_code_and_stays_as_written() -> None:
    links = render.Links({("mame", "README.md"): "mame/index.html"}, {"mame": {"README.md"}})
    twin = render.twin(_page("[home](README.md)\n\n```\n[home](README.md)\n```\n"), links)
    assert twin == "[home](index.md)\n\n```\n[home](README.md)\n```\n"


def _twin(markdown: str, tracked: tuple[str, ...] = ("README.md", "REFERENCE.md",
                                                   "screen.png")) -> str:
    links = render.Links({("mame", "README.md"): "mame/index.html",
                          ("mame", "REFERENCE.md"): "mame/reference/index.html"},
                         {"mame": set(tracked)})
    out = render.twin(_page(markdown), links)
    assert links.broken == []
    return out


@pytest.mark.parametrize(("source", "want"), [
    ("[![a](screen.png)](REFERENCE.md)", "[![a](screen.png)](reference/index.md)"),
    ("[home](README.md 'the home')", "[home](index.md 'the home')"),
    ("[home](README.md (the home))", "[home](index.md (the home))"),
    ("[home](<README.md> \"t\")", "[home](<index.md> \"t\")"),
    ("[home](\n  README.md\n)", "[home](\n  index.md\n)"),
    ("`[home](README.md)` and [home](README.md)", "`[home](README.md)` and [home](index.md)"),
    ("``a ` [home](README.md) ``", "``a ` [home](README.md) ``"),
    ("[home][h]\n\n[h]: README.md\n", "[home][h]\n\n[h]: index.md\n"),
    ("[h]: <README.md> 'the home'\n\n[home][h]", "[h]: <index.md> 'the home'\n\n[home][h]"),
    ("<https://example.org/a> and [x](https://example.org/b)",
     "<https://example.org/a> and [x](https://example.org/b)"),
    ("[home]\\(README.md)", "[home]\\(README.md)"),
])
def test_a_twin_resolves_each_link_shape_markdown_reads_and_no_other(source: str,
                                                                    want: str) -> None:
    assert _twin(source) == want


def test_a_destination_with_parentheses_is_one_destination() -> None:
    out = _twin("[x](REFERENCE_(1).md)", ("README.md", "REFERENCE_(1).md"))
    assert out == "[x](https://github.com/scry-mcp/scry-mame/blob/main/REFERENCE_%281%29.md)"


def test_a_twin_that_cannot_account_for_every_link_markdown_reads_is_invalid() -> None:
    with pytest.raises(Invalid, match=r"mame/README.md.*destinations"):
        _twin("> [home](README.md)\n>\n> [h]: README.md\n")


def test_a_link_markdown_reads_that_the_scan_missed_is_invalid_even_with_a_definition() -> None:
    with pytest.raises(Invalid, match=r"mame/README.md.*destinations"):
        _twin("[x]()\n\n[h]: README.md\n")


def test_an_empty_destination_is_invalid_and_names_what_differs() -> None:
    with pytest.raises(Invalid, match=r"destinations markdown reads.*''"):
        _twin("[x]()\n")


def test_a_definition_an_image_uses_resolves_as_an_image() -> None:
    assert _twin("![x][img]\n\n[img]: screen.png\n") == "![x][img]\n\n[img]: screen.png\n"
    assert _twin("![img]\n\n[img]: screen.png\n") == "![img]\n\n[img]: screen.png\n"
    assert _twin("[x][img]\n\n[img]: screen.png\n").endswith(
        "[img]: https://github.com/scry-mcp/scry-mame/blob/main/screen.png\n")


def test_an_indented_line_after_a_definition_is_code_and_is_no_missed_link() -> None:
    src = "[h]: README.md\n    [home](README.md)\n"
    assert _twin(src) == "[h]: index.md\n    [home](README.md)\n"


def test_a_reference_use_resolves_through_its_definition_only() -> None:
    assert _twin("[a][h]\n\n[h]: README.md\n") == "[a][h]\n\n[h]: index.md\n"


@pytest.mark.parametrize("eol", ["\r\n", "\r"])
def test_a_twin_reads_a_page_with_dos_or_old_mac_line_ends(eol: str) -> None:
    src = eol.join(["```", "[home](README.md)", "```", "[home](README.md)", ""])
    assert _twin(src) == eol.join(["```", "[home](README.md)", "```", "[home](index.md)", ""])


def test_check_names_a_missing_file_and_a_missing_id(tmp_path: Path) -> None:
    (tmp_path / "a.html").write_text('<h2 id="here">x</h2><a href="#here">ok</a>'
                                     '<a href="b.html#gone">x</a><img src="pic.png">'
                                     '<a href="https://example.org/">out</a>')
    (tmp_path / "b.html").write_text('<p id="there">y</p>')
    with pytest.raises(Invalid) as e:
        check(tmp_path)
    assert "a.html: b.html#gone (no id 'gone')" in str(e.value)
    assert "a.html: pic.png (no file)" in str(e.value)


def test_check_refuses_a_link_whose_case_differs_from_the_file(tmp_path: Path) -> None:
    (tmp_path / "a.html").write_text('<a href="Guide.html">x</a><img src="Pic.PNG">')
    (tmp_path / "guide.html").write_text("<p>y</p>")
    (tmp_path / "pic.png").write_bytes(b"\x89PNG")
    with pytest.raises(Invalid) as e:
        check(tmp_path)
    assert "a.html: Guide.html (no file)" in str(e.value)
    assert "a.html: Pic.PNG (no file)" in str(e.value)


@pytest.mark.parametrize("attr", ["poster", "srcset"])
def test_check_follows_a_poster_and_a_srcset_the_way_it_follows_a_src(tmp_path: Path,
                                                                      attr: str) -> None:
    (tmp_path / "a.html").write_text(f'<img {attr}="gone.png" src="clip.webp">')
    (tmp_path / "clip.webp").write_bytes(b"RIFF")
    with pytest.raises(Invalid, match=r"a.html: gone.png \(no file\)"):
        check(tmp_path)


def test_check_examining_nothing_is_invalid(tmp_path: Path) -> None:
    with pytest.raises(Invalid, match="no page"):
        check(tmp_path)
    (tmp_path / "a.html").write_text('<a href="https://example.org/">out</a>')
    with pytest.raises(Invalid, match="no internal link examined"):
        check(tmp_path)


def test_check_refuses_a_link_out_of_the_site(tmp_path: Path) -> None:
    (tmp_path / "a.html").write_text("<a href='../outside.html'>x</a><a href=\"/etc/hosts\">y</a>")
    (tmp_path.parent / "outside.html").write_text("")
    with pytest.raises(Invalid) as e:
        check(tmp_path)
    assert "a.html: ../outside.html (outside the site)" in str(e.value)
    assert "a.html: /etc/hosts (outside the site)" in str(e.value)


def test_the_not_found_page_links_from_the_site_root_so_it_works_at_any_address(
        repos: Path, tmp_path: Path) -> None:
    page = built(repos, tmp_path, "404.html")
    assert "<h1>Page not found</h1>" in page
    assert '<p class="lead">There is no page at this address.' in page
    assert 'href="/site.css"' in page and 'href="/index.html#install"' in page
    assert 'href="#content"' in page
    assert not re.search(r"""(?:href|src)="(?!/|#|https://)""", page)


def test_check_follows_the_not_found_page_s_links_from_the_site_root(tmp_path: Path) -> None:
    (tmp_path / "404.html").write_text('<a href="/a.html#here">ok</a><a href="/gone.html">x</a>'
                                       '<a href="/../up.html">y</a><a href="/#nope">w</a>')
    (tmp_path / "a.html").write_text('<p id="here"></p><a href="/404.html">z</a>')
    with pytest.raises(Invalid) as e:
        check(tmp_path)
    assert "404.html: /gone.html (no file)" in str(e.value)
    assert "404.html: /../up.html (outside the site)" in str(e.value)
    assert "404.html: /#nope (no file)" in str(e.value)
    assert "a.html: /404.html (outside the site)" in str(e.value)
    assert "/a.html#here" not in str(e.value)


def test_check_refuses_an_id_a_page_holds_twice(tmp_path: Path) -> None:
    (tmp_path / "a.html").write_text('<h2 id="pages">Pages</h2><nav id="pages"></nav>'
                                     '<a href="a.html#pages">x</a>')
    with pytest.raises(Invalid, match=r"a.html.*'pages'.*twice"):
        check(tmp_path)


# ---- search engines and measurement ---------------------------------------------------------

GA_ID = "G-TESTTEST12"


def test_every_page_names_its_own_address_and_the_not_found_page_stays_out_of_every_index(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    for page in ("index.html", "mame/index.html", "mame/reference/breakpoints/watch_add.html",
                 "mame/demos/gridlee/index.html", "privacy.html"):
        text = (site / page).read_text()
        want = "https://scryai.net/" if page == "index.html" else f"https://scryai.net/{page}"
        assert text.count('<link rel="canonical"') == 1, page
        assert f'<link rel="canonical" href="{want}">' in text, page
        assert f'<meta property="og:url" content="{want}">' in text, page
        assert "noindex" not in text, page
    missing = (site / "404.html").read_text()
    assert '<meta name="robots" content="noindex">' in missing
    assert "canonical" not in missing


def test_only_the_home_carries_the_structured_data(repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    home = (site / "index.html").read_text()
    found = re.search(r'<script type="application/ld\+json">(.*?)</script>', home)
    assert found
    data = json.loads(found[1])
    assert data["@type"] == "SoftwareApplication"
    assert data["url"] == "https://scryai.net/"
    assert data["description"] == build.TAGLINE
    assert "ld+json" not in (site / "mame/index.html").read_text()


def test_the_sitemap_lists_every_built_page_but_the_not_found_one(repos: Path,
                                                                  tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    listed = set(re.findall(r"<loc>(.*?)</loc>", (site / "sitemap.xml").read_text()))
    built_pages = {p.relative_to(site).as_posix() for p in site.rglob("*.html")} - {"404.html"}
    want = {"https://scryai.net/" if p == "index.html" else f"https://scryai.net/{p}"
            for p in built_pages}
    assert len(want) > 20
    assert listed == want


def test_robots_invites_the_ai_crawlers_by_name_and_points_at_the_sitemap(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    robots = (tmp_path / "site" / "robots.txt").read_text()
    for name in ("GPTBot", "OAI-SearchBot", "ClaudeBot", "PerplexityBot", "Google-Extended"):
        assert f"User-agent: {name}\nAllow: /\n" in robots
    assert "Disallow" not in robots
    assert robots.endswith("Sitemap: https://scryai.net/sitemap.xml\n")


def test_the_site_serves_the_indexnow_key_and_the_sitemap_does_not_list_it(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    key = seo.INDEXNOW_KEY
    assert re.fullmatch(r"[0-9a-f]{32}", key)
    assert (site / f"{key}.txt").read_text() == key
    assert key not in (site / "sitemap.xml").read_text()


def test_the_machine_s_property_id_never_reaches_a_build() -> None:
    assert "SCRY_GA4_ID" not in os.environ


def test_a_build_without_a_property_id_has_no_banner_and_no_tag(
        repos: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SCRY_GA4_ID", raising=False)
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    for page in ("index.html", "cookies.html", "mame/index.html", "404.html"):
        text = (site / page).read_text()
        assert 'id="consent"' not in text and "consent.js" not in text, page
    assert 'href="privacy.html"' in (site / "cookies.html").read_text()


def test_a_build_with_a_property_id_shows_the_banner_closed_and_loads_only_the_script_file(
        repos: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SCRY_GA4_ID", GA_ID)
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    page = (site / "mame/reference/breakpoints/watch_add.html").read_text()
    assert re.search(r'<section class="consent" id="consent"[^>]* hidden>', page)
    assert (f'<script defer src="../../../consent.js" data-ga="{GA_ID}" '
            'data-host="scryai.net">') in page
    assert page.count("Reject") == 1 and page.count(">Accept<") == 1
    assert "googletagmanager" not in page
    assert "googletagmanager" in (site / "consent.js").read_text()
    # the not-found page is served at any depth, so it reaches the script from the root
    assert 'src="/consent.js"' in (site / "404.html").read_text()


@pytest.mark.parametrize("value", ["UA-12345-1", "g-abc123def4", "G-", "G-ABC 123", "x"])
def test_a_property_id_that_is_not_one_is_invalid(
        repos: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("SCRY_GA4_ID", value)
    with pytest.raises(Invalid, match="SCRY_GA4_ID"):
        build.build(repos, tmp_path / "site")
    assert not (tmp_path / "site").exists()


def test_the_legal_pages_stay_at_the_gateway_and_link_each_other(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    assert 'href="./privacy.html">Privacy' in (site / "index.html").read_text()
    assert 'href="/privacy.html">Privacy' in (site / "404.html").read_text()
    assert 'href="privacy.html"' in (site / "cookies.html").read_text()
    assert 'href="cookies.html"' in (site / "privacy.html").read_text()
    # a server's pages link no legal page: the logo is the way back to them
    demo = (site / "mame/demos/gridlee/index.html").read_text()
    assert 'class="legal"' not in demo and "privacy.html" not in demo
    assert 'class="brand" href="../../../index.html"' in demo


# ---- the knowledge base ----------------------------------------------------------------------

BASE_OF = {"scry-mame": "mame", "scry-dosbox-x": "dosbox-x"}


@pytest.mark.parametrize("name", sorted(BASE_OF))
def test_a_base_that_serves_nothing_stops_the_build(repos: Path, tmp_path: Path,
                                                    name: str) -> None:
    set_base(repos, BASE_OF[name], entries=())
    with pytest.raises(Invalid, match=rf"{name}: its knowledge base serves no entry"):
        build.build(repos, tmp_path / "site")
    assert not (tmp_path / "site").exists()


def test_a_published_file_without_a_shared_dictionary_stops_the_build(
        repos: Path, tmp_path: Path) -> None:
    with closing(sqlite3.connect(published_file(repos))) as db, db:
        db.execute("delete from entry where package='scry_core'")
        db.execute("delete from package where name='scry_core'")
    with pytest.raises(Invalid, match=r"scry-mame: its knowledge base did not load.*scry_core"):
        build.build(repos, tmp_path / "site")


@pytest.mark.parametrize("name", sorted(BASE_OF))
def test_a_base_that_does_not_load_stops_the_build(repos: Path, tmp_path: Path,
                                                   name: str) -> None:
    for rel in base_module(BASE_OF[name]):
        if rel.endswith(("knowledge.py", "support.py")):
            track(repos / name, rel, "raise RuntimeError('the base is broken')\n")
    with pytest.raises(Invalid, match=rf"{name}: its knowledge base did not load.*broken"):
        build.build(repos, tmp_path / "site")


def test_the_knowledge_base_is_a_page_and_a_section_called_what_it_is(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    page = (site / "knowledge/index.html").read_text()
    home = (site / "index.html").read_text()
    assert "<h1>Knowledge base</h1>" in page
    assert '<h2>The knowledge base</h2>' in home
    assert 'href="knowledge/index.html">Knowledge base</a>' in home
    crumb = re.search(r'<p class="crumbs">(.*?)</p>', page)
    assert crumb and re.findall(r">([^<>/]+)<", crumb[1]) == ["SCRY", "Knowledge base"]
    for text in (page, home, (site / "reference/index.html").read_text()):
        assert "Names for numbers" not in text and "Numbers come with" not in text


def test_no_page_counts_the_base_or_says_what_it_holds_back(
        repos: Path, tmp_path: Path) -> None:
    set_base(repos, "dosbox-x", entries=(("call", "rbil61"),) * 7)
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    home = (site / "index.html").read_text()
    pages = home + (site / "knowledge/index.html").read_text() + (
        site / "reference/index.html").read_text()
    for gone in ("<b>7</b>", "entries for", ">7 entries<", ">11<"):
        assert gone not in pages, gone
    for phrase in ("held back", "held_back", "held-back", "until checked", "not complete",
                   "second reader"):
        assert phrase not in pages, phrase
    seen = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(
        r"<(style|script)\b.*?</\1>", "", pages, flags=re.S)))
    assert not re.search(r"\b11\b", seen)


def test_the_knowledge_switch_shows_one_real_entry_of_each_server(
        repos: Path, tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    section = home[home.index('<section id="knowledge">'):home.index('<section id="install"')]
    assert section.index("A name in a reply is explained") < section.index('class="kb-tabs"')
    assert (section.index('id="kb-tab-mame"') < section.index('id="kb-tab-dosbox-x"')
            < section.index('id="kb-panel-mame"'))
    assert 'aria-selected="true" aria-controls="kb-panel-mame"' in section
    assert 'id="kb-panel-dosbox-x" role="tabpanel"' in section and " hidden>" in section
    assert '<span class="tag mame">MAME</span>' in section
    assert '<span class="tag dos">DOSBox-X</span>' in section


def test_the_example_shows_the_entry_and_not_the_bookkeeping(repos: Path,
                                                             tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    section = home[home.index('<section id="knowledge">'):home.index('<section id="install"')]
    shown = section.split("<details")[0]
    assert "Reply, an excerpt" in shown and "3 of 4 rows" in shown
    assert "A reset returns synthesis to its initial state." in shown
    assert "entries_total" not in shown
    assert "entries_total" in section
    words = html.unescape(re.sub(r"<[^>]+>", "", section))
    assert "held_back" not in words and '"served"' not in words and "served" not in words.split()


def test_the_examples_three_source_rows_are_the_entrys_own(repos: Path,
                                                           tmp_path: Path) -> None:
    home = built(repos, tmp_path, "index.html")
    section = home[home.index('<section id="knowledge">'):home.index('<section id="install"')]
    for row in ("<dt>The documents say</dt>", "<dt>What MAME does</dt>",
                "<dt>What DOSBox-X does</dt>", "<dt>Where they differ</dt>"):
        assert row in section, row
    assert ("The ADPCM part is controlled by the registers $00 to $10. "
            '<a href="https://example.org/manual">the manual, lines 40</a>.') in section
    assert ("MAME clears its flags and leaves the buffer alone. "
            '<a href="https://example.org/mame/ymfm_adpcm.cpp#L44-L45">'
            "3rdparty/ymfm/src/ymfm_adpcm.cpp, lines 44-45</a>.") in section
    assert ("The document says: A reset returns synthesis to its initial state. "
            "MAME clears its flags and leaves the buffer alone.") in section


def test_the_mame_example_is_the_register_the_base_answers(repos: Path,
                                                           tmp_path: Path) -> None:
    """The MAME half of the switch shows an entry the published base serves, chosen the way the
    prototype chose it, and its whole reply is that entry's."""
    home = built(repos, tmp_path, "index.html")
    section = home[home.index('<section id="knowledge">'):home.index('<section id="install"')]
    assert ('<span class="c">knowledge_find</span>(kind=&quot;register&quot;, '
            'key=&quot;0x100&quot;, scope=&quot;ym2608&quot;)') in section
    assert "ADPCM-B control" in section
    start = section.index('<details class="whole">')
    whole = section[start:section.index("</details>", start)]
    assert "ym2608:register:0x100" in whole
    assert "&quot;kind&quot;" in whole and "&quot;register&quot;" in whole


def test_the_dosbox_x_example_is_the_call_the_base_answers(repos: Path,
                                                           tmp_path: Path) -> None:
    """The DOSBox-X half of the switch shows an entry the published base serves, with the same
    reply header and reading sentence as the MAME half, and its whole reply is that entry's."""
    home = built(repos, tmp_path, "index.html")
    section = home[home.index('<section id="knowledge">'):home.index('<section id="install"')]
    dos = section[section.index('id="kb-panel-dosbox-x"'):]
    assert ('<span class="c">knowledge_find</span>(kind=&quot;call&quot;, '
            'key=&quot;0x21/0x4C&quot;, scope=&quot;ibm-pc&quot;)') in dos
    assert ('<span class="tag">Ask</span><p>What does INT 21h with AH=4Ch do? '
            "What does the manual say it does, and where does DOSBox-X do something else?"
            "</p>") in dos
    assert "The terminate with code call is" not in dos
    assert "terminate with code" in dos
    assert "Reply, an excerpt <small>3 of 4 rows</small>" in dos
    assert ("up to the first row where DOSBox-X differs. The whole reply is below, all 4 rows "
            "with the line each cites.") in dos
    start = dos.index('<details class="whole">')
    whole = dos[start:dos.index("</details>", start)]
    assert "ibm-pc:call:0x21/0x4C" in whole
    assert "&quot;kind&quot;" in whole and "&quot;call&quot;" in whole


def test_the_mame_example_falls_back_to_a_register_of_a_chip_the_section_sells(
        repos: Path, tmp_path: Path) -> None:
    """When the base no longer holds the prototype's register, the section shows another one it
    holds where MAME differs, in a chip the section sells."""
    set_base(repos, "mame", entries=(("register", "ym2151"),))
    home = built(repos, tmp_path, "index.html")
    section = home[home.index('<section id="knowledge">'):home.index('<section id="install"')]
    assert "scope=&quot;ym2151&quot;" in section
    assert "scope=&quot;ym2608&quot;" not in section
    assert "Timer control" in section


def test_a_mame_base_with_no_register_where_mame_differs_stops_the_build(
        repos: Path, tmp_path: Path) -> None:
    set_base(repos, "mame", entries=(("call", "rbil61"),))
    with pytest.raises(Invalid, match=r"scry-mame: its knowledge base holds no register where "
                                      "MAME differs"):
        build.build(repos, tmp_path / "site")


def test_the_call_explains_the_arguments_it_writes(repos: Path, tmp_path: Path) -> None:
    """Beside the call, each argument it names is explained in a list of its own: a reader who
    does not know `kind` or `key` learns what the call asks with, not only what it asks."""
    page = built(repos, tmp_path, "knowledge/index.html")
    start = page.index('<ul class="args">')
    listed = page[start:page.index("</ul>", start)]
    for name in ("kind", "key", "scope"):
        assert f"<li><code>{name}</code> asks for " in listed, (
            f"the page never explains `{name}` in the short list")
    assert listed.count("<li>") == 3


def test_the_reading_sentence_is_short_and_the_arguments_stand_beside_it(
        repos: Path, tmp_path: Path) -> None:
    """The sentence that reads the reply is at most two sentences and 40 words, and the call's
    arguments are a short list beside it, each in its own item."""
    page = built(repos, tmp_path, "knowledge/index.html")
    notes = re.findall(r'<div class="read-note">(.*?)</div>', page, re.S)
    assert len(notes) == 2, "the knowledge page shows one reading note a server"
    for note in notes:
        reads = re.findall(r'<p class="reads">(.*?)</p>', note, re.S)
        assert len(reads) == 1
        assert paragraph_limits(f"<p>{reads[0]}</p>", sentences=2, para_words=40) == []
        listed = re.search(r'<ul class="args">(.*?)</ul>', note, re.S)
        assert listed and listed[1].count("<li>") == 3


def test_the_whole_reply_is_a_closed_details_nothing_of_it_cut(
        repos: Path, tmp_path: Path) -> None:
    page = built(repos, tmp_path, "knowledge/index.html")
    assert '<details class="whole" open' not in page
    start = page.index('<details class="whole">')
    whole = page[start:page.index("</details>", start)]
    assert "…" not in whole
    assert "ym2608:register:0x100" in whole
    assert "served" not in whole and "held_back" not in whole
    dos = page.index("</details>", start) + len("</details>")
    again = page.index('<details class="whole">', dos)
    assert "ibm-pc:call:0x21/0x4C" in page[again:page.index("</details>", again)]
    panes = re.findall(r'<div class="pane-h">Reply, an excerpt <small>.*?</small></div>'
                       r"<pre><code>(.*?)</code></pre>", page, re.S)
    assert len(panes) == 2
    for shown in panes:
        assert len(html.unescape(re.sub(r"<[^>]+>", "", shown)).splitlines()) <= 12


def test_the_page_says_how_its_entries_are_checked_and_what_a_number_without_one_stays(
        repos: Path, tmp_path: Path) -> None:
    page = built(repos, tmp_path, "knowledge/index.html")
    assert "checked against the source it cites" in page
    assert "a number the base has no entry for stays a number" in page


def test_a_server_citing_the_other_emulators_source_says_why(repos: Path,
                                                             tmp_path: Path) -> None:
    page = built(repos, tmp_path, "knowledge/index.html")
    mame, dosbox = page.split('<section><h2 id="dosbox-x">')[0], page.split(
        '<section><h2 id="dosbox-x">')[1]
    assert "the other server's source also implements, so they cite DOSBox-X's source" in mame
    assert "the other server's source also implements" not in dosbox
    assert "Ralf Brown&#x27;s Interrupt List</a>" in page and "release 61" not in page


def test_llms_txt_lists_the_knowledge_base_page_and_the_reference_links_its_section(
        repos: Path, tmp_path: Path) -> None:
    build.build(repos, tmp_path / "site")
    site = tmp_path / "site"
    assert "- [Knowledge base](knowledge/index.html): " in (site / "llms.txt").read_text()
    assert 'href="../mame/reference/index.html#knowledge-base"' in (
        site / "knowledge/index.html").read_text()


def test_a_server_without_the_tools_the_page_links_stops_the_build_with_a_message(
        repos: Path, tmp_path: Path) -> None:
    f = repos / "scry-mame/docs/reference/names.md"
    f.write_text(f.read_text().replace("knowledge_find", "knowledge_seek"))
    replace(repos / "scry-mame/REFERENCE.md", "knowledge_find", "knowledge_seek")
    with pytest.raises(Invalid, match="scry-mame"):
        build.build(repos, tmp_path / "site")


def test_a_base_that_prints_or_imports_what_the_checkouts_do_not_hold_stops_the_build(
        repos: Path, tmp_path: Path) -> None:
    track(repos / "scry-mame", "src/scry_mame/knowledge/support.py",
          "print('noise')\n" + base_module("mame")["src/scry_mame/knowledge/support.py"])  # type: ignore[operator]
    with pytest.raises(Invalid, match="scry-mame: its knowledge base .*answer"):
        build.build(repos, tmp_path / "site")
    track(repos / "scry-mame", "src/scry_mame/knowledge/support.py",
          "import pytest\n" + base_module("mame")["src/scry_mame/knowledge/support.py"])  # type: ignore[operator]
    with pytest.raises(Invalid, match="scry-mame: its knowledge base did not load.*pytest"):
        build.build(repos, tmp_path / "site")


def test_a_base_citing_an_emulator_with_a_pin_links_that_emulators_tree_at_the_pin(
        repos: Path, tmp_path: Path) -> None:
    set_base(repos, "dosbox-x", entries=(("call", "mame"),))
    page = built(repos, tmp_path, "knowledge/index.html")
    assert 'href="https://github.com/mamedev/mame/tree/mame0289"' in page


