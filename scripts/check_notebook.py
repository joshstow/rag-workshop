"""Check that workshop.ipynb runs top to bottom without errors.

By default the LLM is mocked (WORKSHOP_MOCK_LLM=1), so no API key is needed
and no requests are sent. The code from each collapsed "Solution" block is
also run, straight after its exercise, so broken solutions are caught too.

The notebook runs in a temporary folder with a copy of sample_notes/, so the
check never leaves files (such as my_notes/) in the repo.

Usage (from the repo root):
    pip install -r requirements-dev.txt
    python scripts/check_notebook.py                 # mocked LLM, with solutions
    python scripts/check_notebook.py --no-solutions  # notebook cells only
    python scripts/check_notebook.py --live          # real API calls (needs GEMINI_API_KEY
                                                     # or GROQ_API_KEY set; uses free-tier quota)
    python scripts/check_notebook.py --save out.ipynb  # keep the executed notebook
"""

import argparse
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

REPO = Path(__file__).resolve().parent.parent
NOTEBOOK = REPO / "workshop.ipynb"
SOLUTION_CODE = re.compile(r"<summary>Solution.*?```python\n(.*?)```", re.DOTALL)
ANSI_COLOURS = re.compile(r"\x1b\[[0-9;]*m")


def add_solution_cells(nb):
    """Insert each solution's Python code as a code cell right after its solution block."""
    cells, added = [], 0
    for cell in nb.cells:
        cells.append(cell)
        if cell.cell_type == "markdown":
            match = SOLUTION_CODE.search(cell.source)
            if match:
                solution = nbformat.v4.new_code_cell(match.group(1))
                solution.metadata["check_notebook"] = "solution"
                cells.append(solution)
                added += 1
    nb.cells = cells
    return added


def describe(nb, index):
    """A short label for a cell: its position and the nearest heading above it."""
    for cell in reversed(nb.cells[: index + 1]):
        if cell.cell_type == "markdown":
            heading = next((line for line in cell.source.splitlines() if line.startswith("#")), None)
            if heading:
                kind = "solution" if nb.cells[index].metadata.get("check_notebook") else "cell"
                return f"{kind} {index} (under '{heading.lstrip('# ').strip()}')"
    return f"cell {index}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--live", action="store_true", help="use the real LLM instead of the mock")
    parser.add_argument("--no-solutions", action="store_true", help="don't run the solution code")
    parser.add_argument("--save", metavar="PATH", help="write the executed notebook here")
    parser.add_argument("--timeout", type=int, default=600, help="seconds allowed per cell (default 600)")
    args = parser.parse_args()

    if args.live:
        if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GROQ_API_KEY")):
            sys.exit("--live needs GEMINI_API_KEY or GROQ_API_KEY in the environment.")
        os.environ.pop("WORKSHOP_MOCK_LLM", None)
    else:
        os.environ["WORKSHOP_MOCK_LLM"] = "1"

    nb = nbformat.read(NOTEBOOK, as_version=4)
    added = 0 if args.no_solutions else add_solution_cells(nb)
    n_code = sum(c.cell_type == "code" for c in nb.cells)
    print(f"Running {NOTEBOOK.name}: {n_code} code cells ({added} of them solutions), "
          f"LLM {'LIVE' if args.live else 'mocked'}")

    with tempfile.TemporaryDirectory(prefix="check_notebook_") as workdir:
        shutil.copytree(REPO / "sample_notes", Path(workdir) / "sample_notes")
        client = NotebookClient(nb, timeout=args.timeout, kernel_name="python3",
                                resources={"metadata": {"path": workdir}})
        start = time.time()
        failed = None
        try:
            client.execute()
        except CellExecutionError as error:
            failed = error
        elapsed = time.time() - start

    if args.save:
        nbformat.write(nb, args.save)
        print(f"Executed notebook saved to {args.save}")

    if failed:
        index = next((i for i, c in enumerate(nb.cells) if c.cell_type == "code"
                      and any(o.get("output_type") == "error" for o in c.get("outputs", []))), None)
        where = describe(nb, index) if index is not None else "unknown cell"
        print(f"\nFAILED in {where} after {elapsed:.0f}s")
        print(f"{failed.ename}: {failed.evalue}\n")
        print(ANSI_COLOURS.sub("", str(failed))[-2000:])
        sys.exit(1)

    print(f"OK: every cell ran without errors in {elapsed:.0f}s.")


if __name__ == "__main__":
    main()
