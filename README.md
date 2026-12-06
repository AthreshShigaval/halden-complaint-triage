# Halden Credit: Complaint Desk Triage

Halden Credit (a fictional lender) routes free-text customer complaints to one of eight desks. This repo builds two
routers and compares them on the same measures:

- a **classical router**: TF-IDF features with logistic regression, trained on 16,000 past complaints;
- an **LLM router**: a prompted model called once per complaint.

The complaints are real, public narratives from the US CFPB Consumer Complaint Database.

## Progress

| Task | Status | Where |
|---|---|---|
| C1 Audit and stratified 80/20 split | Done | notebook section C1, `outputs/c1_*` |
| C2 Classical router, logged to MLflow | Done | notebook section C2, MLflow run `C2-baseline` |
| C3 to A3, bonus | To do | |

## Setup

Tested with Python 3.14 on Windows.

```bash
python -m pip install -r requirements.txt
```

API keys are needed only for the LLM sections (C3 onwards). Copy `.env.example` to `.env` and paste your keys there.
`.env` is git-ignored.

```bash
copy .env.example .env      # Windows
cp .env.example .env        # macOS / Linux
```

## Run

Run the commands below from the repo root (this folder).

```bash
python run_notebook.py
```

This executes `halden_triage.ipynb` top to bottom and saves it with its outputs, about 1 minute so far.
Opening the notebook in VS Code or Jupyter and choosing **Run All** does the same thing.
The provider, model names, seed and paths are all in the config cell at the top.

## View the MLflow runs

```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db
```

Then open http://127.0.0.1:5000 and select the experiment `halden-classical-router`.

MLflow stores artifact paths as absolute paths on the machine that logged them, so on another machine the artifact
files (confusion-matrix image, CSVs) may not open in the UI. Parameters and metrics are unaffected. Two copies make
the results readable anywhere:

- each run's confusion matrix is also stored as the run tag `confusion_matrix`;
- every run's artifacts are copied to `outputs/<run name>/`.

Re-running the notebook replaces a run that has the same name, so the experiment keeps one run per configuration.

## Repo layout

```
halden_triage.ipynb   the notebook: config cell, then one section per task
run_notebook.py       runs the notebook headless
data/                 the project data pack, unchanged (CSVs plus the scripts that built them)
outputs/              audit tables, charts and per-run artifacts written by the notebook
mlflow.db, mlruns/    MLflow tracking data (committed on purpose)
requirements.txt      pinned package versions
.env.example          template for API keys
```

## Data

`data/` holds the project pack exactly as supplied:

- `halden_sample.csv`: 20,000 complaints, used for training and the held-out split;
- `eval_pool.csv`: 480 complaints, 60 per desk, never read directly; `make_eval40.py` draws the 40-complaint
  personal evaluation set from it, seeded by the learner ID;
- `drift_window.csv`: 2,000 later complaints (November and December 2025), used for the drift check.

Only text from these files is ever sent to an LLM provider.
