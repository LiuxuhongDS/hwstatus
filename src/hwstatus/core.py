"""Scan a directory tree for homework TODO files and summarize them."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

TODO_FILENAMES = {"todo.md", "todo.txt", "todo"}
CODE_SUFFIXES = {".py", ".r", ".sql", ".qmd", ".rmd", ".tex", ".sh", ".ipynb"}
SKIP_DIRS = {"node_modules", "__pycache__", "archive", "venv"}

_BULLET = re.compile(r"^\s*[-*]\s+(?:\[(?P<mark>[ xX])\]\s+)?(?P<text>\S.*)$")
_DUE = re.compile(r"^\s*(?:due|deadline)\s*:\s*(?P<date>\d{4}-\d{2}-\d{2})\s*$", re.I)
_CODE_TODO = re.compile(r"\bTODO\b")


@dataclass
class Assignment:
    """One folder that contains a TODO file."""

    course: str
    name: str
    path: Path
    done: int = 0
    open_items: list[str] = field(default_factory=list)
    code_todos: int = 0
    due: date | None = None

    @property
    def total(self) -> int:
        return self.done + len(self.open_items)

    @property
    def pending(self) -> int:
        return len(self.open_items) + self.code_todos

    def status(self, today: date, soon_days: int = 3) -> str:
        """Return one of: done, overdue, due soon, pending."""
        if self.pending == 0:
            return "done"
        if self.due is not None:
            days_left = (self.due - today).days
            if days_left < 0:
                return "overdue"
            if days_left <= soon_days:
                return "due soon"
        return "pending"


def parse_todo(text: str) -> tuple[int, list[str], date | None]:
    """Parse a TODO file into (done count, open items, due date).

    Bullets with ``[x]`` count as done. Bullets with ``[ ]`` or no checkbox
    count as open. A line like ``due: 2026-12-09`` sets the due date. Every
    other line is treated as a note and ignored.
    """
    done = 0
    open_items: list[str] = []
    due: date | None = None
    for line in text.splitlines():
        due_match = _DUE.match(line)
        if due_match:
            try:
                due = date.fromisoformat(due_match["date"])
            except ValueError:
                pass
            continue
        bullet = _BULLET.match(line)
        if not bullet:
            continue
        if bullet["mark"] in ("x", "X"):
            done += 1
        else:
            open_items.append(bullet["text"].strip())
    return done, open_items, due


def _walk(top: Path) -> list[tuple[Path, list[str], list[str]]]:
    """os.walk that prunes hidden and skipped directories."""
    found = []
    for dirpath, dirnames, filenames in os.walk(top):
        dirnames[:] = sorted(
            d for d in dirnames if not d.startswith(".") and d not in SKIP_DIRS
        )
        found.append((Path(dirpath), dirnames, filenames))
    return found


def count_code_todos(folder: Path) -> int:
    """Count lines containing the word TODO in source files under folder."""
    total = 0
    for dirpath, _, filenames in _walk(folder):
        if dirpath != folder and any(f.lower() in TODO_FILENAMES for f in filenames):
            continue  # a nested assignment reports its own TODOs
        for filename in filenames:
            if Path(filename).suffix.lower() not in CODE_SUFFIXES:
                continue
            try:
                text = (dirpath / filename).read_text(errors="ignore")
            except OSError:
                continue
            total += sum(1 for line in text.splitlines() if _CODE_TODO.search(line))
    return total


def scan(root: Path, include_code: bool = True) -> list[Assignment]:
    """Find every folder under root with a TODO file and parse it.

    The first path component under root is the course name, the rest is the
    assignment name. A TODO file directly in root is reported under ``.``.
    """
    root = root.resolve()
    assignments: list[Assignment] = []
    for folder, _, filenames in _walk(root):
        todo_files = sorted(f for f in filenames if f.lower() in TODO_FILENAMES)
        if not todo_files:
            continue
        done = 0
        open_items: list[str] = []
        due: date | None = None
        for filename in todo_files:
            text = (folder / filename).read_text(errors="ignore")
            file_done, file_open, file_due = parse_todo(text)
            done += file_done
            open_items += file_open
            due = file_due or due
        parts = folder.relative_to(root).parts
        if not parts:
            course, name = ".", root.name
        elif len(parts) == 1:
            course, name = parts[0], parts[0]
        else:
            course, name = parts[0], "/".join(parts[1:])
        assignments.append(
            Assignment(
                course=course,
                name=name,
                path=folder,
                done=done,
                open_items=open_items,
                code_todos=count_code_todos(folder) if include_code else 0,
                due=due,
            )
        )
    return sorted(
        assignments,
        key=lambda a: (a.due is None, a.due or date.max, a.course, a.name),
    )
