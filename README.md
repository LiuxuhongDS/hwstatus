# hwstatus

hwstatus scans your course folders for `TODO.md` files and shows, in one
table, which assignments are unfinished, how many items are left, and how close
each due date is. It replaces opening a dozen folders at 11 PM to remember what
you still owe.

## Usage

Install it (Python 3.11+ and [uv](https://docs.astral.sh/uv/)):

```
uv tool install "git+https://github.com/LiuxuhongDS/hwstatus.git"
```

or add it to a project with `uv add "git+https://github.com/LiuxuhongDS/hwstatus.git"`.

Lay out your courses as `courses/<course>/<assignment>/`, and put a `TODO.md` in
each assignment folder. Create one with `init`:

```
hwstatus init ~/courses/dsc190/a09 --due 2026-12-09
```

This writes a `TODO.md` like the following. `- [ ]` is open, `- [x]` is done,
and a `due:` line sets the deadline. Other lines are ignored as notes.

```
# a09

due: 2026-12-09

- [ ] Read the assignment
- [ ] Do the work
- [ ] Submit
```

Then see what is left across all courses:

```
hwstatus ~/courses
```

```
COURSE   ASSIGNMENT  DONE  CODE  DUE               STATUS
econ120  pset3       0/1   0     2026-12-05 (-4d)  overdue
dsc190   a09         1/3   1     2026-12-09 (+0d)  due soon

2 unfinished, 1 overdue
```

`CODE` counts lines containing `TODO` in source files (`.py`, `.R`, `.sql`,
`.qmd`, `.tex`, `.sh`, `.ipynb`) inside that assignment folder, so an assignment
is only "done" when the checklist is finished and no `TODO` comments remain.

Options:

- `-v` lists every open item under its assignment.
- `--all` also shows finished assignments.
- `--soon N` sets the "due soon" window in days (default 3).
- `--json` prints machine-readable output for scripts.
- `--no-code` ignores `TODO` comments in code.
- `--today YYYY-MM-DD` pretends today is another date.

Folders named `archive`, `venv`, `node_modules`, or starting with `.` are
skipped, so you can move last quarter's courses into `archive/`.
