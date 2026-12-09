"""Command-line interface for hwstatus."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from hwstatus import __version__
from hwstatus.core import Assignment, scan

TEMPLATE = """# {name}

due: {due}

- [ ] Read the assignment
- [ ] Do the work
- [ ] Submit
"""

COLORS = {"overdue": "31", "due soon": "33", "pending": "0", "done": "32"}


def _paint(text: str, status: str, color: bool) -> str:
    return f"\033[{COLORS[status]}m{text}\033[0m" if color else text


def format_table(
    assignments: Sequence[Assignment],
    today: date,
    soon_days: int,
    verbose: bool = False,
    color: bool = False,
) -> str:
    """Render assignments as an aligned plain-text table."""
    header = ("COURSE", "ASSIGNMENT", "DONE", "CODE", "DUE", "STATUS")
    rows = []
    for a in assignments:
        due = a.due.isoformat() if a.due else "-"
        if a.due:
            days = (a.due - today).days
            due += f" ({days:+d}d)"
        rows.append(
            (
                a.course,
                a.name,
                f"{a.done}/{a.total}",
                str(a.code_todos),
                due,
                a.status(today, soon_days),
            )
        )
    widths = [max(len(r[i]) for r in [header, *rows]) for i in range(len(header))]
    lines = [
        "  ".join(h.ljust(w) for h, w in zip(header, widths, strict=True)).rstrip()
    ]
    for a, row in zip(assignments, rows, strict=True):
        cells = [c.ljust(w) for c, w in zip(row, widths, strict=True)]
        cells[-1] = _paint(cells[-1], row[-1], color)
        lines.append("  ".join(cells).rstrip())
        if verbose:
            lines += [f"    [ ] {item}" for item in a.open_items]
    return "\n".join(lines)


def to_json(assignments: Sequence[Assignment], today: date, soon_days: int) -> str:
    return json.dumps(
        [
            {
                "course": a.course,
                "assignment": a.name,
                "path": str(a.path),
                "done": a.done,
                "total": a.total,
                "code_todos": a.code_todos,
                "due": a.due.isoformat() if a.due else None,
                "status": a.status(today, soon_days),
                "open_items": a.open_items,
            }
            for a in assignments
        ],
        indent=2,
    )


def cmd_status(args: argparse.Namespace) -> int:
    root = Path(args.root)
    if not root.is_dir():
        print(f"hwstatus: not a directory: {root}", file=sys.stderr)
        return 2
    today = date.fromisoformat(args.today) if args.today else date.today()
    assignments = scan(root, include_code=not args.no_code)
    if not args.all:
        assignments = [a for a in assignments if a.status(today, args.soon) != "done"]
    if args.json:
        print(to_json(assignments, today, args.soon))
        return 0
    if not assignments:
        print("Nothing left to do. Nice.")
        return 0
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    print(format_table(assignments, today, args.soon, args.verbose, color))
    statuses = [a.status(today, args.soon) for a in assignments]
    unfinished = sum(1 for s in statuses if s != "done")
    print(f"\n{unfinished} unfinished, {statuses.count('overdue')} overdue")
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    folder = Path(args.folder)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "TODO.md"
    if target.exists():
        print(f"hwstatus: {target} already exists", file=sys.stderr)
        return 1
    target.write_text(TEMPLATE.format(name=folder.resolve().name, due=args.due))
    print(f"Created {target}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hwstatus",
        description="Summarize what homework is left across your course folders.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    status = sub.add_parser("status", help="show unfinished assignments (default)")
    status.add_argument("root", nargs="?", default=".", help="folder to scan")
    status.add_argument("--all", action="store_true", help="include finished ones")
    status.add_argument("-v", "--verbose", action="store_true", help="list open items")
    status.add_argument("--json", action="store_true", help="machine-readable output")
    status.add_argument("--soon", type=int, default=3, help="'due soon' window, days")
    status.add_argument("--no-code", action="store_true", help="ignore TODOs in code")
    status.add_argument("--today", help="pretend today is YYYY-MM-DD")
    status.set_defaults(func=cmd_status)

    init = sub.add_parser("init", help="create a TODO.md in an assignment folder")
    init.add_argument("folder")
    init.add_argument("--due", default="YYYY-MM-DD", help="due date, YYYY-MM-DD")
    init.set_defaults(func=cmd_init)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args_in = list(sys.argv[1:] if argv is None else argv)
    if not args_in or (args_in[0] not in ("status", "init") and args_in[0][0] != "-"):
        args_in.insert(0, "status")  # `hwstatus` and `hwstatus ~/courses` mean status
    elif args_in[0].startswith("-") and args_in[0] not in ("-h", "--help", "--version"):
        args_in.insert(0, "status")
    args = build_parser().parse_args(args_in)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
