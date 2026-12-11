#!/usr/bin/env python3
"""tickets.md -> Mermaid view (TREE.view.md).

Usage: to_mermaid.py TREE.md [--tasks] [--term] [--open]
  writes TREE.view.md next to TREE.md:
    1. overview diagram (epics + stories, status colors, task counts, blockers)
    2. one detail diagram per epic (one-liner + detail lines per node)
  --tasks  include task nodes in the detail diagrams
  --term   also render the overview in the terminal with termaid (small trees only)
  --open   open the view in mo (Markdown viewer)
Prints one summary line + lint warnings only.
"""
import shutil, subprocess, sys, textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tree import DETAILS, ICON, LEVELS, deps, lint, load, summary, task_count  # noqa: E402

SHAPE = {"E": '(["{}"])', "S": '["{}"]', "T": '("{}")'}
STYLE = [
    "  classDef done fill:#d3f9d8,stroke:#2b8a3e,color:#1b4d2a,text-align:left",
    "  classDef doing fill:#fff3bf,stroke:#e67700,color:#5c3c00,text-align:left",
    "  classDef blocked fill:#ffe3e3,stroke:#c92a2a,color:#5c1111,stroke-width:2px,text-align:left",
    "  classDef todo fill:#f1f3f5,stroke:#868e96,color:#343a40,text-align:left",
    "  classDef ext fill:#fff,stroke:#adb5bd,stroke-dasharray:4 3,color:#868e96",
]


def esc(s):
    s = s.replace("`", "").replace("&", "#amp;").replace('"', "#quot;")
    return s.replace("<", "#lt;").replace(">", "#gt;")


def wrap(s, width=44):
    return "<br/>".join(esc(x) for x in textwrap.wrap(s, width))


def nid(i):
    return i.replace(".", "_")


def label(it, detail, show_counts):
    parts = [f"<b>{LEVELS[it['kind']]} {ICON[it['status']]} {esc(it['id'])} {wrap(it['title'], 36)}</b>"]
    if detail:
        if it["one"]:
            parts.append(f"<i>{wrap(it['one'])}</i>")
        body = [f"<b>{lbl}:</b> {wrap(it['d'][k])}" for k, lbl in DETAILS if it["d"].get(k)]
        if body:
            parts += ["─────────"] + body
    tc = task_count(it)
    if tc and show_counts:
        parts.append(tc)
    if it["blocked"]:
        parts.append(f"🔴 <b>blocked by:</b> {wrap(it['blocked'])}")
    return "<br/>".join(parts)


def node(it, detail, show_counts):
    return f"  {nid(it['id'])}{SHAPE[it['kind']].format(label(it, detail, show_counts))}:::{it['status']}"


def dep_edges(items, shown):
    """Dependency edges, each end moved up to its nearest shown ancestor."""
    byid = {it["id"]: it for it in items}

    def up(i):
        while i and i not in shown:
            i = byid[i]["parent"]
        return i

    return sorted({(up(a), up(b)) for a, b in deps(items) if up(a) and up(b) and up(a) != up(b)})


def overview(items):
    shown = {it["id"] for it in items if it["kind"] != "T"}
    out = ["flowchart LR"]
    for it in items:
        if it["id"] in shown:
            out.append(node(it, False, True))
            if it["parent"]:
                out.append(f"  {nid(it['parent'])} --> {nid(it['id'])}")
    out += [f"  {nid(a)} -.->|blocks| {nid(b)}" for a, b in dep_edges(items, shown)]
    return "\n".join(out + STYLE)


def ghost(it):
    return f'  x_{nid(it["id"])}["{ICON[it["status"]]} {esc(it["id"])} {wrap(it["title"], 30)}"]:::ext'


def epic_detail(epic, items, tasks):
    sub = []

    def walk(it):
        if it["kind"] == "T" and not tasks:
            return
        sub.append(it)
        for c in it["kids"]:
            walk(c)

    walk(epic)
    shown = {it["id"] for it in sub}
    byid = {it["id"]: it for it in items}
    out = ["flowchart LR"]
    for it in sub:
        out.append(node(it, True, not tasks))
        if it["parent"] in shown:
            out.append(f"  {nid(it['parent'])} --> {nid(it['id'])}")
    # dependencies, with ghost nodes for items in other epics
    all_shown = {it["id"] for it in items if tasks or it["kind"] != "T"}
    for a, b in dep_edges(items, all_shown):
        if a in shown and b in shown:
            out.append(f"  {nid(a)} -.->|blocks| {nid(b)}")
        elif b in shown:
            out += [ghost(byid[a]), f"  x_{nid(a)} -.->|blocks| {nid(b)}"]
        elif a in shown:
            out += [ghost(byid[b]), f"  {nid(a)} -.->|blocks| x_{nid(b)}"]
    return "\n".join(out + STYLE)


def render(items, name, tasks=False):
    """Return the full Markdown text of the view."""
    body = [f"# View: {name}", "", summary(items), "", "## Overview", "",
            "```mermaid", overview(items), "```"]
    blocked = [f"- 🔴 **{i['id']}** {i['title']} ← {i['blocked']}" for i in items if i["status"] == "blocked"]
    if blocked:
        body += ["", "**Blocked**", ""] + blocked
    for e in (i for i in items if i["kind"] == "E"):
        body += ["", f"## {LEVELS['E']} {ICON[e['status']]} {e['id']} {e['title']}", "",
                 "```mermaid", epic_detail(e, items, tasks), "```"]
    return "\n".join(body) + "\n"


def write(src, tasks=False):
    items = load(src)
    view = src.with_suffix(".view.md")
    view.write_text(render(items, src.name, tasks), encoding="utf-8")
    print(f"{summary(items)}\nview: {view}")
    for w in lint(items):
        print("lint:", w)
    return view, items


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    args = [a for a in argv if not a.startswith("--")]
    flags = {a for a in argv if a.startswith("--")}
    if not args:
        sys.exit(__doc__)
    view, items = write(Path(args[0]).expanduser().resolve(), "--tasks" in flags)
    if "--term" in flags:
        if shutil.which("termaid"):
            subprocess.run(["termaid", "--gap", "2", "--width", "200"], input=overview(items), text=True)
        else:
            print("termaid not found: pip install termaid")
    if "--open" in flags:
        if shutil.which("mo"):
            subprocess.run(["mo", str(view)], stdout=subprocess.DEVNULL)
        else:
            print("mo not found: open the file above in any Mermaid-capable Markdown viewer")


if __name__ == "__main__":
    main()
