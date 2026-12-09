# hwstatus

**A command-line tool that answers "what homework do I still owe?"**

[GitHub repository](https://github.com/LiuxuhongDS/hwstatus)

## What it is, and what problem it solves

Every quarter I end up with a folder per course and a folder per assignment,
and the state of each one lives in my head. Before a deadline I would open
folder after folder to remember what was left.

`hwstatus` scans those folders for a small `TODO.md` file in each assignment,
adds up open and finished items, also counts `TODO` comments left in the code,
and prints one table sorted by due date. Overdue and due-soon assignments are
flagged in color.

## Install

You need Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```
uv tool install "git+https://github.com/LiuxuhongDS/hwstatus.git"
```

To add it to a uv project instead:

```
uv add "git+https://github.com/LiuxuhongDS/hwstatus.git"
```

## How to use it

Organize your folders as `courses/<course>/<assignment>/`. Create a checklist
for an assignment:

```
hwstatus init ~/courses/dsc190/a09 --due 2026-12-09
```

The generated `TODO.md`:

```
# a09

due: 2026-12-09

- [ ] Read the assignment
- [ ] Do the work
- [ ] Submit
```

Check items off by changing `[ ]` to `[x]`. Then see everything that is left:

```
hwstatus ~/courses
```

```
COURSE   ASSIGNMENT  DONE  CODE  DUE               STATUS
econ120  pset3       0/1   0     2026-12-05 (-4d)  overdue
dsc190   a09         1/3   1     2026-12-09 (+0d)  due soon

2 unfinished, 1 overdue
```

Add `-v` to list the open items under each assignment:

```
hwstatus ~/courses -v
```

```
COURSE   ASSIGNMENT  DONE  CODE  DUE               STATUS
econ120  pset3       0/1   0     2026-12-05 (-4d)  overdue
    [ ] problem 4
dsc190   a09         1/3   1     2026-12-09 (+0d)  due soon
    [ ] write README
    [ ] submit
```

Use `--json` to feed the result into other scripts:

```
hwstatus ~/courses --json
```

### All options

| Option | Meaning |
| --- | --- |
| `-v`, `--verbose` | list every open item |
| `--all` | include finished assignments |
| `--soon N` | "due soon" window in days (default 3) |
| `--json` | machine-readable output |
| `--no-code` | ignore `TODO` comments in source files |
| `--today YYYY-MM-DD` | pretend today is another date |

Folders named `archive`, `venv`, `node_modules`, or starting with `.` are
skipped, so last quarter's courses can be moved into `archive/` and disappear
from the report.

## Source

The code, tests and history are at
[github.com/LiuxuhongDS/hwstatus](https://github.com/LiuxuhongDS/hwstatus).
