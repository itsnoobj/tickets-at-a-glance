# Contributing

Thank you for your help. Keep changes small and easy to read.

## Principles

- **Simple over clever.** A new reader must understand a change in one pass.
- **Standard library only.** Python 3.10+. No `pip install` to run the tool (`coverage` is for tests only).
- **One file is the source of truth.** `tickets.md` holds everything. Views are generated and can be deleted.
- **No LLM in the render path.** A script draws every view.
- **The format is for humans first.** A person must be able to read and edit `tickets.md` in any editor.

## Repo map

```
install.sh              symlinks the CLI and the skill (--uninstall to remove)
skill/SKILL.md          agent skill: how agents edit and view tickets.md
skill/scripts/tickets   the CLI (init, edit, open, watch, lint, mermaid)
skill/scripts/tree.py   parse + lint + format constants (LEVELS, STATUS, DETAILS)
skill/scripts/to_html.py      writes tickets.view.html + tickets.view.js
skill/scripts/to_mermaid.py   writes tickets.view.md
skill/scripts/view.html       the interactive page (Cytoscape.js + dagre, no build step)
examples/tickets.md     full example (78 items)
tests/                  one test file per script (test_view.mjs runs in Node)
docs/img/               screenshots for the README
```

## Dev setup

1. Clone the repo.
   `git clone https://github.com/itsnoobj/tickets-at-a-glance && cd tickets-at-a-glance`
2. Install the links. `./install.sh`
3. Run the tests. See [Tests](#tests).
4. Open the example. `tickets open -f examples/tickets.md`

`install.sh` makes symlinks, so your edits take effect at once.

## How to extend

**Add a detail field** (for example `> risk: …`)
1. Add one row to `DETAILS` in `skill/scripts/tree.py`.
2. Add a test in `tests/test_tree.py`.
The parser, the lint and the views read the field from `DETAILS`.

**Add a renderer** (for example a CSV view)
1. Create `skill/scripts/to_x.py`. Use the output of `tree.parse()`.
2. Add a command in `skill/scripts/tickets`.
3. Add the command to the CLI table in `README.md`.

**Change the page**
1. Edit `skill/scripts/view.html`. There is no build step.
2. Run `tickets open -f examples/tickets.md` and check the result in the browser.

## Tests

```
python3 -m unittest discover -s tests -v       # Python 3.10+, standard library only
node --test tests/*.mjs                         # Node 22+, no npm packages
pip install coverage                            # dev only
coverage run -m unittest discover -s tests && coverage report
```

- Each script has its own test file (`tests/test_<script>.py`; the page logic is in `tests/test_view.mjs`).
- Each change needs a test. Coverage must stay at the `fail_under` level in `.coveragerc`.
- Tests never use your real HOME, a browser or `mo`.
- `tickets lint -f examples/tickets.md` must stay clean, unless the example shows a lint warning on purpose.
- For page changes, check the example in a browser. Add a screenshot to the PR.

## PR checklist

- [ ] Tests pass on your machine.
- [ ] No new dependencies.
- [ ] README and `skill/SKILL.md` match the new behavior.
- [ ] `examples/tickets.md` still renders.
- [ ] One topic per PR.

## Commit style

Use [Conventional Commits](https://www.conventionalcommits.org/):
`feat: add risk detail field`, `fix: lint ignores tasks without box`, `docs: …`, `test: …`, `refactor: …`.

## Code of conduct

Be kind and respectful. Assume good intent.
