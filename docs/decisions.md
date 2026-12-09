# Decisions

Why the site is the way it is, one decision a section. Each section is one decision, its reason,
and the date it was taken; the code and the checks are what keep it true.

## 2026-11-29: the page is built from the published file

The two servers serve one knowledge base, built once and published as a file both read. The
site opens that same file, by the path the build passes to a process with no site-packages on
its path, and narrows it to each server's packages.

A base loaded from a server's checkout answered for that checkout and not for what the server
serves, and the page could count entries its reader never gets. The published file also lets the
page's process stay without site-packages, and the test that compares an entry of the page with
the base is what notices if the two drift apart.

## 2026-11-28: the example is regenerated whole

`knowledge_find`'s example is the tool's "Try it" block, read out of the server's reference at
build time, never typed into this repository. The servers write their reference pages, examples
included, from a real run.

The page does not emit the reply unchanged: the visible pane holds the entry's name and a couple
of its rows, a long value cut with an ellipsis, and the whole reply follows in a closed
`<details>`. A hand-written excerpt drifts: the reply's fields are the server's to change, and an
example carried here would keep answering the question it used to. Regenerating it makes the page
quote the server, and a build that finds the example is not one named entry stops instead of
drawing something else.

## 2026-11-28: a knowledge reply is never truncated

The whole reply goes on the page as the server answered it. No text of the base is cut, and the
only thing dropped is the pair of fields that count what the base holds (`served`, `held_back`)
together with the reading sentence that only counts them, because a public page says what the
base answers and not how it is being filled.

A reader who opens the reply sees rows, cites and the emulator's verdicts. Cutting them would
hide exactly what the entry is for, and a page that says it holds the whole reply must hold it.

## 2026-11-28: a family is named for what it holds

The family that looks a name up and the one that asks the base what a number is were once named
after the effect, `Names`, which left the reader to work out what each held. They are now named
for what each one holds.

The site reads the family names from each server's `REFERENCE.md` index and never writes one of
its own, so these names, and any later rename, reach the pages without a change here.

## 2026-11-28: the families both servers share come first

Both servers list the families they have in common first, in the same order, and each server's
own afterwards. The site keeps the order each `REFERENCE.md` index gives.

A reader who has learned where the shared families sit meets them in the same place on the
other server, and the families that only one emulator has do not come between them.

## 2026-11-28: a reply longer than the pane goes whole in a closed `<details>`

An example's reply is drawn in a pane, which every visible code block of the site limits. When
the reply is longer, the pane keeps an excerpt of a few lines and the whole reply follows under a
`<details>` closed on arrival.

The pane is the shape of the reply; the `<details>` is the reply. A reader who only wants to see
what comes back reads the pane, and one who wants a particular row opens the whole and finds it
there. The pane carries how many fields it shows of how many the reply has, so the two are never
mistaken for each other.

## 2026-12-05: the home's controls never move, and no count of demos shapes its layout

The carousel is as tall as its tallest slide and its controls are one row under it. A stage that
followed each slide's height moved the controls under the reader's pointer. There is no pause
button: the pointer and the focus hold the carousel, and a demo the reader picks stays.

Each server's demos are one shelf that scrolls, so no number of demos leaves one alone on a line.
The page says what the tools do before it shows the demos, because the hero already moves.

A demo's motion has no weight limit: one made the pictures smaller than they can be read.

## 2026-12-05: a demo's page tells what was done, and running text is larger

A demo's page was its README: the ROM, the command to run it, every call with its reply and a
table of tools. A person could not read it. The page now holds the title, the clip with what was
asked and its moments, the story of what SCRY did beside where to try it, and more demos. The
rest stays in the README, where somebody running the demo is. The line under the clip with its
name and length is gone.

The story and the sentence that says where to try are written in each server's README, so the
words about a server stay the server's.

Running text is larger on every page and has one measure, set once in `site.css`: the columns
alone let a line run too long to read at that size.

## 2026-12-05: a demo's page opens its clip's sound

The sound was only on the home, so whoever came to watch one demo found it silent. A demo with a
video plays it muted on its page, with the same control as the carousel. It starts muted because
a browser starts a clip by itself only that way.

## 2026-12-06: the demos' pages are written in the site

Every demo page was read from its server's README: its request, its moments and their times,
its story and its try-it sentence, the carousel's two rows, and the sentence its card carries.
That tied each server's demo READMEs to a format the site refused to build without, and a change
to a demo travelled through two repositories.

Each demo is now a folder in `scry_site/content/demos/<server>/<name>/`: its `demo.json` and its
media, with the order of a server's demos in that server's `index.json`. The site reads no demo
README. A change to a demo is a change here.

The media split follows from it. A server keeps its demos as recordings, the uncompressed
originals included; the site keeps the web version of each, copied once when a demo is recorded.
The servers' own demo READMEs and what their runs write into them are cleaned in a later step,
because their tests still hold them.

This replaces the 2026-12-05 sentence that put a demo's story and try-it sentence in each
server's README: they are now fields of its `demo.json`.

A demo's markdown twin, which a model reads, is now written from the same fields as the page, so
it no longer carries the README's instructions for running the demo.

## 2026-12-07: text takes the width of its block, and the sound switch is one for all demos

The one measure for running text (2026-12-05) left a gap on the right of every page that has a
text column: paragraphs ended well before the panes, rules and tables beside them, and a page
read as lopsided. The measure is gone from the stylesheet, and text ends where its block does.
A table whose last column lists tools also keeps a share for its middle column, which otherwise
shrank to a sliver.

The carousel's sound control was disabled on a slide with no video, so a reader who turned the
sound on could not change it there. It is now one switch for every demo: it stays enabled, shows
the reader's choice, and the choice is heard on the next clip with sound.

## 2026-12-07: the web side is checked like the Python, in one script

The stylesheet had grown by patches, with rules that only undid other rules and notes about rules
that were gone, and nothing looked: the pipeline checked the Python alone. Stylelint, ESLint and
html-validate now run from `.githooks/check` together with ruff and mypy, with zero warnings. The
pre-commit hook, the CI and the publish workflow run that one script, so a fault is caught before
it is committed and again before it is served. The tools are
development dependencies; the site keeps no build step.

The stylesheet is ordered by kind of page under a table of contents, and the site has one layout
rule: text takes the width of its block.

The project moved to the latest stable Python: it is built only here, so no older floor served
anyone.

## 2026-12-08: the home has no section and the bar no buttons for the two servers

The section held one card a server, and what a card offered (the install, the demos, the
reference, the knowledge base) already has its own place. The hero's second button, which led
there, went with it, and so did the build's demand for a bold opening sentence in a server's
README, which only the cards showed.

The bar's two server buttons confused more than they helped, beside five links that name what a
reader is after. No page outside a server's site now links its front page; how to offer it again
is not decided.

The bar's links sit at its right, each as wide as its word: equal cells spread across the width
read as a table, not as a menu.

## 2026-12-08: two feet, one for reading and one for the rest

A page somebody reads to the end of closes with one quiet line, the repositories and the credits:
a reference entry, a document or the knowledge base. Keys and logos there compete with the text,
and the bar with the same five links stays on screen anyway. The reference index counts as reading
although it has no side list, because a reader there is looking for a tool. A server's front page
is a document too, but it is the door to that server's site, so it does not.

The other pages keep the key bar and carry both logos, SCRY's and MS-DOS Club's. On a narrow screen
the five keys are one row with each `F` over its word: wrapped rows left one key alone on the last.

The sentence naming the repositories became one that says what SCRY does, because "and the package
it uses" told a visitor nothing.

## 2026-12-08: a demos index per server, one way on from a demo, and the same five links

"Demos" led to a heading of a server's front page, or from the home to one demo. Each server now
has an index of its own demos, and every "Demos" of its pages leads there. A demo's page ends in
one link to the next demo, round to the first: a row of every name read as a second carousel.

The bar and the key bar offer the same five, in one order on every page that shows them, so a
reader learns them once. On a server's pages each leads to that server's own.

## 2026-12-08: a source's link lands on its lines

A cite named its lines and linked the top of the file. The link now comes from the base's own
answer for the row, which is the one place that knows where each kind of source opens and at which
lines; the site keeps no rule of its own for it.
