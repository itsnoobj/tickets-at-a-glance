# tickets-at-a-glance

[![CI](https://github.com/itsnoobj/tickets-at-a-glance/actions/workflows/test.yml/badge.svg)](https://github.com/itsnoobj/tickets-at-a-glance/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![No LLM to render](https://img.shields.io/badge/render-no%20LLM-brightgreen.svg)](#how-it-works)

**One markdown file of tickets. One command. A graph you understand at a glance.**

This README uses progressive disclosure. Read only the layer you need:
**[10 seconds](#layer-1--10-seconds)** → **[1 minute](#layer-2--1-minute)** → **[5 minutes](#layer-3--5-minutes)** → **[details](#layer-4--details)**.

---

## Layer 1 · 10 seconds

Your coding agent writes the plan as a ticket tree in `tickets.md` (or you do). `tickets open` shows it as an interactive graph. Based on [Discovery Trees](https://www.industriallogic.com/blog/discovery-trees/).

![Demo: zoom, details, side panel, collapse](docs/img/demo.gif)

- **For people with short attention spans.** Color before text, one line per item, collapse what you do not need. ADHD-friendly by design.
- **Not a tracker.** It does not create tickets in Jira or Linear. It turns a plain markdown ticket tree into a picture.
- **Built for coding agents.** Agents edit one file. A script renders it. A view costs the agent about 100 tokens.


---

## Layer 2 · 1 minute

### Install

<details>
<summary><b>Copy this prompt into your coding agent</b> (Claude Code, Codex, Kiro)</summary>

```text
Install tickets-at-a-glance for me:
1. Run: git clone https://github.com/itsnoobj/tickets-at-a-glance ~/.tickets-at-a-glance
2. Run: ~/.tickets-at-a-glance/install.sh
3. Run: tickets --help   (it must print the command list)
4. install.sh registers the skill for Claude Code, Codex and Kiro. If it did not
   register one for you, add this line to your own rules file:
   "For tickets.md work, follow ~/.tickets-at-a-glance/skill/SKILL.md."
5. Run: tickets init   in the current project.
Tell me the result of each step.
```

</details>

<details>
<summary><b>Or install by hand</b> (3 commands)</summary>

```bash
git clone https://github.com/itsnoobj/tickets-at-a-glance ~/.tickets-at-a-glance
~/.tickets-at-a-glance/install.sh
tickets --help
```

</details>

### Quickstart

```bash
tickets init     # create tickets.md from a template
tickets edit     # open it in your editor
tickets watch    # keep the graph up to date while you edit (run `tickets open` once to see it)
```

### Ask your agent

| You say | The agent does |
|---|---|
| `/tickets-at-a-glance` (no tickets.md yet) | Plans from the current conversation. With no context, it asks 5 short questions first. |
| `/tickets-at-a-glance` (tickets.md exists) | Opens the graph and lists what is 🔴 blocked and 🟡 in progress. |
| "Plan this feature into tickets." | Writes epics → stories → tasks into `tickets.md`, runs lint, opens the graph. |
| "Add a story under E2 for CSV export." | Adds `S2.n` with a one-liner and a `dod`. |
| "T1.2.3 is done." | Marks it 🟢, updates the parents, runs lint. |
| "S3.1 is blocked on the API key." | Marks it 🔴 with `blocked by:`. |
| "What is blocked?" | Lists the 🔴 items in a few lines. |
| "Open the tickets." | Runs `tickets open`. Or type `! tickets open` and skip the LLM. |

### Your agent writes this → you see this

The skill ([`skill/SKILL.md`](skill/SKILL.md)) gives the agent the format and the rules. `tickets lint` checks the file. To write it by hand, start from `tickets init`.

<table>
<tr><th>Your agent writes this (<code>tickets.md</code>)</th><th>You see this (<code>tickets open</code>)</th></tr>
<tr>
<td><img src="docs/img/source-md.png" alt="tickets.md source in an editor"></td>
<td><img src="docs/img/graph-details.png" alt="Graph with Details on"></td>
</tr>
</table>

### What it solves

| Problem | Fix |
|---|---|
| Jira and Linear are too heavy for one dev and a few agents. | One markdown file in the repo. No server, no account. |
| A long markdown plan is hard to read. | The same file, shown as a graph with colors and collapse. |
| Agents burn tokens when they read boards. | A script renders the view. The agent reads one summary line. |
| Walls of text get skipped. | One line per item. Status color comes first. |
| Ticket details hide behind clicks. | Scope, invariant and done-criteria show on the node with **Details**. |

---

## Layer 3 · 5 minutes

### Format

```markdown
- [ ] 🏔️ 🟡 **E1 Broker data ingestion** — pull holdings from brokers   ← epic, in progress
  > scope: Zerodha, CSV import · not: crypto                            ← what is in / out
  > invariant: raw payloads are stored unchanged                        ← must stay true
  > dod: 3 test users see correct holdings                              ← definition of done
  - [ ] 📘 🔴 **S1.3 Upstox connector** — daily sync — blocked by: S1.1   ← story, blocked
    > dod: sync matches the Upstox console
    - [x] ▫️ 🟢 T1.3.1 Register partner app                               ← task, done
    - [ ] ▫️ ⚪ T1.3.2 OAuth flow                                          ← task, todo
```

| Level | | Status | | Detail lines (optional) | |
|---|---|---|---|---|---|
| 🏔️ | epic `E1` | 🟢 | done (only status with `[x]`) | `> scope: … · not: …` | in / out of scope |
| 📘 | story `S1.1` | 🟡 | in progress | `> invariant: …` | must stay true |
| ▫️ | task `T1.1.1` | 🔴 | blocked (needs `blocked by:`) | `> dod: …` | definition of done |
| | | ⚪ | todo | `— blocked by: S1.5` | dependency arrow |

Each item is one line: `ID Title — one-liner`. Indentation sets the parent. See the full example: [examples/tickets.md](examples/tickets.md) (78 items).

This repo plans itself with its own tool: [tickets.md](tickets.md).

<details>
<summary><b>CLI commands</b></summary>

`tickets` is Python 3.10+, standard library only. It finds `tickets.md` in the current folder or a parent folder. Use `-f PATH` for another file.

| Command | What it does |
|---|---|
| `tickets init` | Create `tickets.md` from a template. |
| `tickets edit` | Open `tickets.md` in `$EDITOR` (default `code`). |
| `tickets open` | Write `tickets.view.html` + `tickets.view.js` and open the browser. Also `tickets` with no arguments. |
| `tickets watch` | Regenerate on each save. The open page reloads within 2 s. |
| `tickets lint` | Check status consistency, 🔴 without `blocked by:`, story without `dod`. |
| `tickets mermaid` | Write a Mermaid view to `tickets.view.md` (opens in [mo](https://github.com/k1LoW/mo) if installed). |

</details>

<details>
<summary><b>Page controls</b> (zoom, details, collapse, filter)</summary>

![Graph overview of the example tickets.md](docs/img/graph-overview.png)

| Action | Result |
|---|---|
| Scroll / drag | Zoom / pan. |
| Click a node | Side panel: one-liner, scope, not, invariant, dod, blocked by, children. |
| Double-click a node | Collapse or expand the branch. Dependency arrows move to the collapsed parent. |
| **Details** | Show scope, invariant and dod on the nodes. |
| **Tasks** | Hide tasks. Stories show counts such as `2/5 tasks`. |
| **LR / TD** | Left-to-right or top-down layout. |
| ⚪ 🟡 🔴 🟢 chips | Filter by status. |
| Search | Type, then press Enter to zoom to the hits. |
| **Expand all** / **Fit** | Open all collapsed branches / fit the graph to the screen. |
| Overview panel | Summary, lint warnings, and the list of blocked items. |

<table>
<tr><th>Side panel</th><th>Blocked items</th></tr>
<tr>
<td><img src="docs/img/graph-panel.png" alt="Side panel for a story"></td>
<td><img src="docs/img/graph-blocked.png" alt="Status filter on blocked items"></td>
</tr>
</table>

</details>

### Recommended workflow

```mermaid
flowchart LR
  A[Idea / PRD] -.optional.-> B[grill-me interview]
  A --> C[Agent plan mode]
  B --> C
  C --> D[(tickets.md)]
  E[You edit in your editor] <--> D
  F[Agents update lines] <--> D
  D --> G[tickets watch]
  G --> H[Graph in browser]
```

1. Write the idea or PRD in plain words.
2. Optional: let the agent interview you with Matt Pocock's [`grill-me`](https://github.com/mattpocock/skills) skill (`claude plugin install mattpocock-skills@claude-plugins-official`).
3. Ask the agent to plan it into `tickets.md`. The skill sets the rules (see below).
4. Run `tickets open`, then `tickets watch` in a terminal.
5. Read the graph. Edit `tickets.md` when the plan is wrong.
6. Let agents update status as they work. They run `tickets lint` after each edit.
7. Check the 🔴 list in the overview panel. Unblock what only you can unblock.

<details>
<summary><b>Plan mode rules</b> (from <code>skill/SKILL.md</code>)</summary>

Stories are tracer-bullet vertical slices. Each story has a testable `dod`. Out-of-scope goes to `not:`. Must-stay-true goes to `invariant:`. Order goes to `blocked by:`.

</details>

### Why it is lean

- **Tokens:** a script draws the graph. An agent reads one summary line (about 100 tokens).
- **Your attention:** one file, one line per item, color before text, collapse and filter.
- **Progressive load:** line → detail lines → Details toggle → side panel. Open more only when you need it.

<details>
<summary><b>Why it is lean, in detail</b></summary>

**1. Tokens**

| Practice | Effect |
|---|---|
| A script renders the view, not an LLM. | Zero tokens to draw the graph. |
| Agents run `tickets open` and never read the generated files. | About 100 tokens per view (one summary line + lint). |
| Agents edit with `grep -n` + a line range. | They do not read the whole file. |
| No board API. | No round trips, no JSON payloads. |
| The full 78-item example is about 130 lines. | The whole plan fits in a small read. |
| Emoji cost about 2–3 tokens each. | A small, honest cost for color you see first. |

**2. Human cognitive load**

- One file. One line per item. Three levels at most.
- Color comes before text, so you see status before you read.
- Collapse branches and filter by status to hide what you do not need.
- `tickets lint` catches drift, so you do not have to remember the rules.

**3. Progressive load**

The line → the `>` detail lines (your editor can fold them) → the **Details** toggle → the side panel. You open more only when you need more. This README uses the same layers.

</details>

---

## Layer 4 · Details

<details id="how-it-works">
<summary><b>How it works</b></summary>

```mermaid
flowchart LR
  M[tickets.md] --> P[tree.py<br/>parse + lint]
  P --> H[to_html.py]
  P --> R[to_mermaid.py]
  H --> V1[tickets.view.html + .view.js]
  R --> V2[tickets.view.md]
```

- `skill/scripts/tree.py` parses the file into a flat list of items. It also holds the format constants and the lint.
- `to_html.py` writes the data to `tickets.view.js` and copies `view.html`. The page uses Cytoscape.js and dagre from a CDN. There is no build step.
- `to_mermaid.py` writes a Mermaid view.
- `watch` polls the file once per second. The page polls the data file and reloads when it changes.
- `install.sh` makes symlinks. `git pull` in `~/.tickets-at-a-glance` updates the CLI and the skill.

</details>

<details>
<summary><b>Install details and uninstall</b></summary>

`install.sh` does this:

- Links the CLI to `~/.local/bin/tickets`.
- Links `skill/` to `~/.claude/skills/tickets` (Claude Code) and `~/.codex/skills/tickets` (Codex), if those folders exist.
- Writes a pointer file `~/.kiro/steering/tickets.md` (Kiro).

To remove all of it, run `./install.sh --uninstall`.

</details>

<details>
<summary><b>Extend it</b></summary>

- New detail field (for example `> risk: …`): add one row to `DETAILS` in `tree.py`.
- New view: add `to_x.py` that uses `parse()`, then add a command in `skill/scripts/tickets`.
- Page changes: edit `view.html`. Reload the page.

See [CONTRIBUTING.md](CONTRIBUTING.md).

</details>

<details>
<summary><b>FAQ</b></summary>

**Why not Jira or Linear?** They are good for teams. For one person and a few agents, they add accounts, APIs and clicks. A file in the repo is enough, and agents already know how to edit files.

**Why emojis?** You see color before you read words. Emojis give color in any editor, in `git diff`, and on GitHub, with no plugin.

**Does it need internet?** The HTML page loads Cytoscape.js and dagre from a CDN. `tickets lint` and `tickets mermaid` work offline.

**Can parallel agents edit the file?** Yes, with a rule: one writer at a time, or one epic per agent. Agents edit only the lines they need.

**Does it work without an agent?** Yes. The CLI does not need an agent. In Claude Code, type `! tickets open` to skip the LLM.

</details>

## Credits

- **Concept:** [Discovery Trees](https://www.industriallogic.com/blog/discovery-trees/) from Industrial Logic. Grow the tree as you discover work, in thin vertical slices. This repo adds a file format, a graph, and agent rules.
- **Input step:** [`grill-me`](https://github.com/mattpocock/skills) by Matt Pocock, an interview that resolves the plan before it becomes tickets.
- **Motivation:** LangChain's post [The unreasonable effectiveness of ticketing systems for agents](https://www.langchain.com/blog/unreasonable-effectiveness-of-ticketing-systems-for-agents). Tickets carry scope and "done" from human to agent, blockers and approvals from agent to human, and work breakdown from agent to agent. This repo is the lightweight, file-based version, made for human eyes. The graph uses [Cytoscape.js](https://js.cytoscape.org/) and [dagre](https://github.com/dagrejs/dagre).

## License

[MIT](LICENSE) © itsnoobj
