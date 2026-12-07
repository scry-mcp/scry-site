"""What the design rules count, measured: contrast read out of the stylesheet, and the words a
page shows."""

from __future__ import annotations

import re
from pathlib import Path

# ---- contrast ------------------------------------------------------------------------------

#: Every text-on-ground pair the design system uses, and its WCAG floor: 4.5 for text, 3 for a
#: control's border and the focus ring. `fogpeak` and `grainpeak` are computed (see `tokens`).
PAIRS = [
    ("fg", ("bg", "grainpeak", "surface", "surface2", "fogpeak"), 4.5),
    ("muted", ("bg", "grainpeak", "surface", "surface2", "fogpeak"), 4.5),
    ("link", ("bg", "grainpeak", "surface", "surface2"), 4.5),
    ("red", ("bg", "grainpeak", "surface", "surface2", "fogpeak"), 4.5),
    ("onbtn", ("btn",), 4.5),
    ("bg", ("fg",), 4.5),
    ("screenlabel", ("screenbar", "bg"), 4.5),
    *((name, ("screen",), 4.5) for name in ("screenfg", "screendim", "screenkey", "screennum",
                                            "screencall", "screenok", "screenbad")),
    ("screenok", ("bg",), 4.5),
    ("onmame", ("mamebox",), 4.5), ("onmame2", ("mamebox",), 4.5),
    ("ondos", ("dos",), 4.5), ("ondos2", ("dos",), 4.5), ("dos", ("ondos",), 4.5),
    ("edge", ("bg", "surface", "fogpeak"), 3.0),
    ("focus", ("bg", "surface", "surface2", "fogpeak", "mamebox"), 3.0),
]


class Unreadable(Exception):
    """The stylesheet does not hold what the table is computed from."""


def _six(h: str) -> str:
    """`#abc` and `#aabbcc` as the six digits the profile's table writes."""
    h = h.lstrip("#").lower()
    return "#" + ("".join(c * 2 for c in h) if len(h) == 3 else h)


def _rgb(h: str) -> list[float]:
    h = _six(h).lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def _lum(c: list[float]) -> float:
    v = [x / 255 for x in c]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def ratio(a: str, b: str) -> float:
    la, lb = sorted((_lum(_rgb(a)), _lum(_rgb(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _over(top: list[float], alpha: float, under: list[float]) -> list[float]:
    return [u + (t - u) * alpha for t, u in zip(top, under, strict=True)]


def _number(css: str, pattern: str, what: str) -> float:
    m = re.search(pattern, css, re.S)
    if not m:
        raise Unreadable(f"{what} not found")
    return float(m[1])


def tokens(css: str) -> dict[str, str]:
    """The colour tokens of `:root`, with the two grounds the texture makes: the fog at its centre
    under a scan line and a grain at full strength, and black under a grain."""
    root = re.search(r":root\{(.*?)\}", css, re.S)
    found = re.findall(r"--([a-z0-9]+):(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))\b",
                       root[1] if root else "")
    t = {name: _six(value) for name, value in found}
    if not t:
        raise Unreadable("no colour token read from :root")
    fog = re.search(r"--fog:(\d+) (\d+) (\d+)", css)
    if not fog:
        raise Unreadable("the fog's colour not found")
    fog_a = _number(css, r"radial-gradient\(70% 75% at 22% 12%,rgb\(var\(--fog\) / (\d+)%\)",
                    "the fog's alpha") / 100
    line_a = _number(css, r"\.band::before\{.*?repeating-linear-gradient\(0deg,"
                          r"rgb\(255 255 255 / (\d+)%\)", "the scan line's alpha") / 100
    grain_a = _number(css, r"body::before\{[^}]*?opacity:(\.\d+)", "the grain's opacity") \
        * _number(css, r"0 0 0 (\.\d+) 0'/%3E", "the grain's alpha")
    white = [255.0] * 3
    black = [float(x) for x in _rgb(t["bg"])]
    peak = _over(white, grain_a, _over(white, line_a,
                                       _over([float(x) for x in fog.groups()], fog_a, black)))
    t["fogpeak"] = "#" + "".join(f"{round(x):02x}" for x in peak)
    t["grainpeak"] = "#" + "".join(f"{round(x):02x}" for x in _over(white, grain_a, black))
    return t


def contrast(css: str) -> list[tuple[str, str, float, float]]:
    """Every pair, `(text, ground, ratio, floor)`."""
    t = tokens(css)
    rows = []
    for fg, grounds, floor in PAIRS:
        for bg in grounds:
            if fg not in t or bg not in t:
                raise Unreadable(f"token {fg} or {bg} is not in the stylesheet")
            rows.append((fg, bg, ratio(t[fg], t[bg]), floor))
    return rows


# ---- motion --------------------------------------------------------------------------------

#: The attributes a page names a file in: a picture's `src`, a `srcset`'s comma-separated
#: candidates, each a URL and an optional descriptor, and a deferred clip's `data-src`.
_FILES = re.compile(r'\b(?:src|srcset|data-src)="([^"]+)"')


def motion(page: str, site: Path) -> list[tuple[str, int]]:
    """Every demo motion file the page names, in the page's order and once per reference: an
    animated WebP, or the clip beside its still. Each entry is the reference as the page writes
    it and the size of the file it serves; a page that names none is unreadable, never zero."""
    loaded = []
    for value in _FILES.findall(page):
        for candidate in value.split(","):
            ref = candidate.strip().split(" ")[0]
            if ref.endswith((".webp", ".webm")):
                loaded.append((ref, (site / ref).stat().st_size))
    if not loaded:
        raise Unreadable("the page names no demo motion file")
    return loaded


# ---- words ---------------------------------------------------------------------------------

_WORD = re.compile(r"[A-Za-z0-9][\w'./:\\$~=()\"-]*")


def words(text: str) -> int:
    return len(_WORD.findall(text))


#: A paragraph, and where one sentence ends and the next begins.
_PARA = re.compile(r"<p\b[^>]*>(.*?)</p>", re.S)
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def paragraph_limits(fragment: str, *, sentences: int = 3, para_words: int = 60,
                     sentence_words: int = 30) -> list[str]:
    """Every paragraph of `fragment`, and every sentence in one, that breaks the profile's
    countable limits. A fragment with no paragraph is unreadable, never clean."""
    found, seen = [], 0
    for body in _PARA.findall(fragment):
        text = " ".join(re.sub(r"<[^>]+>", " ", body).split())
        if not text:
            continue
        seen += 1
        said = [s.strip() for s in _SENTENCE.split(text) if s.strip()]
        if len(said) > sentences or words(text) > para_words:
            found.append(f"a paragraph has {len(said)} sentences and {words(text)} words: "
                         f"{text[:90]!r}")
        found += [f"a sentence has {words(s)} words, over {sentence_words}: {s!r}"
                  for s in said if words(s) > sentence_words]
    if not seen:
        raise Unreadable("no paragraph to measure")
    return found


def home_limits(page: str) -> list[str]:
    """Each countable limit of the home's first screen it breaks: the heading, and the lead that
    opens each section."""
    found = []
    parts = [(5, "the heading", re.findall(r"<h1>(.*?)</h1>", page, re.S)),
             (25, "a section's lead", re.findall(r'<p class="lead">(.*?)</p>', page, re.S))]
    for limit, what, found_html in parts:
        if not found_html:
            raise Unreadable(f"no {what} on the page")
        for fragment in found_html:
            text = " ".join(re.sub(r"<[^>]+>", " ", fragment).split())
            if words(text) > limit:
                found.append(f"{what} has {words(text)} words, over {limit}: {text!r}")
    return found
