# /// script
# requires-python = ">=3.12"
# dependencies = ["torch", "numpy"]
# ///
"""Run the practice notebooks the way a student does: uv run scripts/check_notebooks.py [name...]

Cells are tagged todo / test / solution. For every exercise the test must fail on the todo cell
(else it checks nothing) and pass on the solution cell. Untagged code cells just run, so the
claims asserted after each experiment are checked too.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "notebooks"


def fails(code, scope):
    try:
        exec(code, scope)
    except Exception:
        return True
    return False


def check(path):
    scope, test, count = {"__name__": "__main__"}, None, 0
    for cell in json.loads(path.read_text())["cells"]:
        if cell["cell_type"] != "code":
            continue
        code = compile("".join(cell["source"]), f"{path.name}:{cell['id']}", "exec")
        tags = cell["metadata"].get("tags", [])
        if "test" in tags:
            test = code
            if not fails(code, scope):
                raise SystemExit(f"{path.name}:{cell['id']}: the test passes on the unsolved exercise")
            continue
        exec(code, scope)
        if "solution" in tags:
            exec(test, scope)
            count += 1
    print(f"{path.name}: {count} exercises ok\n")


for path in sorted(ROOT.glob("*.ipynb")):
    if len(sys.argv) == 1 or path.stem in sys.argv[1:]:
        check(path)
