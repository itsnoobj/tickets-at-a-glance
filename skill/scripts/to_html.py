#!/usr/bin/env python3
"""tickets.md -> interactive zoomable graph (Cytoscape.js + dagre).

Usage: to_html.py TREE.md [--open] [--watch]
  writes TREE.view.html (page, from view.html) + TREE.view.js (data) next to TREE.md
  --open   open the page in the default browser
  --watch  regenerate the data when TREE.md changes; the open page reloads it within 2 s
Page: scroll = zoom, drag = pan, click = details panel, double-click = collapse/expand,
      toolbar = details on nodes, tasks on/off, LR/TD, status filter, search.
Prints one summary line + lint warnings only.
"""
import hashlib, json, sys, textwrap, time, webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tree import DETAILS, ICON, LEVELS, deps, lint, load, summary, task_count  # noqa: E402


def wrap(s, w):
    return "\n".join(textwrap.wrap(s, w))


def node(it):
    short = wrap(f"{LEVELS[it['kind']]} {ICON[it['status']]} {it['id']} {it['title']}", 34)
    long = short + ("\n" + wrap(it["one"], 44) if it["one"] else "")
    body = [wrap(f"{lbl}: {it['d'][k]}", 44) for k, lbl in DETAILS if it["d"].get(k)]
    if it["blocked"]:
        body.append(wrap(f"🔴 blocked by: {it['blocked']}", 44))
    if body:
        long += "\n" + "─" * 14 + "\n" + "\n".join(body)
    keep = ("id", "kind", "status", "title", "one", "d", "blocked", "parent", "line")
    return dict({k: it[k] for k in keep}, short=short, long=long, tc=task_count(it),
                lvl=LEVELS[it["kind"]], icon=ICON[it["status"]])


def build(src):
    """Return the data object the page reads from window.__TREE__."""
    items = load(src)
    data = dict(src=src.name, summary=summary(items), details=DETAILS,
                nodes=[node(it) for it in items], deps=deps(items), lint=lint(items))
    data["gen"] = hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()[:10]
    return data


def write(src):
    """Write TREE.view.js + TREE.view.html next to src; return the html path."""
    data = build(src)
    js, html = src.with_suffix(".view.js"), src.with_suffix(".view.html")
    js.write_text("window.__TREE__=" + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
    page = (HERE / "view.html").read_text(encoding="utf-8")
    html.write_text(page.replace("__DATA__", js.name).replace("__TITLE__", src.name), encoding="utf-8")
    print(f"{data['summary']}\nview: {html}")
    for w in data["lint"]:
        print("lint:", w)
    return html


def open_page(html):
    webbrowser.open(html.as_uri())


def watch(src):
    last = src.stat().st_mtime
    print("watching… Ctrl-C to stop")
    try:
        while True:
            time.sleep(1)
            try:
                m = src.stat().st_mtime
            except FileNotFoundError:
                continue  # some editors replace the file on save; check again next tick
            if m != last:
                last = m
                try:
                    write(src)
                except SystemExit as e:  # e.g. the file is empty in the middle of a save
                    print(e)
    except KeyboardInterrupt:
        pass


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    args = [a for a in argv if not a.startswith("--")]
    flags = {a for a in argv if a.startswith("--")}
    if not args:
        sys.exit(__doc__)
    src = Path(args[0]).expanduser().resolve()
    html = write(src)
    if "--open" in flags:
        open_page(html)
    if "--watch" in flags:
        watch(src)


if __name__ == "__main__":
    main()
