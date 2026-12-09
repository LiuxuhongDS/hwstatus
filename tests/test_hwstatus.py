import json
from datetime import date
from pathlib import Path

import pytest

from hwstatus.cli import main
from hwstatus.core import parse_todo, scan

TODAY = date(2026, 12, 9)


def make(root: Path, rel: str, todo: str, code: str = "") -> Path:
    folder = root / rel
    folder.mkdir(parents=True)
    (folder / "TODO.md").write_text(todo)
    if code:
        (folder / "main.py").write_text(code)
    return folder


def test_parse_todo_counts_and_due() -> None:
    text = "# HW\ndue: 2026-12-11\n\n- [x] a\n- [ ] b\n* c\nsome note\n"
    done, open_items, due = parse_todo(text)
    assert done == 1
    assert open_items == ["b", "c"]
    assert due == date(2026, 12, 11)


def test_parse_todo_ignores_bad_date() -> None:
    assert parse_todo("due: 2026-13-45\n- [ ] x\n")[2] is None


def test_scan_groups_by_course_and_sorts_by_due(tmp_path: Path) -> None:
    make(tmp_path, "dsc190/a08", "due: 2026-12-20\n- [ ] x\n")
    make(tmp_path, "econ120/pset3", "due: 2026-12-10\n- [ ] y\n")
    make(tmp_path, "misc/nodate", "- [ ] z\n")
    result = scan(tmp_path)
    assert [(a.course, a.name) for a in result] == [
        ("econ120", "pset3"),
        ("dsc190", "a08"),
        ("misc", "nodate"),
    ]


def test_status_values(tmp_path: Path) -> None:
    make(tmp_path, "c/late", "due: 2026-12-01\n- [ ] x\n")
    make(tmp_path, "c/soon", "due: 2026-12-11\n- [ ] x\n")
    make(tmp_path, "c/later", "due: 2026-12-30\n- [ ] x\n")
    make(tmp_path, "c/done", "due: 2026-12-01\n- [x] x\n")
    got = {a.name: a.status(TODAY) for a in scan(tmp_path)}
    assert got == {
        "late": "overdue",
        "soon": "due soon",
        "later": "pending",
        "done": "done",
    }


def test_code_todos_make_a_finished_checklist_pending(tmp_path: Path) -> None:
    make(tmp_path, "c/hw", "- [x] x\n", code="x = 1  # TODO fix\n")
    (a,) = scan(tmp_path)
    assert a.code_todos == 1
    assert a.status(TODAY) == "pending"
    (b,) = scan(tmp_path, include_code=False)
    assert b.status(TODAY) == "done"


def test_hidden_and_archive_dirs_are_skipped(tmp_path: Path) -> None:
    make(tmp_path, "c/hw", "- [ ] x\n")
    make(tmp_path, "archive/old", "- [ ] x\n")
    make(tmp_path, ".git/stuff", "- [ ] x\n")
    assert [a.name for a in scan(tmp_path)] == ["hw"]


def test_cli_table_and_default_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    make(tmp_path, "dsc190/final", "due: 2026-12-09\n- [x] a\n- [ ] b\n")
    assert main([str(tmp_path), "--today", "2026-12-09"]) == 0
    out = capsys.readouterr().out
    assert "dsc190" in out and "1/2" in out and "due soon" in out
    assert "1 unfinished, 0 overdue" in out


def test_cli_json_and_all(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    make(tmp_path, "c/done", "- [x] a\n")
    assert main(["status", str(tmp_path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []
    assert main(["status", str(tmp_path), "--json", "--all"]) == 0
    (item,) = json.loads(capsys.readouterr().out)
    assert item["status"] == "done"


def test_cli_nothing_left(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["status", str(tmp_path)]) == 0
    assert "Nothing left" in capsys.readouterr().out


def test_cli_missing_dir_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["status", str(tmp_path / "nope")]) == 2
    assert "not a directory" in capsys.readouterr().err


def test_init_creates_template_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "dsc190" / "a09"
    assert main(["init", str(folder), "--due", "2026-12-15"]) == 0
    assert "due: 2026-12-15" in (folder / "TODO.md").read_text()
    assert main(["init", str(folder)]) == 1
    (a,) = scan(tmp_path)
    assert a.due == date(2026, 12, 15) and len(a.open_items) == 3


def test_summary_line_ignores_finished_when_listing_all(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    make(tmp_path, "c/done", "- [x] a\n")
    make(tmp_path, "c/late", "due: 2026-12-01\n- [ ] a\n")
    assert main(["status", str(tmp_path), "--all", "--today", "2026-12-09"]) == 0
    assert "1 unfinished, 1 overdue" in capsys.readouterr().out
