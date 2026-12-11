"""tickets.md format: parse a discovery tree and lint it.

This file is the single source of truth for the format. To add a detail key
(for example `> risk: ...`), add one row to DETAILS. The parser, the lint,
the Mermaid view and the HTML view all read it from here.
"""
import re

LEVELS = {"E": "🏔️", "S": "📘", "T": "▫️"}  # epic, story, task
STATUS = {"🟢": "done", "🟡": "doing", "🔴": "blocked", "⚪": "todo"}
ICON = {v: k for k, v in STATUS.items()}
BOX = {"x": "done", "~": "doing", "!": "blocked", " ": "todo"}  # fallback when no status emoji

# (key, label) of the `> key: value` lines under an item, in display order.
DETAILS = [
    ("scope", "🎯 scope"),
    ("not", "🚫 not"),
    ("invariant", "🔒 invariant"),
    ("dod", "✅ dod"),
]
KEYS = "|".join(k for k, _ in DETAILS)

ITEM = re.compile(
    r"^(?P<ind> *)- \[(?P<box>.)\]\s*(?:(?:🏔️|🏔|📘|▫️|▫)\s*)?(?:(?P<st>[🟢🟡🔴⚪])\ufe0f?\s*)?"
    r"(?:\*\*)?(?P<id>[EST][\d.]+)\s+(?P<rest>.*)$"
)
DETAIL = re.compile(rf"^ *> *(?P<k>{KEYS})\s*:\s*(?P<v>.*)$", re.I)
INLINE = re.compile(rf"\s+·\s+(?=(?:{KEYS})\s*:)", re.I)  # "scope: a · not: b"
ID_REF = re.compile(r"\b[EST]\d+(?:\.\d+)*\b")


def parse(text):
    """Return a flat list of item dicts; each has parent id, kids, and details `d`."""
    items, stack, last = [], [], None
    for n, line in enumerate(text.splitlines(), 1):
        d = DETAIL.match(line)
        if d and last:
            k, v = d["k"].lower(), d["v"]
            first, *more = INLINE.split(v)
            last["d"][k] = first.strip()
            for part in more:
                k2, _, v2 = part.partition(":")
                last["d"][k2.strip().lower()] = v2.strip()
            continue
        m = ITEM.match(line)
        if not m:
            continue
        iid, rest = m["id"].rstrip("."), m["rest"]
        blocked = rest.split("blocked by:", 1)[1].strip() if "blocked by:" in rest else ""
        rest = re.split(r"\s+—\s+blocked by:", rest)[0]
        title, _, one = rest.partition(" — ")
        it = dict(id=iid, kind=iid[0], title=title.replace("**", "").strip(), one=one.strip(),
                  status=STATUS.get(m["st"]) or BOX.get(m["box"], "todo"), box=m["box"],
                  blocked=blocked, ind=len(m["ind"]), line=n, kids=[], d={})
        while stack and stack[-1]["ind"] >= it["ind"]:
            stack.pop()
        it["parent"] = stack[-1]["id"] if stack else None
        if stack:
            stack[-1]["kids"].append(it)
        stack.append(it)
        items.append(it)
        last = it
    return items


def lint(items):
    """Return a list of warnings: status consistency and missing dod on stories."""
    w = []
    for it in items:
        at = f"L{it['line']} {it['id']}:"
        kids = it["kids"]
        if it["box"] == "x" and it["status"] != "done":
            w.append(f"{at} [x] but status {it['status']}")
        if it["box"] != "x" and it["status"] == "done":
            w.append(f"{at} 🟢 but box not [x]")
        if it["status"] == "blocked" and not it["blocked"]:
            w.append(f"{at} 🔴 without 'blocked by:'")
        if kids and it["status"] == "done" and any(c["status"] != "done" for c in kids):
            w.append(f"{at} 🟢 but has open children")
        if kids and it["status"] == "todo" and any(c["status"] in ("doing", "done") for c in kids):
            w.append(f"{at} ⚪ but children started")
        if it["kind"] == "S" and "dod" not in it["d"]:
            w.append(f"{at} story without dod")
    return w


def deps(items):
    """Return sorted (blocker, blocked) id pairs from `blocked by:` refs to known ids."""
    ids = {it["id"] for it in items}
    return sorted({(r, it["id"]) for it in items for r in ID_REF.findall(it["blocked"]) if r in ids})


def task_count(it):
    """'2/5 tasks · 1 🔴' for an item with task children, else ''."""
    tk = [c for c in it["kids"] if c["kind"] == "T"]
    if not tk:
        return ""
    done = sum(c["status"] == "done" for c in tk)
    b = sum(c["status"] == "blocked" for c in tk)
    return f"{done}/{len(tk)} tasks" + (f" · {b} 🔴" if b else "")


def summary(items):
    cnt = {k: sum(i["status"] == k for i in items) for k in ICON}
    kinds = {k: sum(i["kind"] == k for i in items) for k in LEVELS}
    return (f"{kinds['E']} epics · {kinds['S']} stories · {kinds['T']} tasks | "
            f"🟢 {cnt['done']} 🟡 {cnt['doing']} 🔴 {cnt['blocked']} ⚪ {cnt['todo']}")


def load(path):
    """Parse a file; exit with a message if it holds no items."""
    items = parse(path.read_text(encoding="utf-8"))
    if not items:
        raise SystemExit(f"no tree items found in {path}")
    return items
