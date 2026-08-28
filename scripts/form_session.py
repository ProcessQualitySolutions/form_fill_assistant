#!/usr/bin/env python3
"""Form-fill session state: previous forms + the draft entry, in one dict.

Stdlib only. Usable as a CLI or imported as a module.

The session is a plain dict persisted as JSON, so a partially filled form can
be saved and resumed later WITHOUT re-fetching the previous submissions:

    {
      "form_type": "hydro_test_report",
      "created": "2026-08-27T10:15:00",
      "updated": "2026-08-27T10:42:11",
      "previous": [ {..oldest..}, {...}, {..newest..} ],   # up to 3
      "draft": { "field": "value", ... },
      "notes": []
    }

CLI:
  # 1) Start a session from up to 3 previous-form JSON files (each a flat
  #    dict of field -> value, or {"fields": {...}} which is unwrapped)
  python form_session.py new --state session.json --form-type hydro_test \
      prev_oldest.json prev_mid.json prev_newest.json

  # 2) Set / unset draft fields as the user provides them
  python form_session.py set --state session.json weld_no=W-104 grade=A106
  python form_session.py unset --state session.json grade

  # 3) Preview: previous forms + draft side by side
  #    (always previous columns + "New entry"; 4 columns when 3 previous exist)
  python form_session.py preview --state session.json            # markdown
  python form_session.py preview --state session.json --html t.html

  # 4) Inspect the raw dict / just the draft
  python form_session.py show --state session.json
  python form_session.py draft --state session.json

Resuming later is simply pointing any command at the saved --state file.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from datetime import datetime
from pathlib import Path

NEW_COL = "New entry"


# ---------------------------------------------------------------- library --

def _unwrap(form) -> dict:
    """Accept a flat field dict or a wrapper with a 'fields'/'data' key."""
    if isinstance(form, dict):
        for key in ("fields", "data", "values"):
            if key in form and isinstance(form[key], dict):
                return form[key]
    return form if isinstance(form, dict) else {}


def new_session(form_type: str, previous_forms: list[dict]) -> dict:
    """Build a session dict from up to 3 previous forms (oldest first)."""
    now = datetime.now().isoformat(timespec="seconds")
    return {
        "form_type": form_type,
        "created": now,
        "updated": now,
        "previous": [_unwrap(f) for f in previous_forms[-3:]],
        "draft": {},
        "notes": [],
    }


def save_state(session: dict, path: Path) -> None:
    session["updated"] = datetime.now().isoformat(timespec="seconds")
    path.write_text(json.dumps(session, indent=2, ensure_ascii=False, default=str) + "\n",
                    encoding="utf-8")


def load_state(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def field_order(session: dict) -> list[str]:
    """All field names: draft order first, then previous-form fields (newest
    form's ordering wins for fields the draft doesn't have yet)."""
    seen: dict[str, None] = {}
    for name in session.get("draft", {}):
        seen.setdefault(name)
    for prev in reversed(session.get("previous", [])):
        for name in prev:
            seen.setdefault(name)
    return list(seen)


def _fmt(value) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def table_rows(session: dict) -> tuple[list[str], list[list[str]]]:
    """Header + rows for the comparison table: one row per field, one column
    per previous form (oldest -> newest) plus the draft. With 3 previous
    forms that is 4 value columns."""
    previous = session.get("previous", [])
    n = len(previous)
    header = ["Field"] + [f"Prev {n - i}" for i in range(n)] + [NEW_COL]
    rows = []
    for name in field_order(session):
        row = [name]
        row += [_fmt(prev.get(name)) for prev in previous]
        row.append(_fmt(session.get("draft", {}).get(name)))
        rows.append(row)
    return header, rows


def markdown_table(session: dict) -> str:
    header, rows = table_rows(session)
    esc = lambda cell: cell.replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(esc(c) for c in header) + " |",
             "|" + "|".join("---" for _ in header) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(esc(c) for c in row) + " |")
    return "\n".join(lines)


def html_table(session: dict) -> str:
    """Self-contained HTML fragment (theme-aware, artifact-ready)."""
    header, rows = table_rows(session)
    out = ["<style>",
           ".ffa-wrap{overflow-x:auto}",
           ".ffa{border-collapse:collapse;font:14px system-ui,sans-serif;min-width:100%}",
           ".ffa th,.ffa td{border:1px solid #8884;padding:6px 10px;text-align:left;vertical-align:top}",
           ".ffa th{background:#8882}",
           ".ffa td:last-child,.ffa th:last-child{font-weight:600}",
           ".ffa td:first-child{font-weight:600;white-space:nowrap}",
           "</style>",
           f"<h3>{html.escape(str(session.get('form_type', 'form')))} "
           f"&mdash; previous submissions vs. new entry</h3>",
           '<div class="ffa-wrap"><table class="ffa">',
           "<tr>" + "".join(f"<th>{html.escape(c)}</th>" for c in header) + "</tr>"]
    for row in rows:
        out.append("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in row) + "</tr>")
    out.append("</table></div>")
    return "\n".join(out)


# -------------------------------------------------------------------- CLI --

def _read_json(path: str):
    if path == "-":
        return json.load(sys.stdin)
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new", help="start a session from previous-form JSON files")
    p.add_argument("previous", nargs="*",
                   help="up to 3 previous-form JSON files, oldest first ('-' = stdin)")
    p.add_argument("--form-type", required=True)
    p.add_argument("--state", required=True, type=Path)

    p = sub.add_parser("set", help="set draft fields (name=value ...)")
    p.add_argument("pairs", nargs="+", metavar="name=value")
    p.add_argument("--state", required=True, type=Path)

    p = sub.add_parser("unset", help="remove draft fields")
    p.add_argument("names", nargs="+")
    p.add_argument("--state", required=True, type=Path)

    p = sub.add_parser("preview", help="print comparison table (markdown; --html for HTML)")
    p.add_argument("--state", required=True, type=Path)
    p.add_argument("--html", type=Path, help="write an HTML fragment here instead")

    p = sub.add_parser("show", help="dump the whole session dict")
    p.add_argument("--state", required=True, type=Path)

    p = sub.add_parser("draft", help="dump only the draft fields")
    p.add_argument("--state", required=True, type=Path)

    args = ap.parse_args(argv)

    if args.cmd == "new":
        if len(args.previous) > 3:
            ap.error("at most 3 previous forms")
        session = new_session(args.form_type, [_read_json(f) for f in args.previous])
        save_state(session, args.state)
        print(f"Session for '{args.form_type}' with {len(session['previous'])} "
              f"previous form(s) saved to {args.state}")
        return 0

    session = load_state(args.state)

    if args.cmd == "set":
        for pair in args.pairs:
            if "=" not in pair:
                ap.error(f"expected name=value, got {pair!r}")
            name, value = pair.split("=", 1)
            session["draft"][name] = value
        save_state(session, args.state)
        print(f"Draft now has {len(session['draft'])} field(s).")
    elif args.cmd == "unset":
        for name in args.names:
            session["draft"].pop(name, None)
        save_state(session, args.state)
        print(f"Draft now has {len(session['draft'])} field(s).")
    elif args.cmd == "preview":
        if args.html:
            args.html.write_text(html_table(session), encoding="utf-8")
            print(f"Wrote {args.html}")
        else:
            print(markdown_table(session))
    elif args.cmd == "show":
        print(json.dumps(session, indent=2, ensure_ascii=False))
    elif args.cmd == "draft":
        print(json.dumps(session.get("draft", {}), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
