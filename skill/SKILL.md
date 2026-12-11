---
name: tickets-at-a-glance
description: Maintain a project's single tickets.md (a discovery tree of epics 🏔️ / stories 📘 / tasks ▫️ with status 🟢🟡🔴⚪ and scope/invariant/dod lines) and view it as an interactive zoomable graph with the `tickets` CLI (no LLM). Use when the user mentions tickets.md or a discovery tree, asks to add/update/close tickets, asks to plan or turn a conversation, idea, PRD, or grill-me session into tickets ("plan", "/tickets plan"), or asks to view/open the tickets graph or html.
---

# tickets

One project = one `tickets.md` (in the project root). It is the only source. The HTML and Mermaid views are generated from it by a script.

## Examples: request → action

| User says | Do |
|---|---|
| "plan this feature into tickets" / "/tickets plan" | Plan mode (below) |
| "add a story under E2 for CSV export" | Edit: add `S2.n` with one-liner + `dod`, run lint |
| "T1.2.3 is done" / "close S1.2" | Set 🟢 + `[x]`, update parents, run lint |
| "S3.1 is blocked on the API key" | Set 🔴, add `— blocked by: API key (@owner)`, run lint |
| "what's blocked?" / "what's next?" | `grep -n "🔴\|🟡" tickets.md`; answer in ≤ 5 lines |
| "open the tickets" / "show the graph" | `tickets open`; reply with its output only |

## Viewing: run the CLI, never read the generated files

```bash
tickets open      # generate tickets.view.html from tickets.md, open browser
tickets lint      # status consistency + missing dod
tickets mermaid   # tickets.view.md (Mermaid) in mo
tickets init      # create tickets.md from the template
```

- If the user asks to open/show/view the html or graph: run `tickets open` and reply with its output only. Do not read tickets.md first.
- Tell the user they can skip the LLM fully: type `! tickets open` in Claude Code, or run it in any terminal.
- `tickets watch` regenerates on every save; tell the user to run it in their own terminal (it never exits).

## Editing tickets.md (when the user asks to add, change, or close tickets)

1. Read only the part you need (`grep -n "S1.2" tickets.md`, then a line range).
2. Edit in place. Keep the format below exactly.
3. Update the parent status when children change.
4. Run `tickets lint` and fix what it reports.

```
- [ ] 🏔️ 🟡 **E1 Title** — one-liner
  > scope: … · not: …
  > invariant: …
  > dod: …
  - [ ] 📘 🔴 **S1.1 Title** — one-liner — blocked by: S2.3 (@owner)
    > dod: …
    - [x] ▫️ 🟢 T1.1.1 Title — optional one-liner
      > dod: optional, for a task that needs it
```

Rules: level emoji first, status second. `[x]` only with 🟢. 🔴 needs `blocked by:`; IDs there become dependency arrows. Every story needs `dod`. Detail lines (`> scope|invariant|dod`, `not` inside scope) go directly under their item, indented one level deeper. New IDs continue the parent's numbering.

## Plan mode: turn decisions into tickets

Use when the user says "plan" or "/tickets plan", or asks to turn a conversation, idea, PRD, or grill-me session into tickets. Optional input step: run Matt Pocock's `grill-me` skill first to settle the decisions.

1. If tickets.md is missing, run `tickets init` and replace the sample epic.
2. Find the highest existing IDs (`grep -n "E[0-9]" tickets.md`). Continue that numbering.
3. Append epics → stories → tasks, all ⚪, in the format above:
   - Each story is a tracer bullet: a thin vertical slice that works end to end. Never a layer ("DB schema", "API", "UI").
   - Every story gets a testable `dod` (an observable result, not "done" or "works").
   - Out of scope → `not:`. Must stay true → `invariant:`.
   - Order → `— blocked by: <ID>` on the later item.
   - Tasks are one line each.
4. Show the user only the new IDs and their one-liners. Do not repeat the file.
5. Run `tickets lint` and fix what it reports.
6. Run `tickets open`.
