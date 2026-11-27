"""Check that workshop.ipynb runs top to bottom without errors.

By default the LLM is mocked (WORKSHOP_MOCK_LLM=1), so no API key is needed
and no requests are sent. The code from each collapsed "Solution" block is
also run, straight after its exercise, so broken solutions are caught too.

--rocket runs only the 🚀 path (the cells a student must run to get a working
assistant, skipping every exercise) and then checks that ask(MY_QUESTION)
answers with cited sources. A 🚀 in a markdown heading marks the code cells
after it, up to the next markdown cell.

The notebook runs in a temporary folder with a copy of sample_notes/, so the
check never leaves files (such as my_notes/) in the repo.

Usage (from the repo root):
    pip install -r requirements-dev.txt
    python scripts/check_notebook.py                 # mocked LLM, with solutions
    python scripts/check_notebook.py --no-solutions  # notebook cells only
    python scripts/check_notebook.py --rocket        # only the 🚀 path, then check ask()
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
ROCKET_HEADING = re.compile(r"^#{1,6} .*🚀", re.MULTILINE)

# Appended after the 🚀 cells: the path must end with a working, citing ask().
ROCKET_CHECK = """\
answer = ask(MY_QUESTION)
assert isinstance(answer, str) and answer.strip(), "ask() returned no answer"
results = search(MY_QUESTION)
assert len(results) == TOP_K, f"search() returned {len(results)} chunks, expected {TOP_K}"
citations = [cite(r) for r in results]
assert all(c.startswith("[") and c.endswith("]") for c in citations), citations
print("ROCKET PATH OK:", len(chunks), "chunks indexed; top source", citations[0])
"""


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


def keep_rocket_path(nb):
    """Keep markdown and only the code cells under a 🚀 heading; then add the ask() check."""
    cells, kept, marked = [], 0, False
    for cell in nb.cells:
        if cell.cell_type == "markdown":
            marked = bool(ROCKET_HEADING.search(cell.source))
            cells.append(cell)
        elif marked:
            cells.append(cell)
            kept += 1
    if not kept:
        sys.exit("No 🚀 cells found: is there a 🚀 in the headings?")
    check = nbformat.v4.new_code_cell(ROCKET_CHECK)
    check.metadata["check_notebook"] = "rocket check"
    cells.append(check)
    nb.cells = cells
    return kept


def describe(nb, index):
    """A short label for a cell: its position and the nearest heading above it."""
    for cell in reversed(nb.cells[: index + 1]):
        if cell.cell_type == "markdown":
            headings = [line for line in cell.source.splitlines() if line.startswith("#")]
            heading = headings[-1] if headings else None  # the closest heading to the cell
            if heading:
                kind = nb.cells[index].metadata.get("check_notebook", "cell")
                return f"{kind} {index} (under '{heading.lstrip('# ').strip()}')"
    return f"cell {index}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--live", action="store_true", help="use the real LLM instead of the mock")
    parser.add_argument("--no-solutions", action="store_true", help="don't run the solution code")
    parser.add_argument("--rocket", action="store_true",
                        help="run only the 🚀 path (no exercises or solutions), then check ask() works")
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
    llm = "LIVE" if args.live else "mocked"
    if args.rocket:
        kept = keep_rocket_path(nb)
        print(f"Running {NOTEBOOK.name}, 🚀 path only: {kept} code cells + the ask() check, LLM {llm}")
    else:
        added = 0 if args.no_solutions else add_solution_cells(nb)
        n_code = sum(c.cell_type == "code" for c in nb.cells)
        print(f"Running {NOTEBOOK.name}: {n_code} code cells ({added} of them solutions), LLM {llm}")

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

    if args.rocket:
        print(ANSI_COLOURS.sub("", "".join(o.get("text", "") for o in nb.cells[-1].outputs)).strip().splitlines()[-1])
    print(f"OK: every cell ran without errors in {elapsed:.0f}s.")


if __name__ == "__main__":
    main()
