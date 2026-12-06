# scry-site

Context for a coding assistant working on this repository. The public documentation starts at
`README.md`; this file says what the repository is, how to check a change, and where its rules
live.

## What this repository is

The static site of SCRY. A build reads the three SCRY repositories (scry-core and the two
servers) and renders their documents into pages: the home, one page per tool, the demos, the
knowledge base page and the reference indexes. Every word the site shows about a server comes
from that server's repository, except the demos' pages, which are written here
(`scry_site/content/demos/`); what the knowledge base serves comes from the published
`scry-kb-data` file, which the site depends on and opens by path, and a `scry-kb` checkout
beside the three stands in when the package is not installed. Written here are the home's own
words, the headings and the navigation labels, the page titles, the knowledge base page's title,
lead and introduction, the family page's tool count, the reference index's lead, the 404 body,
the privacy and cookies pages in full, and each demo's page (`scry_site/content/demos/`).
`README.md` says how to build it and what a build refuses.

## What a later session must keep true

- A family's name and its place in the navigation are read from each server's `REFERENCE.md`
  index. Never write a family name in this repository: a rename in a server reaches the site by
  itself, and a name typed here would survive it.
- A knowledge reply is shown whole. The visible pane is an excerpt within the site's line limit,
  and the whole reply sits in a closed `<details>` with nothing cut; the fields that count what
  the base holds (`served`, `held_back`) and the reading sentence that only counts them are the
  one thing left out (`scry_site/knowledge.py`).
- A tool's example is copied from the run its source recorded: the "Try it" block in the
  server's reference. Never typed.
- The reasons are in `docs/decisions.md`, one section per decision, with the date.

## Checking a change

```sh
uv run ruff check .
uv run mypy --strict .
uv run pytest -q
```

`pytest` needs the three SCRY checkouts and a Chrome: it finds the checkouts in
`SCRY_SITE_CHECKOUTS`, else in `repos/`, else in the directory this repository sits in, and
Chrome in `SCRY_SITE_CHROME`, else on the `PATH`. `README.md` (*Checks*) says what each test
measures. The site is published from `main` by the "Deploy site" workflow, started by hand,
which calls "Publish site" for every step and every AWS variable (`README.md`, *Publishing*).

## How work is done here

- English everywhere: code, comments, documents, commit messages.
- Conventional Commits; the body says why.
- A new test is seen failing first, by breaking the line it covers.
- No new check, hook or CI step is added without the maintainers asking for it.
- A design is prototyped and validated before the transformation.

### Prototype first, then transform

The owner validates each design before its content transformation.

- **A prototype is a static page the owner opens on this machine.** It lives in a run directory
  outside the repository and is served at a free local port:
  `python3 -m http.server --directory <run>/prototype --bind 127.0.0.1 <port>`. The URL goes in
  the reply and is opened with `open -g` so it takes no focus.
- **Playwright is the objective channel.** A `claude-deepseek` session has the `playwright`
  server by default; anywhere else, a disposable script in the run directory resolves
  Playwright through `NODE_PATH` pointing at a sibling project's `node_modules` and drives
  system Chrome (`channel: 'chrome'`). It works at 390x844 and 1200x900: a screenshot of each
  page whole, a click on every door and the install selector, a closed `<details>` opened, the
  logo back, and the console read. A screenshot asked for with a relative filename lands in the
  session's working directory; pass none, or move it, so nothing lands in the repository. The
  script is evidence, never a gate: the pytest battery and CI stay untouched.
- **The prototype uses the site's own CSS and content copied from the current build or the
  checkouts.** Nothing shipped is typed into it: the final pages are generated from the sources.
- **The run directory is the session's scratchpad or `mktemp -d`**, never the repository; the
  prototype in `<run>/prototype` and the walk script in `<run>/walk.mjs`. A green run removes it,
  a failed one keeps its path in the reply.
- **No transformation starts before the owner's verdict on the prototype.** A change asked for
  iterates on the prototype only.
- **The built site is the second look**, served the same way, at the close of the card.

## Rules

Path-scoped rules live in `.claude/rules/` and load when a file they govern is opened.
