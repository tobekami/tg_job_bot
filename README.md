# tg_job_bot

Telethon bot that watches job groups, spots employers hiring for remote VA/dev work, and DMs them a pitch.

## Setup (Windows / PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
copy .env.example .env      # then fill in API_ID, API_HASH, GEMINI_API_KEY, OPENROUTER_API_KEY
.\.venv\Scripts\python getgroups.py   # optional: refresh data/groups.csv
.\.venv\Scripts\python main.py
```
Tests: `.\.venv\Scripts\python -m pytest`   Classifier score: `.\.venv\Scripts\python scripts\eval_classifier.py`

## How a message is judged (`classifier/pipeline.py`)
1. **Rules** (`keyword_classifier.py`): weighted regex phrases; barred topics stop everything.
2. **Model** (`model_classifier.py`): TF-IDF + logistic regression, only trusted at >= 80% confidence.
3. **LLM** (`llm_classifier.py`): Gemini, then OpenRouter. Must confirm "employer" before any DM is sent.

`bot_handler.handle_incoming` is the single place that acts on a decision (live and catch-up replay share it).
