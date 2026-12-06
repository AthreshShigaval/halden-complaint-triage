"""Run halden_triage.ipynb top to bottom and save it with its outputs.

Usage:  python run_notebook.py
Equivalent to opening the notebook in VS Code or Jupyter and choosing "Run All".
The notebook is saved even if a cell fails, so the error can be read in the file.
"""
import os
import nbformat
from nbclient import NotebookClient

NOTEBOOK = "halden_triage.ipynb"

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
nb = nbformat.read(NOTEBOOK, as_version=4)
try:
    NotebookClient(nb, timeout=None, kernel_name="python3", resources={"metadata": {"path": "."}}).execute()
    print(f"Executed {NOTEBOOK} and saved its outputs.")
finally:
    nbformat.write(nb, NOTEBOOK)
