---
paths:
  - "README.md"
  - "scry_site/templates/**"
  - "scry_site/static/**"
  - "scry_site/build.py"
  - "scry_site/render.py"
  - "scry_site/analytics.py"
  - "scry_site/seo.py"
  - "scry_site/knowledge.py"
  - "scry_site/home.py"
  - "scry_site/demos.py"
  - "scry_site/content.py"
  - "scry_site/content/**"
  - "scry_site/reference.py"
  - "scry_site/example.py"
  - "scry_site/sources.py"
  - "stylelint.config.mjs"
  - "eslint.config.mjs"
  - ".htmlvalidate.mjs"
  - ".githooks/**"
---

> **This is the public-face profile of this repository.** It loads when one of the files below is
> opened, and it says who each page of the site is written for, how much it may say, and how it
> looks. It is reference, not a task list.

## The layers of the public face

| layer | where it is made | audience | character |
|---|---|---|---|
| home | `scry_site/templates/landing.html`, its words written there and its sections filled by `scry_site/build.py` and `scry_site/home.py` | a stranger deciding in a minute whether SCRY is worth installing | one screen says what SCRY does for them, with the carousel of the demos moving and one real question answered by each; then what it can do, the demos, the knowledge base and the install per client |
| command page | generated, one page per tool, from the servers' reference | somebody using a server who wants one tool: what to ask, what to send, what comes back | the example first, the contract after; read on a phone |
| family page and reference index | generated from each server's `REFERENCE.md` and `docs/reference/*.md` | somebody looking for the tool that does a thing | a list: each tool's name and its one sentence, linked |
| demo page | written in `scry_site/content/demos/<server>/<name>/demo.json` | somebody who wants to watch one investigation and know what the server did in it | the title, the moving picture, what was asked and its moments, the story beside where to try it, and at its foot the way on to its server's next demo |
| demos index | `scry_site/demos.py` and `scry_site/build.py`, one per server | somebody choosing a demo to watch | its server's demos only: each a moving picture, a name and one sentence |
| knowledge base page | `scry_site/knowledge.py`, its column texts included | a reader who wants to know what a number in a reply is, and where it was read | one half per server: what its base names, what each entry is checked against, one entry asked of it with its call explained, and where to read on; a count is the base's own, never typed |
| document page | generated from every other public markdown (front doors, contributing, scry-core's docs) | that document's own reader | the document as written, in the site's type |
| privacy and cookies pages | `scry_site/analytics.py` | a visitor deciding whether to accept measurement | who runs the site, what is collected and the cookies it sets, how to change the choice; each at most one screen, in plain words |
| consent banner | `scry_site/analytics.py`, `scry_site/static/consent.js` | a first-time visitor on any page | one short notice above the bar with two buttons of equal weight, Reject and Accept; shown only on a build that has a property id and only until a choice stands |
| repository front door | `README.md` | somebody changing the site | practical and short: the commands, what each proves |

Language: English, every layer. This line is the declaration.

## What is public and what is not

- Public: the built site and this repository's `README.md`.
- Every word the site shows about a server is read out of that server's repository at build
  time; what its knowledge base serves is read out of the published `scry-kb-data` file.
  Written here are the home's own words and section headings, the navigation labels, the
  page titles, the knowledge base page's title, lead and introduction, the family page's tool
  count, the reference index's lead, the foot's sentence, the 404 body, the privacy and cookies pages in full, and
  each demo's page (`scry_site/content/demos/`).
  A finding about any other generated text is a finding about the repository it came from,
  fixed there.

## Countable limits

| layer | limit |
|---|---|
| home | at most 80 words between the top of the page and the install block, the kicker and the active slide's two blocks included |
| home | hero: the logo, one heading of at most 5 words, one paragraph of at most 40 words, one button |
| home | hero: the carousel, one slide a demo: its clip, its name and its server, and the two blocks `You ask` and `SCRY`; the demo's moments and its call stay on its own page |
| home | every section opens with its number, its title and one lead of at most 25 words |
| home | install: three numbered steps; one emulator switch and one client strip; one block showing per step |
| home | "What it can do": at most 6 cards, each a heading of at most 12 words, the tools, and one sentence of at most 20 words |
| home | demos: each a moving picture, a name and one sentence of at most 20 words |
| every page | a paragraph is at most 3 sentences and 60 words; a sentence at most 30 words |
| every page | a table has at most 3 columns and 12 rows; wider data is a definition list |
| every page | a visible code block has at most 12 lines; longer output sits in a closed `<details>` |
| every page | no horizontal scroll at 390 px: `document.documentElement.scrollWidth` equals the viewport |
| every page | no text under 13 px; running text 17 px or more on a phone and 18 px from 960 px |
| knowledge base page | a server's half: what its base names and what it is checked against; one example of one entry, its visible pane holding the name and at most two rows, the whole entry under a closed `<details>` |

## The home's hero

- The hero holds the carousel: one demo a slide, in the order `home.CAROUSEL` names. A slide is
  the demo's clip in its tube, its name with its server's tag, and the two blocks `You ask` and
  `SCRY`, copied from the demo's `ask` and `scry` fields. A demo's moments and its call belong to
  its own page.
- The sound control on the carousel is one switch for every demo: it stays enabled on a slide
  with no video, shows the reader's choice, and that choice is heard on the next clip with
  sound. It is off only under reduced motion or Save-Data.
- A slide stays for exactly its clip's length: the video's own duration, or the animated WebP's
  total of frames. When that ends the carousel moves on, and from the last slide it goes back to
  the first.
- Under the slides, one row: an arrow, every demo's name as a tab, an arrow. The tabs scroll
  inside the row, and the active one is lit and kept in view.
- The carousel is as tall as its tallest slide, so the row never moves.
- A pointer on the carousel, the focus inside it or a reduced-motion setting holds it where it
  is, a demo picked by the reader stays, and the clock stops while no part of it is in view.
- "The machine" is the emulated one, in the heading and everywhere else. The reply is SCRY's,
  and MAME and DOSBox-X are "the two emulators", never "machines".

## A command page: its fields and their order

1. The emulator and the family, as two tags. Beside the page (closed above it on a phone) the
   family's tools, headed by one sentence saying in plain words what the family holds.
2. The tool's name, in mono.
3. What it does for a person: one sentence, at most 25 words.
4. The signature, in muted mono, on its own line.
5. **Try it**: where it can be tried (a demo the reader can get, and the state it is in), then the
   example in the one shape below.
6. A table of modes or methods, where the tool has a `mode` or a `method`.
7. **Arguments**: a definition list in the signature's order: name, type, `required` or the
   default, one sentence.
8. **What comes back**: the fields a reader acts on, at most 6, each with one sentence; every
   field's name behind a closed `<details>`.
9. **What it refuses**: a list, one refusal a line, its code in mono.
10. **Why it works this way**: at most 3 paragraphs showing; more behind a closed `<details>`.
11. **Related tools**: the family's other tools and the ones its example calls, as links.
12. **Built on**: one generated sentence naming what the tool uses from the emulator, and
    whether the emulator ships it or this project's build adds it.

The page never shows a heading in code type on a tinted box, and never a value in the accent
colour with a glow.

## An example: its shape

One shape on every page that shows a call: the home and a command page.

1. **Ask**: what a person would type to their client, at most 25 words, one request, with a
   copy button: it is what a reader pastes into their client.
2. **Call**: the call as written, `tool(argument=value)`, at most 3 lines, in a pane headed `CALL`.
   A call and its reply are one block, the reply hanging under its call; a second call is
   introduced by one line saying what happened in between.
3. **Reply**: an excerpt of the real reply in a pane headed `REPLY`, at most 12 lines, with
   "N of M fields" in the pane's header.
4. How to read that reply: a reading sentence of at most 2 sentences and 40 words, which say in
   plain words any name of ours the excerpt shows (*Vocabulary*), and the call's arguments
   beside it, a short list of their own, one item for each argument it names.
5. The whole reply behind a closed `<details>`.

A reply is copied from a run (the tool's "Try it" block on the server's reference page), never
typed. An example has at most two calls.

## The story of a demo

A demo's page shows its title, its clip and moments, "You ask", this story and the sentence that
says where to try it: the `story`, `ask` and `try_it` fields of its `demo.json`. The story is
hand-written.

- It opens with what a person would see done, then how the server followed it inside, and says
  what the demo is for. It shows what the server can do: look into the running program, then act.
- Short paragraphs, the things done in bold, each tool linked to its entry in the reference.
- Plain and spoken: no hook, no opener, no announcement, no stock phrase, and nothing about how
  the clip was made.
- It keeps to what is seen being done, and each claim names the tool that really did it.
- A function of the server is named by its own name; a variable of the program is told by what
  it means. A change that was asked for is said in so many words.
- A game made for the demo says so plainly.
- A new recording means reading the story and "You ask" again against the new clip.

## Demo motion

- A demo is shown moving wherever it appears: its animated WebP (`loop.webp`), never a still
  alone. The still (`screen.png`) is what a reader who asks for reduced motion gets, through
  `<picture><source media="(prefers-reduced-motion: reduce)" srcset="screen.png">`.
- The file is the demo's own, made and limited by its server's profile. The site copies it and
  never re-encodes it.
- It is drawn inside the CRT frame, filling a 4:3 tube, with `image-rendering: pixelated`,
  `width` and `height` set, and `loading="lazy"` below the first screen.
- Where a program leaves the foot of its screen black, the page may cut the tube to the picture.
  The file stays whole.
- A demo's page holds, in this order: the title; the clip, with `You ask` and the moments; then
  `What SCRY did` and `Try it yourself`, each from the demo's `story` and `try_it` fields and
  each absent when the field is empty; then the way on to the server's next demo. It shows no way to run the demo, no
  calls and no transcript: those stay with the server's recording.
- A demo with a video (`loop.webm`) shows it on its page in the picture's place, muted and
  looping, with the carousel's sound control on its top corner; the moments follow the video's
  clock. A demo with no video shows no control. Under reduced motion or Save-Data, and without
  scripts, the page keeps the picture and shows no control.
- Under a demo page's picture, the moments are listed, numbered, and the page lights each one
  while it plays. The builder reads the frames' durations out of the file and writes one pair of
  keyframes a moment; the page's script starts the picture again from its first frame and the
  keyframes with it, on load and whenever the tab comes back. Without the script, or under
  reduced motion, every moment reads plain and none is lit.

## The design system

The site is SCRY's own poster: a black ground, its red logo lit like a neon sign, and the texture
of a rented tape played on a tube. It has one colour scheme, dark, and no light one. The mood is
the horror and adventure films of the 1980s and the title cards that revive them, made with type,
colour, light and texture only. **No film's or series' logo, title lettering, typeface, name or
picture is used. No logo, icon, interface screenshot or font of MAME or DOSBox-X is used either,
and each of those two names appears as text.**

### Colour

Tokens, as `site.css` declares them in `:root`.

| token | value | use |
|---|---|---|
| `--bg` | `#000000` | the page, the top bar, a control at rest |
| `--surface` | `#0e0e10` | cards, example frames |
| `--surface2` | `#1a1a1e` | inline code, the current item, a key-bar label |
| `--line` | `#2a2a30` | rules and frames, decoration only |
| `--edge` | `#77777f` | the border of a control |
| `--fg` | `#ece8e1` | text: a warm white, never `#ffffff` for running text |
| `--muted` | `#a9a59d` | secondary text |
| `--link` | `#ffb0a8` | links, underlined in `--red` |
| `--red` | `#ff4a40` | titles in the display face, `required`, a refusal, numerals |
| `--blood` | `#c1121f` | light and rules: the bar's line, a pane's lamp, a card's top rule. Never text |
| `--btn` / `--onbtn` | `#c8161d` / `#ffffff` | the primary button, the chosen tab, the `Ask` tag |
| `--focus` | `#55ffff` | the focus ring, 2 px |
| `--screen`, `--screenbar` | `#08080a`, `#17171a` | a pane's background, its title strip |
| `--screenlabel`, `--screenfg`, `--screendim` | `#c9c5bd`, `#ece8e1`, `#9a968e` | a pane's label, its text, its quiet text |
| `--screenkey`, `--screennum`, `--screencall` | `#55ffff`, `#ffff55`, `#ff5555` | a JSON key, a number, a tool's name in a call |
| `--screenok`, `--screenbad` | `#55ff55`, `#ff5555` | `ok` and the shell prompt, `INVALID` |
| `--mamebox`, `--onmame` | `#12182a`, `#ffffff` | the MAME tag |
| `--dos`, `--ondos` | `#000000`, `#aaaaaa` | the DOSBox-X tag |
| `--glow`, `--fog` | `255 45 40`, `193 18 31` | the colour of every glow and of the hero's fog, as `rgb(var(--x) / n%)` parts |

A pane's five syntax colours are the bright half of the CGA and VGA text palette.

Every text-on-background pair, with its WCAG contrast ratio. Text needs 4.5 or more, a control's
border and the focus ring 3 or more. `fogpeak` is the lightest ground the hero's text can meet:
the fog at its centre with a scan line and a grain of the film over it. `grainpeak` is black
under a grain at full strength. The table is computed from `site.css`, and a pair added to the
site is added here with its ratio.

| text | on | ratio | floor |
|---|---|---|---|
| `fg` #ece8e1 | `bg` #000000 | 17.20 | 4.5 |
| `fg` #ece8e1 | `grainpeak` #0c0c0c | 16.02 | 4.5 |
| `fg` #ece8e1 | `surface` #0e0e10 | 15.79 | 4.5 |
| `fg` #ece8e1 | `surface2` #1a1a1e | 14.21 | 4.5 |
| `fg` #ece8e1 | `fogpeak` #42181b | 12.48 | 4.5 |
| `muted` #a9a59d | `bg` #000000 | 8.56 | 4.5 |
| `muted` #a9a59d | `grainpeak` #0c0c0c | 7.97 | 4.5 |
| `muted` #a9a59d | `surface` #0e0e10 | 7.86 | 4.5 |
| `muted` #a9a59d | `surface2` #1a1a1e | 7.07 | 4.5 |
| `muted` #a9a59d | `fogpeak` #42181b | 6.21 | 4.5 |
| `link` #ffb0a8 | `bg` #000000 | 12.03 | 4.5 |
| `link` #ffb0a8 | `grainpeak` #0c0c0c | 11.20 | 4.5 |
| `link` #ffb0a8 | `surface` #0e0e10 | 11.04 | 4.5 |
| `link` #ffb0a8 | `surface2` #1a1a1e | 9.94 | 4.5 |
| `red` #ff4a40 | `bg` #000000 | 6.31 | 4.5 |
| `red` #ff4a40 | `grainpeak` #0c0c0c | 5.87 | 4.5 |
| `red` #ff4a40 | `surface` #0e0e10 | 5.79 | 4.5 |
| `red` #ff4a40 | `surface2` #1a1a1e | 5.21 | 4.5 |
| `red` #ff4a40 | `fogpeak` #42181b | 4.58 | 4.5 |
| `onbtn` #ffffff | `btn` #c8161d | 5.85 | 4.5 |
| `bg` #000000 | `fg` #ece8e1 | 17.20 | 4.5 |
| `screenlabel` #c9c5bd | `screenbar` #17171a | 10.40 | 4.5 |
| `screenlabel` #c9c5bd | `bg` #000000 | 12.20 | 4.5 |
| `screenfg` #ece8e1 | `screen` #08080a | 16.39 | 4.5 |
| `screendim` #9a968e | `screen` #08080a | 6.79 | 4.5 |
| `screenkey` #55ffff | `screen` #08080a | 16.33 | 4.5 |
| `screennum` #ffff55 | `screen` #08080a | 18.76 | 4.5 |
| `screencall` #ff5555 | `screen` #08080a | 6.37 | 4.5 |
| `screenok` #55ff55 | `screen` #08080a | 15.08 | 4.5 |
| `screenbad` #ff5555 | `screen` #08080a | 6.37 | 4.5 |
| `screenok` #55ff55 | `bg` #000000 | 15.82 | 4.5 |
| `onmame` #ffffff | `mamebox` #12182a | 17.65 | 4.5 |
| `ondos` #aaaaaa | `dos` #000000 | 9.04 | 4.5 |
| `edge` #77777f | `bg` #000000 | 4.73 | 3.0 |
| `edge` #77777f | `surface` #0e0e10 | 4.34 | 3.0 |
| `edge` #77777f | `fogpeak` #42181b | 3.43 | 3.0 |
| `focus` #55ffff | `bg` #000000 | 17.13 | 3.0 |
| `focus` #55ffff | `surface` #0e0e10 | 15.73 | 3.0 |
| `focus` #55ffff | `surface2` #1a1a1e | 14.16 | 3.0 |
| `focus` #55ffff | `fogpeak` #42181b | 12.43 | 3.0 |

Never: text in `--blood` or `--line`; red for running text; a white brighter than `--fg` for a
paragraph; a second accent colour on the page outside a pane and the two emulators' tags.

### Type

Four faces, served with the site under the SIL Open Font License (`scry_site/static/fonts/`, each
licence file beside its font). No font, style or picture is requested from another host. The one
script that is is Google Analytics' tag, from `googletagmanager.com`, which `consent.js` loads
only after the visitor accepts, only on the production host, and never on a build with no
property id.

Fraunces is the display face. It is an old-style soft serif drawn after Windsor, Souvenir and the
Cooper faces, the family of the paperback covers and title cards of the period. Set in capitals
and spaced wide, it carries the mood without copying any title's lettering. It is set with `SOFT`
0 and `WONK` 0, as one variable file cut to the Latin range.

| role | face | phone (390 px) | desktop (1440 px) |
|---|---|---|---|
| the home's heading | Fraunces 800, capitals, spaced 0.05 em | 36 px | 64 px |
| the home's section titles | Fraunces 700, capitals, spaced 0.1 em | 25 px | 32 px |
| numerals, the tape's lines | VT323 | 22 to 32 px | 22 to 32 px |
| a picture's moments | IBM Plex Sans 400 beside a VT323 numeral | 15 to 16 px | 16 to 17 px |
| page title (`h1`) | IBM Plex Sans 700 | 28 px | 40 px |
| a tool's name | IBM Plex Mono 600 | 28 px | 40 px |
| section (`h2`) | IBM Plex Sans 700 | 22 px | 26 px |
| subsection (`h3`) | IBM Plex Sans 700 | 19 px | 21 px |
| lead, the sentence under a title | IBM Plex Sans 400 | 19 px | 21 px |
| running text | IBM Plex Sans 400 | 17 px | 18 px |
| secondary text, captions | IBM Plex Sans 400 | 15 px | 15 px |
| code in a pane | IBM Plex Mono 400 | 14 px | 15 px |
| labels in capitals (tags, pane headers, the bar) | IBM Plex Mono 600 | 13 px | 13 to 14 px |

- Line height 1.6 for running text, 1.55 in a pane, 1.2 for headings, 1.04 for the display face.
  Running text takes the width of the block that holds it: the site sets no measure of its
  own, so a paragraph ends where the panes, rules and tables beside it do.
- Fraunces is for the home's heading and its section titles only: never a sentence, a tool's
  name, a page title of a document or a control.
- VT323 is never under 22 px and never a sentence.
- Inline code is 0.9 em and never under 14 px, on `--surface2`, with no border.

### Light and texture

Each effect is light behind or around the content. None lies over running text, code, a tool's
name or a value.

| effect | where | made of | limit |
|---|---|---|---|
| glow | the logo in the hero, the home's heading and section titles, the primary button, the bar's line, a pane's lamp | `text-shadow`, `box-shadow` or `drop-shadow` in `--glow` | never on a paragraph, a list, a table, a pane's text or a command page's title |
| fog | behind the hero | one radial gradient of `--fog`, fading out downwards | alpha 0.26 at most, so `--red` on `fogpeak` stays at 4.5 |
| scan lines | behind the hero; over a demo's picture | a 1 px line every 4 px at 3% white; every 3 px at 20% black on a picture | never over text |
| grain | the whole page, under everything | one still tile of noise, fixed, at 7% | under the content, never animated |
| colour fringe | the home's heading | a 1 px cyan and a 1 px red shadow | that heading only |
| tape band | the hero's picture and a demo page's | a pale band crossing the tube in 8 s | one per page |
| flicker | the logo in the hero | two dips, to 86% and to 90% of its light, in 9 s | under WCAG 2.3.1: fewer than three flashes a second, a small area, a small change |
| vignette | a demo's picture | a radial gradient darkening the tube's corners | on the picture only |
| moments lit | under a demo page's picture | the sentence on screen in `--fg` and its numeral in `--red` with a glow, the others in `--muted`, changing in one step | colour only: no word appears, moves or goes |
| a tube warming up | a demo's picture under the pointer or the focus | the picture brightens once in 0.32 s, its scan lines roll, its glow rises | on the picture only |
| phosphor line | the top bar's link under the pointer, and the current one | a 2 px line of `--red` with a glow under it | the bar only |

Moving on a page: the flicker, the tape band, the demos' pictures, a demo
page's moments lit and a tube under the pointer. Nothing else.

### Space and layout

- The site has three kinds of page: the home; a page with a side list (a document, a reference
  home, a family, a command); and a single column (a demo, a demos index, the knowledge base, the
  reference index, privacy, cookies, the 404). One content width holds them all.
- Text takes the width of the block that holds it. Nothing sets a measure on paragraphs, lists or
  definitions, so a page ends in one line with its panes, rules and tables.
- A server's front page is its README: a block it centres is a class here (`.center`), and its
  pictures declare their real shape.
- Spacing between blocks takes the steps: 4, 8, 12, 16, 24, 32, 48, 64, 96 px. A value off them
  only trims inside a control or a tag, lines up a glyph or the logo, or parts the key bar's keys.
- Breakpoints: 640 px (two columns of cards), 760 px (the sentence that reads a reply beside the
  call's arguments), 960 px (the hero and the documentation's side list
  beside the text, and the top bar on one row), 1100 px (three and four columns of cards).
- A command page has no right-hand column: its sections ("on this page") are listed in the left
  side list, nested under the command that is open there, so the command's own text takes the
  width. On a phone the side list, sections included, folds above the text.
- From 960 px the side list stays in view beside the text, with its own scroll when taller than
  the window, fits the room between the bar and the foot to the page's end, and keeps 24 px
  from the foot. On a command page it also marks the section being read and scrolls its own
  box, never the page, so the open command, that section and the next command stay in view.
- A command or family page's side list opens on one row, `◀ <server> reference`, the way up to
  the server's reference: on a phone the folded list's first row, from 960 px above the list's
  own scroll so it stays in view at any depth. The list ends on a `Families` group, every
  family of the server with the open one marked, reached by the list's own scroll.
- Under 960 px each link of the crumbs is 44 px high.
- Under 960 px a command page carries one link back to its tool list, fixed in the bottom-right
  corner, 44 px high, labelled `▲ Tools`. It lands on the list opened; with scripts off, on its
  closed summary. The foot leaves it room under its last line, and no focused control sits
  under it.
- The page is 1200 px wide at most, with 16 px at its sides on a phone and 24 px above 640 px.
- The top bar offers five on every page, in this order: Install, Demos, Reference, Knowledge and
  GitHub; the key bar of the full foot offers the same five, and both mark the section the page
  belongs to. On a server's
  pages each leads to that server's own (Knowledge to its half of the knowledge base page);
  elsewhere to the site's.
- Under 960 px the top bar is two rows: the logo, then the links, 44 px high. From 960 px it is
  one row, the links at its right, each as wide as its word. At every width the words sit evenly
  apart and every label is whole.
  The bar stays at the top as the page scrolls, and no link is hidden at any width.
- On a phone the hero's first screen holds the bar, the logo, the heading, the sentence, the button and the top of the moving picture.
- A link or control a finger takes is at least 44 px high; a pane's copy button at least 32 px.
- On a phone the family's tool list is closed above the page (`<details>`) and opens only when
  the reader taps it or its corner link; on a desktop it stands open beside it. A page never
  opens on its navigation.
- A pane wraps its lines at every width; a shell line that wraps hangs under its command, not
  under its prompt, and never breaks between the two hyphens of a `--flag`. Nothing a pane holds
  is reached by scrolling sideways.
- The home's sections are 64 px apart on a phone and 96 px from 960 px.
- A control sits beside what it changes: the emulator switch above the three steps, the client
  strip inside the step it changes. Both are grids of equal cells 44 px high; the clients are two
  columns on a phone and five from 640 px.
- On a phone a step's numeral sits beside its heading and the step takes the full width; from
  640 px the steps hang from one line, their numerals in its margin.
- The home's demos are a list on a phone (the picture at 42%, the name and the sentence beside
  it). From 640 px each server's demos are one shelf that scrolls, with its arrows beside the
  server's tag and the next card showing past the edge, however many there are.
- A demo's picture is drawn up to its file's width, never capped under 640 px nor over 960 px.
- On a phone a demo page reads: its title, what was asked, the picture, its moments right under
  it. From 960 px the request and the moments stand beside the picture, and the story and where
  to try it stand in two columns on the same grid.
- There are two feet. The quiet one is for the pages read: the reference index, the knowledge base
  page, and every page with a side list but a server's front page. It holds links to the
  repositories (and to privacy and cookies outside a server's site) and the credits, on one line
  where they fit, with no picture and no key bar.
- Every other page takes the full one. From 960 px: the SCRY logo at the left with the key bar at
  the right, then the MS-DOS Club logo beside the sentence, the credits and, outside a server's
  site, the privacy and cookies links. Under 960 px the key bar is one row, then the SCRY logo,
  then the rest.
- The sentence says what SCRY does in plain words and names the repositories: `SCRY lets your AI
  client look inside MAME. Code: scry-mame and scry-core.` Outside a server's site it names both
  emulators and all three repositories.
- The SCRY logo leads to the home, as the bar's does; the MS-DOS Club logo to msdos.club.
  Under 960 px each link of a foot's own list is 44 px high.
- The consent banner is in the page's flow above the top bar, never fixed over the text, so it
  covers no control and no side list. Its two buttons are 48 px high.

### Motifs: the homage

| motif | from | where | made of |
|---|---|---|---|
| the neon sign | a title card of the 1980s | the logo, the home's heading and section titles | SCRY's own logo and Fraunces in capitals, in red with a glow, a thin red rule fading to the right under a section title |
| the tape | a rented VHS | over the hero's picture and a demo page's | the tape band over the tube, with no line under it |
| the CRT | an arcade monitor, a PC's monitor | every demo's picture | a dark bezel with round corners, scan lines and a vignette; the picture fills a 4:3 tube, as it did on the monitor it was made for |
| the pane | a debugger's window | every call, reply and shell line | a dark title strip with a red lamp and a capital label, a near-black screen, the sixteen-colour text palette for its syntax |
| the key bar | a DOS file manager's function-key line | the full foot | `F1` to `F5` in red on black, a label beside each, each a real link, the current section's key framed in `--red`; under 960 px one row, each `F` over its label, the current one underlined in `--red` |
| the numerals | a terminal | section numbers, the install's steps, a picture's moments | VT323: `01` to `04` in `--muted` for a section, red in a red frame for an install step, red for a moment |

A motif is decoration around the content, never over it. The logo is SCRY's own
(`scry-logo.png`): small in the bar and the full foot, large and lit in the home's hero.

### One scheme, motion, scripts

- The site declares `color-scheme: dark` and has no rule under `prefers-color-scheme`.
- `prefers-reduced-motion: reduce` stops the flicker, removes the tape band,
  shows each demo's still, leaves every moment unlit and keeps a tube's glow under the pointer
  without its bloom or its rolling lines. The glow stays: a sign that is lit, not one that is off.
- The site reads and works whole with scripts off: the install's switches are radio inputs read
  by CSS (`:has(:checked)`). One inline script of at most 2.5 KiB (2,560 bytes) adds the copy
  buttons (on every shell block and every ask), starts a picture's moments with the picture,
  fits the wide side list on every page that has one, and on a command page follows the section
  being read and opens the folded list from its corner link. It does nothing more.
- The consent script is a file of its own (`consent.js`), outside that inline budget. It asks
  before it measures: the four Consent Mode signals start denied, `analytics_storage` is granted
  only on Accept, a rejected or never-asked visitor is sent nothing, and the choice lasts six
  months. Without scripts the banner never appears and nothing is measured.
- Focus is always visible: a 2 px ring in `--focus`.

## Install on the home

- Three numbered steps: get the server, add it to your client, ask your first question.
- One switch for the emulator (MAME first) above the steps, and inside the second step one strip
  for the client, in this order: Claude Code,
  Codex, Claude Desktop, Cursor, VS Code, Copilot CLI, Gemini CLI, Antigravity, Devin, Another
  client. Claude Code is the one showing on arrival.
- Each client's block is the one its server's front door carries, read out of that README: the
  site never words an install of its own.
- The first question is the front door's, and needs nothing but a free mamedev.org ROM or a
  program the repository carries.

## A thing is called what it is, and a page never shows our bookkeeping

- **A title, a heading and a link's text name the thing itself**, in the words somebody who
  has never seen SCRY would use for it: "Knowledge base", never a phrase coined for its effect
  ("Names for numbers"). If the reader has to work out what the title refers to, the title is
  wrong.
- **A public page says what a reader gets, never how we are building it.** No count of what
  is written and not yet served, no state of our own pipeline ("held back", "pending",
  "confirmed by a second reader", "not complete yet"), no account of how an entry comes to be
  shown. What the thing has and what it answers is the whole of it; a product's page does not
  list its own backlog.
- **Where a reply shown as an example carries such fields, the page shows the reply without
  them.** They stay documented only where a tool's reply is described field by field, each in
  the words that field needs and no more.
- A sentence that describes our process and not what the visitor gets is a finding, and so is
  an option offered for a page that would expose it.

## Vocabulary: words a programmer who never saw SCRY knows

- Headings and running text use words a programmer who has never seen SCRY knows. A heading says
  what is under it in those words: "Tools this demo uses", never "What it walks".
- A term of ours appears only if it is the name of a tool, an argument, a reply field, one of
  its values, or a family of tools. It is set in code type (a family's name as a plain capital
  word), and where it first appears on a page it is explained in plain words, in that sentence
  or the next. A page is one document, or one page of the site.
- A wording a server prints inside a reply is shown as printed, because a reply is copied and
  never typed; the sentence that reads the reply says it in plain words.
- A metaphor is not a term. A thing is called what it is each time, even when a shorter image
  has become a habit here.
- An emulator's own vocabulary (MAME's, DOSBox-X's, DOS's) is used as its documentation uses it,
  and a word of it a programmer may not know is explained once the same way.
- The table is part of the rule. A word of its left column, used in that private sense in a
  heading or in running text, is a finding, and the right column is what to write. A coinage
  the table does not hold yet is a finding too: it is added with its plain words.
- This file's own labels for the layers ("front door", "demo guide") are names inside this
  file. A public document says "the README" and "the demo's page".

| ours | write |
|---|---|
| Names for numbers | Knowledge base |
| What it walks | Tools this demo uses |
| A first answer | Your first question |
| From an investigation to a bench | From a session to a test that replays itself |
| The battery | The checks |
| The live tier | Tests against a real emulator |
| The store | The `.scry/` folder / What is saved between sessions |
| The route | How input gets into the program |
| The code pane is the control | Checked against the debugger's own disassembly |
| The one table | Tools that answer while the program runs |
| Recipes | Start profiles |
| Sessions (in `.scry/`) | Saved step lists |
| Two machines | Two emulators |
| Shared core | scry-core, the shared package |
| walk | sequence of steps / destination rectangle / list of files |
| front door | the README |
| flow | the README's example calls |
| bench | replay test / folder of test programs / live-test helper |
| tier | tests against a real emulator / opt-in tests |
| battery | the checks |
| desk | your screen and keyboard |
| kata | checked demo |
| roster | tool list |
| envelope | the fields every reply carries |
| survey | the readings taken at each stop |
| store | the `.scry/` folder / the saved breakpoints file |
| recipe | start profile |
| park | stopped at the debugger |
| place | address / resolved to an address |
| census | write log |
| LATCHES | stays set until `close` |
| law | rule |
| rung, ladder | the first of these that is set |
| broom | way of clearing |
| golden, blessed | reference capture / reference build |
| held to | matches / is compared with |
| judged | checked |
| signed | fingerprinted |
| rest | confirmed stopped |
| fly | fast-forward |
| release | resume |
| alarms | warnings |
| ride | is included in |
| matrix, cell | the live test script / test case |
| probe | description test / version check |
| residual | known failure, tolerated |
| sweep | cleanup pass / manual check |
| gate | check |
| drift | out of date |
| surface | the tools and their replies |
| instrument | check |
| seam | test override |
| guardian | watchdog |
| highlight, epilogue | featured step / closing steps |
| the loop | the demo's clip |
| one-off images | say the thing itself |
| the owner, the reader | you |
| answer by name | by your program's symbol names |
| proves they landed | checks the program took them |
| the beam | the screen line being drawn |
| heavy debugger | a DOSBox-X built with heavy debugging |
| arrival | reaching the target |
| channel | log / debugger connection |
| stub | the input helper inside DOS |
| guest | the program (inside the emulator) |
| double | stand-in for tests |
| dumper | table writer |
| cold, hot | rarely run / often run |
| harness, binding | boot script / per-emulator settings |
| known answer | reference data |
| lap | repetition |
| batch | the loaded symbol table |
| scratch | temporary folder |
| cap | the client's text limit |
| ledger, canary | run log / preflight check |
| call boundary | call wrapper |
| fold | merged tool |
| bound | time limit |
| live run | a run against the real emulator |
| declare (a repository) | keeps in `.scry/` |

Kept and explained where they first appear, never renamed by a document:

- The families, by the names the servers send, which are read from each server's `REFERENCE.md` index and never written here: the tools that let the program run and stop it again; breakpoints and watches, saved by name and set again by the server; the tools that run several calls as one (`perform`, `drive`); the tool that saves into the repository's `.scry/` folder (`promote`); and MAME's tools that show the frames in which a write happened. "Screen map" names the `screen_map_*` tools and the file they read: a program's screens and the named areas of each, explained where it first appears.
- The names: `promote`, `kept`, `draft`, `not_settled`, `settle_seconds`, `verdict`, `OTHER_STOP`, `ELAPSED`, `TARGET`, `TIMEOUT`, `altered`, `control`, `control_silent`, `anchor`, `mark`, `since_mark`, `ref`, `held`, `recorded`, `diverged`, `route`, `armed`, `pending`, `unresolved`, `unarmable`, `stale`, `foreign`, `inherited`, `orphan`, `declaration`, `regpoint`, `shared`, `presence`, `tally`, `show`, `change`, `count`, `capture`, `freeze`, `consolidated`, `verified`, `perform`, `drive`, `e9`, `no_channel`, `enrichment`, `unaccounted`, `surveyed`, `superseded`, `cut`, `posted`, `arrived`, `pen`, `profile`, `keep_noise`, `heavy_debug`, and every other tool, argument, field and value the reference lists.
- What a reply prints: "survivors"; "posted, unverified / effect seen"; "retraces"; "kept N (promote to review)"; "<volatile>, <host>, <run>, <time>".

## Which check holds what

A finding is fixed where it was born, never silenced where it shows.

| a fault in | held by | rules in |
|---|---|---|
| the stylesheet: a duplicate selector, a value that means nothing, an old notation | Stylelint | `stylelint.config.mjs` |
| a script, in a file or inside a template: a name nobody defined, an empty block | ESLint | `eslint.config.mjs` |
| a built page: markup, labels, landmarks, a missing attribute | html-validate | `.htmlvalidate.mjs` |
| the layout and behaviour a browser shows | `tests/test_real.py` | the tests themselves |

## Limits

- The README closes with the credits line, verbatim, its links resolving; every page's footer
  renders that line with the author's name removed and "Optimiza" linking to the GitHub
  organisation, read out of scry-core's README (the READMEs keep the verbatim line, LinkedIn
  included; the build refuses any mention of LinkedIn or of the author's name on the site):

  `Developed by [Optimiza](https://github.com/Optimiza), in collaboration with [MS-DOS Club](https://msdos.club) and its [podcast](https://www.ivoox.com/podcast-ms-dos-club_sq_f11160693_1.html).`
- One exception besides the credits line: the user-agent names of AI crawlers in `robots.txt`
  (`seo.CRAWLERS`), which a crawler announces about itself and which the file must spell to
  invite it by name. They are a program's name, not a mention of an assistant.
- Nothing else is exempt: a dated measurement, a note on the project's own history, a
  home-directory path in any tracked file, or an assistant's name in a tracked file outside
  `CLAUDE.md` and `.claude/`, is a finding.
