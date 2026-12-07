"""The budgets the public-face profile promises, measured from the files they bind: the bytes of
the page template's inline script, the contrast table the profile says is computed from
`site.css`, and the count of demo motion a page's own references make."""

from __future__ import annotations

import re
from importlib import resources
from pathlib import Path

import pytest
from look import Unreadable, contrast, motion, tokens

ROOT = Path(__file__).resolve().parent.parent
PROFILE = ROOT / ".claude" / "rules" / "public-face.md"
#: The profile: one inline script of at most 2.5 KiB.
INLINE_BUDGET = 2560

#: ``| `text` #hex | `on` #hex | ratio | floor |``, the form every row of the profile's table has.
_ROW = re.compile(r"^\| `([a-z0-9]+)` (#[0-9a-f]{6}) \| `([a-z0-9]+)` (#[0-9a-f]{6}) "
                  r"\| ([0-9.]+) \| ([0-9.]+) \|$", re.M)


def site_css() -> str:
    return resources.files("scry_site").joinpath("static", "site.css").read_text(encoding="utf-8")


def inline_scripts(html: str) -> list[str]:
    """The body of every `<script>` block the page template holds, a `src` one excluded."""
    return [body for body in re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, re.S)
            if body.strip()]


def profile_table() -> list[tuple[str, str, str, str, str, str]]:
    """Every row of the profile's contrast table: text, its colour, its ground, the ground's
    colour, the ratio and the floor."""
    rows = _ROW.findall(PROFILE.read_text(encoding="utf-8"))
    if not rows:
        raise Unreadable(f"no contrast row in {PROFILE}")
    return rows


def test_the_inline_script_stays_inside_the_profiles_budget() -> None:
    page = resources.files("scry_site").joinpath("templates", "page.html")
    blocks = inline_scripts(page.read_text(encoding="utf-8"))
    assert blocks, "the page template holds no inline script to measure"
    total = sum(len(block.encode()) for block in blocks)
    assert total <= INLINE_BUDGET, (
        f"{total} bytes of inline script, over the profile's {INLINE_BUDGET}")


def test_the_profiles_contrast_table_is_what_site_css_computes() -> None:
    css = resources.files("scry_site").joinpath("static", "site.css").read_text(encoding="utf-8")
    values, computed = tokens(css), contrast(css)
    table = {(text, ground): (text_hex, ground_hex, ratio, floor)
             for text, text_hex, ground, ground_hex, ratio, floor in profile_table()}
    assert len(table) == len(computed), (
        f"the profile's table has {len(table)} pairs and site.css computes {len(computed)}")
    assert set(table) == {(fg, bg) for fg, bg, _, _ in computed}, (
        "the profile's table and site.css pair different texts and grounds: "
        f"only in the table {sorted(set(table) - {(fg, bg) for fg, bg, _, _ in computed})}, "
        f"only in site.css {sorted({(fg, bg) for fg, bg, _, _ in computed} - set(table))}")
    for fg, bg, value, want in computed:
        text_hex, ground_hex, ratio, floor = table[(fg, bg)]
        where = f"the row `{fg}` on `{bg}`"
        assert text_hex == values[fg], f"{where}: the table says {text_hex} for {fg}"
        assert ground_hex == values[bg], f"{where}: the table says {ground_hex} for {bg}"
        assert ratio == f"{value:.2f}", (
            f"{where}: site.css computes {value:.2f}, the table says {ratio}")
        assert float(floor) == want, f"{where}: the table's floor is {floor}, not {want:g}"


def test_the_motion_count_reads_the_page_and_counts_a_reference_every_time(
        tmp_path: Path) -> None:
    """The count follows the page, not a list: the same file written twice is fetched twice, a
    deferred clip counts, and a page that names no motion is unreadable, never zero."""
    (tmp_path / "a.webp").write_bytes(b"a" * 10)
    (tmp_path / "b.webp").write_bytes(b"b" * 3)
    (tmp_path / "c.webm").write_bytes(b"c" * 5)
    page = ('<img src="a.webp"><ul><li><img src="a.webp"></li>'
            '<li><picture><source srcset="b.webp 1x"><img src="a.webp"></picture></li>'
            '<li><video data-src="c.webm"></video></li></ul>')
    assert motion(page, tmp_path) == [("a.webp", 10), ("a.webp", 10), ("b.webp", 3),
                                      ("a.webp", 10), ("c.webm", 5)]
    with pytest.raises(Unreadable, match="names no demo motion"):
        motion('<img src="screen.png">', tmp_path)
