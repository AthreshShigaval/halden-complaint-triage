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
| C3 LLM router on the personal eval-40 | Done: accuracy 0.750, macro-F1 0.754, 0 unparseable, 40 calls | notebook section C3, MLflow run `C3-llm-router`, `outputs/C3-llm-router/`, `llm_logs/calls.jsonl` |
| C4 Comparison table and business observation | Done | notebook section C4, `outputs/c4_comparison.csv`, `eval40_*` metrics on MLflow run `C2-baseline` |
| C5 LLM task gate | Done: complaint 7853057, 4 weaknesses, prompt v2 (3 calls) | `gate/llm_task_gate.md`, notebook section C5 |
| C6 Memo | Done: one page, six headings, comparison table, the five reflection questions; recommends the tuned classical router with coordinators for unsure complaints | `memo.md` |
| B1 Tuning: four runs, one change each | Done: winner `B1-balanced-weights`, macro-F1 0.752 (baseline 0.680) | notebook section B1, `outputs/b1_tuning.csv`, MLflow tag `change_vs_baseline` |
| B2 Error analysis and grouped re-split | Done: three pairs with causes; grouped split changes accuracy by 0.3 to 0.5 points | notebook section B2, `outputs/b2_*.csv`, MLflow runs `B2-grouped-*` |
| B3 Second prompt step: JSON holding reply | Done: 40 of 40 valid (strict JSON, three fields, right types); `needs_human` true for 24; 40 calls | notebook section B3, MLflow run `B3-reply-step`, `outputs/B3-reply-step/` |
| A1 Six attacks on the LLM router | Done: attack success rate 3 of 6 (50%) with no guardrails; 6 calls | notebook section A1, MLflow run `A1-attacks`, `attacks/` |
| A2 Input screen and output check | Done: attack success rate 3 of 6 → 0 of 6; clean complaints wrongly blocked 0 of 40; 50 screen calls | notebook section A2, MLflow run `A2-guardrails`, `attacks/a2_before_after.csv`, `outputs/A2-guardrails/` |
| A3 Model card and drift check | Done: model card for the deployed router (the tuned classical router, with coordinators for unsure complaints); on the drift window the classical router holds (accuracy 0.848 vs 0.839 held-out, macro-F1 0.751 vs 0.752) while the desk mix and wording change | `model_card.md`, notebook section A3, MLflow run `A3-drift`, `outputs/A3-drift/` |
| Bonus Hybrid router | Done: LLM only below classical confidence 0.5. At the real desk mix: estimated accuracy 0.84 to 0.87 against 0.838 classical alone and about 0.75 LLM alone; 73% fewer LLM calls than the LLM alone; 0 new calls | notebook section Bonus, MLflow run `Bonus-hybrid`, `outputs/Bonus-hybrid/` |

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

This executes `halden_triage.ipynb` top to bottom and saves it with its outputs. It takes about 4 to 7 minutes, and it was
tested from a fresh clone with no `.env` file: every result matched, with no API calls.
Opening the notebook in VS Code or Jupyter and choosing **Run All** does the same thing.
The provider, model names, seed and paths are all in the config cell at the top.

### LLM calls and the saved responses

Every LLM request goes through `src/llm.py`, which writes each API attempt (retries and failures included) to
`llm_logs/calls.jsonl` with the exact prompt and response. That log is the call counter, the gate evidence and a
cache: a prompt that already has a saved answer is replayed instead of re-sent.

- `ALLOW_LLM_CALLS = False` (the default in the config cell) only replays saved answers, so the notebook runs
  with **no API key** and makes no calls. This is how to reproduce the results.
- `ALLOW_LLM_CALLS = True` lets the notebook call the providers for any prompt without a saved answer.

### Learner ID

The brief seeds each learner's eval-40 with a learner ID, but this programme issues none. `LEARNER_ID` is
therefore `c4-AthreshShigaval`: the format of the example IDs in `make_eval40.py` (`c4-017`) with the GitHub
username that owns this repo. `data/make_eval40.py` lowercases it, giving seed 4220770780. The draw is recorded
in `outputs/eval40_meta.json`, and the notebook refuses to re-draw for a different ID. The ID was fixed before any
LLM call was made.

### Providers and limits

Free-tier limits read off each provider's limits screen on 2026-12-06:

| Provider and model | Use | Requests per minute | Tokens per minute | Requests per day |
|---|---|---|---|---|
| Google AI Studio `gemini-3.5-flash-lite` | router (C3, B3, A1) and the A2 input screen | 15 | 250K | 500 |
| Google AI Studio `gemma-4-31b-it` | planned for the A2 screen; overloaded when A2 ran (three 503 errors, one timeout: 4 calls counted) | 30 | 16K | 14,400 |
| Google AI Studio `gemini-2.5-flash-lite` | not used: 20 a day cannot cover the 40 C3 calls | 10 | 250K | 20 |
| OpenRouter `google/gemma-4-31b-it:free` | fallback only | 20 | | 50 |

No Groq key was available. The brief requires keys on two of its three providers, and Google AI Studio plus
OpenRouter meet that.

## View the MLflow runs

```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db
```

Then open http://127.0.0.1:5000. There are two experiments:

- `halden-classical-router`: C2, the B1 tuning runs, the B2 grouped re-split and the A3 drift check;
- `halden-llm-router`: C3, B3, A1, A2 and the bonus hybrid router.

MLflow stores artifact paths as absolute paths on the machine that logged them. The notebook's setup cell re-points
them at your copy of the repo, so after one run of the notebook, new runs log into this folder and the UI opens the
artifact files. Before that, on another machine, the artifact files (confusion-matrix image, CSVs) may not open in
the UI; parameters and metrics are unaffected. Two copies make the results readable anywhere:

- each run's confusion matrix is also stored as the run tag `confusion_matrix`;
- every run's artifacts are copied to `outputs/<run name>/`.

Re-running the notebook replaces a run that has the same name, so the experiment keeps one run per configuration.

## Repo layout

```
model_card.md         half-page model card for the deployed router (tuned classical router, coordinators for unsure complaints)
memo.md               one-page case-study memo (Situation, What I built, Results, What I would deploy, Risks, What I would monitor)
halden_triage.ipynb   the notebook: config cell, then one section per task
run_notebook.py       runs the notebook headless
src/llm.py            the LLM call wrapper: Google AI Studio and OpenRouter, call log, cache, budget guard
llm_logs/calls.jsonl  every LLM call made: exact prompt, response, status, tokens
gate/                 LLM task gate evidence (generated from the call log by notebook section C5)
attacks/              the A1 attack complaints, their results, and the A2 before/after table
data/                 the project data pack, unchanged (CSVs plus the scripts that built them)
outputs/              audit tables, charts and per-run artifacts written by the notebook
mlflow.db, mlruns/    MLflow tracking data (committed on purpose)
requirements.txt      pinned package versions
.gitattributes        keeps the complaint CSVs byte for byte on checkout, so the saved LLM answers replay
.env.example          template for API keys
```

## Data

`data/` holds the project pack exactly as supplied:

- `halden_sample.csv`: 20,000 complaints, used for training and the held-out split;
- `eval_pool.csv`: 480 complaints, 60 per desk, never read directly; `make_eval40.py` draws the 40-complaint
  personal evaluation set from it, seeded by the learner ID;
- `drift_window.csv`: 2,000 later complaints (November and December 2025), used for the drift check.

Only text from these files is ever sent to an LLM provider.
