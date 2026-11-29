# scry-site

Context for a coding assistant working on this repository. The public documentation starts at
`README.md`; this file says what the repository is, how to check a change, and where its rules
live.

## What this repository is

The static site of SCRY. A build reads the three SCRY repositories (scry-core and the two
servers) and renders their documents into pages: the home, one page per tool, the demos, the
knowledge base page and the reference indexes. Every word the site shows about a server comes
from that server's repository; what the knowledge base serves comes from the published
`scry-kb-data` file, which the site depends on and opens by path, and a `scry-kb` checkout
beside the three stands in when the package is not installed. Written here are the home's own
words, the headings and the navigation labels, the page titles, the knowledge base page's title,
lead and introduction, the family page's tool count, the reference index's lead, the 404 body,
and the privacy and cookies pages in full.
`README.md` says how to build it and what a build refuses.

## What a later session must keep true

- A family's name and its place in the navigation are read from each server's `REFERENCE.md`
  index. Never write a family name in this repository: a rename in a server reaches the site by
  itself, and a name typed here would survive it.
- A knowledge reply is shown whole. The visible pane is an excerpt within the site's line limit,
  and the whole reply sits in a closed `<details>` with nothing cut; the fields that count what
  the base holds (`served`, `held_back`) and the reading sentence that only counts them are the
  one thing left out (`scry_site/knowledge.py`).
- An example is copied from the run its source recorded: the tool's "Try it" block in the
  server's reference, or a demo's transcript. Never typed.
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

## Rules

Path-scoped rules live in `.claude/rules/` and load when a file they govern is opened.
