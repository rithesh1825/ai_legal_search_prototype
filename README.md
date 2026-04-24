# AI-driven Legal Search Prototype (Local)

Lightweight prototype providing semantic search over legal case summaries with multilingual support and location filtering.

## Features
- Semantic search using SentenceTransformers (CPU-friendly `all-MiniLM-L6-v2`).
- Multilingual support: English, Hindi, Marathi (via `googletrans`).
- Location/jurisdiction filtering across Indian states/courts.
- Lightweight SQLite storage for case metadata and embeddings.
- Basic parser to extract Title, Date, Court, Decision from plain text judgments.
- Simple Flask web UI for searching and browsing results.

## Requirements
- Python 3.9+ recommended

Install:

```bash
python -m venv venv
source venv/bin/activate    # on Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Setup & Run
1. Build the index (this reads `sample_data/` and writes to `data/cases.db`):

```bash
python build_index.py
```

2. Start the web app:

```bash
python app.py
# open http://127.0.0.1:5000 in your browser
```

## Notes
- The sample dataset contains 10 small dummy case summaries in English, Hindi and Marathi.
- The model `all-MiniLM-L6-v2` will be downloaded automatically the first time you run `build_index.py` or `app.py`.
- For production-grade systems, consider using a dedicated vector DB (FAISS, Milvus) and a paid translation API.

Enjoy. 🚀
