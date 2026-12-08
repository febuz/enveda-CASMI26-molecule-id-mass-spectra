"""Assemble casmi26_unified_m1_m9.ipynb (60 cells; every code cell from 3 on runs inside the cell harness). Usage: python build.py"""
import os, nbformat
from cells import notebook_cells, HERE
nb = nbformat.v4.new_notebook(); nb.metadata["kernelspec"] = dict(name="python3", display_name="Python 3", language="python")
nb.metadata["casmi26"] = dict(architecture="M1-M9 + BIO lane", cells=60, default_profile="own_only", cell_harness=True)
for kind, src in notebook_cells():
    nb.cells.append(nbformat.v4.new_markdown_cell(src) if kind == "markdown" else nbformat.v4.new_code_cell(src))
nbformat.validate(nb)
out = os.path.join(HERE, "..", "casmi26_unified_m1_m9.ipynb"); nbformat.write(nb, out); print("wrote", os.path.normpath(out), len(nb.cells), "cells")
