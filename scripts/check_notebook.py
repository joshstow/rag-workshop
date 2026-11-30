"""Check that workshop.ipynb runs top to bottom without errors, in three modes.

By default the LLM is mocked (WORKSHOP_MOCK_LLM=1), so no API key is needed
and no requests are sent.

Modes (--mode):
  solutions  (default) Every exercise is filled in with its solution, then
             everything runs, and every ✅ check must print "✅".
  untouched  Every exercise is left exactly as students first see it (blanks
             and all). Everything must still run, thanks to the fallbacks, and
             ask(MY_QUESTION) must answer with cited sources.
  rocket     Only the 🚀 cells run (exercises untouched); then ask(MY_QUESTION)
             must answer with cited sources.

How cells are marked (in the cell's metadata, under "workshop"):
  {"role": "build", "name": "search"}      a ✏️ 🟢 build cell. In solutions mode
                                           its code is replaced by the first
                                           collapsed "Solution" block after it.
  {"role": "check"}                        a ✅ check cell (output must contain ✅
                                           in solutions mode).
  {"role": "challenge", "name": "search"}  a 🔵 challenge stub. In solutions mode
                                           it becomes the build solution with the
                                           same name, followed by the stub's own
                                           check line (the last line starting with
                                           "check_"); its output must contain ✅.
A collapsed "Solution" block with no build cell waiting for it (e.g. an ⭐
exercise) is run as an extra cell straight after it, so broken solutions are
caught too. A 🚀 in a markdown heading marks the code cells after it, up to the
next markdown cell, as the 🚀 path.

The notebook runs in a temporary folder with a copy of sample_notes/, so the
check never leaves files (such as my_notes/) in the repo.

Usage (from the repo root):
    pip install -r requirements-dev.txt
    python scripts/check_notebook.py                     # solutions mode, mocked LLM
    python scripts/check_notebook.py --mode untouched    # every exercise left blank
    python scripts/check_notebook.py --mode rocket       # only the 🚀 path, then check ask()
    python scripts/check_notebook.py --all               # all three modes, one after another
    python scripts/check_notebook.py --live              # real API calls (needs GEMINI_API_KEY
                                                         # or GROQ_API_KEY set; uses free-tier quota)
    python scripts/check_notebook.py --notebook draft.ipynb   # check another notebook
    python scripts/check_notebook.py --save out.ipynb    # keep the executed notebook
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
MODES = ("solutions", "untouched", "rocket")
SOLUTION_CODE = re.compile(r"<summary>Solution.*?```python\n(.*?)```", re.DOTALL)
ANSI_COLOURS = re.compile(r"\x1b\[[0-9;]*m")
ROCKET_HEADING = re.compile(r"^#{1,6} .*🚀", re.MULTILINE)

# Appended at the end in untouched and rocket modes: the notebook must end with
# a working, citing ask(), however many exercises were left blank.
ASK_CHECK = """\
answer = ask(MY_QUESTION)
assert isinstance(answer, str) and answer.strip(), "ask() returned no answer"
results = search(MY_QUESTION)
assert len(results) == TOP_K, f"search() returned {len(results)} chunks, expected {TOP_K}"
citations = [cite(r) for r in results]
assert all(c.startswith("[") and c.endswith("]") for c in citations), citations
print("ASK OK:", len(chunks), "chunks indexed; top source", citations[0])
"""


def role(cell):
    return cell.metadata.get("workshop", {}).get("role")


def output_text(cell):
    text = "".join(o.get("text", "") for o in cell.get("outputs", []))
    for o in cell.get("outputs", []):
        text += "".join(o.get("data", {}).get("text/plain", ""))
    return ANSI_COLOURS.sub("", text)


def check_line(source):
    """The stub's own check call: its last line that starts with check_."""
    lines = [line for line in source.splitlines() if line.startswith("check_")]
    return lines[-1] if lines else ""


def fill_solutions(nb):
    """Replace build cells (and challenge stubs) with their solutions; run other solutions as extra cells."""
    cells, pending, solutions, filled, extra = [], None, {}, 0, 0
    for cell in nb.cells:
        cells.append(cell)
        if cell.cell_type == "code" and role(cell) == "build":
            pending = cell
        elif cell.cell_type == "markdown":
            match = SOLUTION_CODE.search(cell.source)
            if not match:
                continue
            code = match.group(1)
            if pending is not None:
                pending.source = code
                solutions[pending.metadata["workshop"]["name"]] = code
                pending, filled = None, filled + 1
            else:
                solution = nbformat.v4.new_code_cell(code)
                solution.metadata["check_notebook"] = "solution"
                cells.append(solution)
                extra += 1
    if pending is not None:
        sys.exit(f"Build cell {pending.metadata['workshop']['name']!r} has no Solution block after it.")
    for cell in cells:
        if cell.cell_type == "code" and role(cell) == "challenge":
            name = cell.metadata["workshop"]["name"]
            if name not in solutions:
                sys.exit(f"Challenge {name!r} has no build solution with the same name.")
            cell.source = solutions[name] + "\n" + check_line(cell.source)
            filled += 1
    nb.cells = cells
    return filled, extra


def keep_rocket_path(nb):
    """Keep markdown and only the code cells under a 🚀 heading."""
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
    nb.cells = cells
    return kept


def describe(nb, index):
    """A short label for a cell: its position and the nearest heading above it."""
    kind = nb.cells[index].metadata.get("check_notebook") or role(nb.cells[index]) or "cell"
    for cell in reversed(nb.cells[: index + 1]):
        if cell.cell_type == "markdown":
            headings = [line for line in cell.source.splitlines() if line.startswith("#")]
            if headings:
                return f"{kind} {index} (under '{headings[-1].lstrip('# ').strip()}')"
    return f"{kind} {index}"


def run(mode, args):
    """Run the notebook in one mode. Returns True if it passed."""
    nb = nbformat.read(args.notebook, as_version=4)
    llm = "LIVE" if args.live else "mocked"
    if mode == "solutions":
        filled, extra = fill_solutions(nb)
        detail = f"{filled} exercises filled with solutions, {extra} extra solution cells"
    elif mode == "rocket":
        detail = f"🚀 path only: {keep_rocket_path(nb)} code cells"
    else:
        detail = "every exercise left as its skeleton"
    if mode in ("untouched", "rocket"):
        check = nbformat.v4.new_code_cell(ASK_CHECK)
        check.metadata["check_notebook"] = "ask() check"
        nb.cells.append(check)
    n_code = sum(c.cell_type == "code" for c in nb.cells)
    print(f"\n[{mode}] Running {Path(args.notebook).name}: {n_code} code cells ({detail}), LLM {llm}")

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
        save = args.save if len(args.modes) == 1 else f"{Path(args.save).with_suffix('')}_{mode}.ipynb"
        nbformat.write(nb, save)
        print(f"Executed notebook saved to {save}")

    if failed:
        index = next((i for i, c in enumerate(nb.cells) if c.cell_type == "code"
                      and any(o.get("output_type") == "error" for o in c.get("outputs", []))), None)
        where = describe(nb, index) if index is not None else "unknown cell"
        print(f"FAILED in {where} after {elapsed:.0f}s")
        print(f"{failed.ename}: {failed.evalue}\n")
        print(ANSI_COLOURS.sub("", str(failed))[-2000:])
        return False

    # In solutions mode every check (including the challenge cells) must pass.
    if mode == "solutions":
        not_passed = [i for i, c in enumerate(nb.cells) if c.cell_type == "code"
                      and role(c) in ("check", "challenge") and "✅" not in output_text(c)]
        if not_passed:
            print(f"FAILED: {len(not_passed)} check(s) didn't print ✅ with the solutions filled in:")
            for i in not_passed:
                print(f"  {describe(nb, i)}: {output_text(nb.cells[i]).strip()[:300]!r}")
            return False
        n_checks = sum(c.cell_type == "code" and role(c) in ("check", "challenge") for c in nb.cells)
        print(f"All {n_checks} checks printed ✅.")
    else:
        print(output_text(nb.cells[-1]).strip().splitlines()[-1])
    print(f"OK: every cell ran without errors in {elapsed:.0f}s.")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=MODES, default="solutions", help="which mode to run (default solutions)")
    parser.add_argument("--all", action="store_true", help="run all three modes, one after another")
    parser.add_argument("--live", action="store_true", help="use the real LLM instead of the mock")
    parser.add_argument("--notebook", default=str(NOTEBOOK), help="the notebook to check (default workshop.ipynb)")
    parser.add_argument("--save", metavar="PATH", help="write the executed notebook here")
    parser.add_argument("--timeout", type=int, default=600, help="seconds allowed per cell (default 600)")
    args = parser.parse_args()
    args.modes = MODES if args.all else (args.mode,)

    if args.live:
        if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GROQ_API_KEY")):
            sys.exit("--live needs GEMINI_API_KEY or GROQ_API_KEY in the environment.")
        os.environ.pop("WORKSHOP_MOCK_LLM", None)
    else:
        os.environ["WORKSHOP_MOCK_LLM"] = "1"

    results = {mode: run(mode, args) for mode in args.modes}
    if len(results) > 1:
        print("\nSummary: " + ", ".join(f"{m} {'OK' if ok else 'FAILED'}" for m, ok in results.items()))
    if not all(results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
