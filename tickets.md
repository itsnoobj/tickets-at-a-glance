# Tickets: tickets-at-a-glance
Status: ⚪ todo · 🟡 in progress · 🟢 done · 🔴 blocked
Level:  🏔️ epic · 📘 story · ▫️ task

- [x] 🏔️ 🟢 **E1 Core tool** — one tickets.md renders as a visual tree, no LLM
  > scope: format, parser, lint, graph page, Mermaid, CLI · not: sync with Jira or Linear
  > invariant: tickets.md is the only source; views are always generated
  > dod: example tree of 78 items renders, lints clean, and reloads on save
  - [x] 📘 🟢 **S1.1 Tree format** — epics, stories, tasks with status and detail lines
    > invariant: a human can read and edit it in any editor
    > dod: example file covers every marker and field
    - [x] ▫️ 🟢 T1.1.1 Level emoji first, status emoji second
    - [x] ▫️ 🟢 T1.1.2 `>` lines for scope, not, invariant, dod
    - [x] ▫️ 🟢 T1.1.3 `blocked by:` with IDs as dependencies
  - [x] 📘 🟢 **S1.2 Parser and lint** — read the tree and catch status drift
    > dod: lint finds [x]/status mismatch, open children, missing dod
    - [x] ▫️ 🟢 T1.2.1 Parse nesting, details, blockers
    - [x] ▫️ 🟢 T1.2.2 Lint rules
  - [x] 📘 🟢 **S1.3 Interactive graph** — zoom, pan, collapse, details panel
    > scope: Cytoscape.js + dagre from CDN · not: a build step
    > dod: headless test passes in 5 view states
    - [x] ▫️ 🟢 T1.3.1 Details toggle, tasks toggle, LR/TD
    - [x] ▫️ 🟢 T1.3.2 Status filter and search
    - [x] ▫️ 🟢 T1.3.3 Live reload from data file every 2 s
  - [x] 📘 🟢 **S1.4 Mermaid view** — overview plus one detail diagram per epic
    > dod: opens in mo with dependency edges
  - [x] 📘 🟢 **S1.5 tickets CLI** — init, edit, open, watch, lint, mermaid
    > dod: finds tickets.md from a subfolder; no LLM in the path

- [x] 🏔️ 🟢 **E2 Repo packaging** — clean layout that is easy to extend
  > scope: layout, install, tests, CI · not: PyPI or Homebrew package
  > invariant: stdlib only; no personal data or local paths in the repo
  > dod: tests pass in CI on Python 3.10 and 3.13
  - [x] 📘 🟢 **S2.1 Refactor layout** — tree.py, to_html.py, to_mermaid.py, view.html
    > dod: old file names removed; same features
  - [x] 📘 🟢 **S2.2 Plan mode in skill** — turn a conversation into tickets
    > scope: SKILL.md rules · not: a new script
    > dod: stories are vertical slices with a testable dod
  - [x] 📘 🟢 **S2.3 install.sh** — CLI + skill for Claude Code, Codex, Kiro
    > invariant: never overwrite a real file; uninstall removes only its links
    > dod: install and uninstall pass with a temp HOME
  - [x] 📘 🟢 **S2.4 Tests and CI** — unittest + GitHub Actions
    > dod: all tests green locally

- [x] 🏔️ 🟢 **E3 Docs and visuals** — README a person understands in 10 seconds
  > scope: README, CONTRIBUTING, screenshots · not: a docs website
  > invariant: README stays layered: 10 s → 1 min → 5 min → details
  > dod: README shows what, why, install prompt, workflow, and lean section with real images
  - [x] 📘 🟢 **S3.1 Screenshots** — real images of the graph page
    > dod: 5 PNG files under 700 KB, labels readable
    - [x] ▫️ 🟢 T3.1.1 Overview, details, panel, blocked filter
    - [x] ▫️ 🟢 T3.1.2 Source markdown image
    - [x] ▫️ 🟢 T3.1.3 Demo GIF (only if a GIF tool exists)
  - [x] 📘 🟢 **S3.2 README** — progressive layers, copy prompt, lean section
    > dod: under 250 lines; every image path exists
  - [x] 📘 🟢 **S3.3 CONTRIBUTING.md** — principles, repo map, 3 extend recipes
    > dod: under 90 lines

- [x] 🏔️ 🟢 **E4 Publish** — public repo on GitHub, used on this machine
  > scope: GitHub repo, local install · not: announcements
  > dod: repo is public, CI is green, local skill points to the repo
  - [x] 📘 🟢 **S4.1 Final name** — tickets-at-a-glance
    > dod: name chosen; all files use it
  - [x] 📘 🟢 **S4.2 Review and integrate** — check the output of the 3 agents — blocked by: S2.4, S3.2
    > dod: tests green; images checked; no personal data
  - [x] 📘 🟢 **S4.3 Push public** — create repo, push, add topics — blocked by: S4.1, S4.2
    > dod: public URL works; CI badge green
  - [x] 📘 🟢 **S4.4 Switch local install** — replace tree-view skill with install.sh — blocked by: S4.3
    > dod: `tickets --help` runs from the repo version

- [ ] 🏔️ 🟡 **E5 Later** — ideas after v0.1
  > dod: each idea is a story or is removed
  - [ ] 📘 ⚪ **S5.1 Live demo on GitHub Pages** — try the graph with no install
    > dod: demo link in README works
  - [ ] 📘 ⚪ **S5.2 Offline page** — vendor the JS libraries
    > dod: page works with no network
  - [ ] 📘 ⚪ **S5.3 Plan mode test run** — use plan mode on a real project
    > dod: one real tickets.md made from a grill-me session
  - [x] 📘 🟢 **S5.4 Clearer dependency arrows** — blocks arrows do not run along the story column
    > dod: in the example, no blocks arrow passes over another node
  - [ ] 📘 ⚪ **S5.5 Label sizing** — emoji and text do not overlap; no single-word lines
    > dod: graph-details screenshot shows no overlap and no orphan words
  - [ ] 📘 ⚪ **S5.6 Readable fit view** — story text readable at the default fit zoom
    > dod: story text is at least 10 px at fit on a 1440 px screen
  - [ ] 📘 ⚪ **S5.7 Small polish** — search placeholder, collapsed marker, collapsed epic counts
    > dod: all three show correctly
  - [x] 📘 🟢 **S5.8 README lean pass** — collapse secondary sections; credit Discovery Trees and grill-me
    > dod: install, CLI, controls, plan rules, lean detail are collapsible; credits link both
  - [x] 📘 🟢 **S5.9 Tests for every script** — one test file per script, coverage in CI
    > scope: tree, to_mermaid, to_html, CLI, install.sh, view.html logic · not: browser UI tests
    > invariant: tests never touch the real HOME or open a browser
    > dod: CI green with coverage ≥ 90% and node tests for view.html
  - [x] 📘 🟢 **S5.10 Page fits the window** — toolbar and panel never cut off; Panel toggle
    > dod: no horizontal overflow at 1100 px and 700 px in headless Chrome
  - [x] 📘 🟢 **S5.11 Clear skill input** — invocation order: args → tickets.md → conversation → intake questions
    > dod: SKILL.md has a "When invoked" table and 5 intake questions; README shows both no-arg cases
