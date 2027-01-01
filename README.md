# SOW Analyzer

Analyze Statements of Work (SOW) against a structured Excel checklist using a **local [Ollama](https://ollama.com)** model. Review present vs. missing requirements, draft content for gaps, and export an updated DOCX.

## Features

- Upload an Excel compliance checklist and a SOW (PDF or DOCX)
- Section-aware matching so the LLM sees relevant excerpts, not only the full document
- Batched LLM calls with retries for large checklists
- Edit, add, or remove checklist items in the UI
- Fill in missing mandatory sections and download a completed document

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com) running locally or on a reachable host
- A pulled model (e.g. `ollama pull mistral`)

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
copy .env.example .env          # edit OLLAMA_BASE_URL and DEFAULT_MODEL

streamlit run app.py
```

Open the URL shown in the terminal (usually `http://localhost:8501`).

## Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `OLLAMA_BASE_URL` | Ollama API base URL | `http://localhost:11434` |
| `DEFAULT_MODEL` | Model name from `ollama list` | `mistral:latest` |
| `EDITED_CHECKLIST_PATH` | Saved checklist JSON | `data/edited_checklist.json` |
| `SOW_DEBUG` | Show raw LLM JSON on Analysis page (`1` / `0`) | `0` |

Copy `.env.example` to `.env` and adjust values. **Never commit `.env`** — it often holds internal hostnames or other environment-specific settings. The repo ignores `.env`, `data/*`, `*.log`, and `*.db` by default.

## Checklist Excel format

Expected columns (names are flexible, matched case-insensitively):

| Column | Examples |
|--------|----------|
| Header / section | `Header`, `Section`, `Module` |
| Requirement | `Sub Header`, `Requirement`, `Description` |
| Category | `Category`, `Priority` (defaults to `Mandatory`) |
| Serial (optional) | `S.No`, `Serial` |

## Project layout

```
app.py                 # Streamlit entry
sow_analyzer/          # Core logic (documents, LLM, agents, export)
ui/                    # Streamlit pages and helpers
data/                  # Runtime checklist cache (gitignored)
```

## Development

```bash
pip install -e .
python -m compileall sow_analyzer ui app.py
python -m unittest discover -s tests -v
```

## License

MIT — use and modify freely; no warranty.