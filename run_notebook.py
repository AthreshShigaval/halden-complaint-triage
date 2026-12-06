"""Run halden_triage.ipynb top to bottom and save it with its outputs.

Usage:  python run_notebook.py
Equivalent to opening the notebook in VS Code or Jupyter and choosing "Run All".
"""
import os
import nbformat
from nbclient import NotebookClient

NOTEBOOK = "halden_triage.ipynb"

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
nb = nbformat.read(NOTEBOOK, as_version=4)
NotebookClient(nb, timeout=None, kernel_name="python3", resources={"metadata": {"path": "."}}).execute()
nbformat.write(nb, NOTEBOOK)
print(f"Executed {NOTEBOOK} and saved its outputs.")
