# Verdict AI

A local Flask demo of retrieval-augmented question answering over Indian legal texts. It
indexes statute PDFs, retrieves relevant passages with FAISS, and answers with Google
Gemini using LangChain.

> **Not legal advice.** This is a learning project. Answers can be wrong or incomplete and
> have not been reviewed by a lawyer. Consult a qualified professional for legal matters.

## Features

- **Chat (`/chat`, `POST /ask`):** ask a question and get an answer grounded in retrieved passages.
- **Summarize (`/summarize`):** summarize pasted legal text.
- **Local index:** statute PDFs are chunked and embedded once, then stored as a FAISS index.

## Architecture

```mermaid
flowchart LR
    P[Statute PDFs in data/] --> C[Chunk + embed<br/>Gemini embedding-001]
    C --> F[(FAISS index)]
    Q[User question] --> R[Retrieve top passages]
    F --> R
    R --> G[Gemini 2.5 Flash<br/>answer from context]
    G --> A[Flask UI]
```

## Setup

Requires Python 3.9+ and a [Google AI Studio API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/sachin2967/verdict-ai.git
cd verdict-ai
python -m venv .venv && source .venv/bin/activate   # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env        # then set GOOGLE_API_KEY (and FLASK_SECRET_KEY for Docker)
python run.py               # http://127.0.0.1:5000
```

### Docker

```bash
docker build -t verdict-ai . && docker run --env-file .env -p 5000:5000 verdict-ai
```

## Data and index

`data/` contains historical legal texts, including the IPC and CrPC. For the newer
criminal codes and commencement notifications, use the [Ministry of Home Affairs
references](https://www.mha.gov.in/judicial-wing-division).

The repository's full Constitution PDF is an empty placeholder. For local indexing,
download the [Legislative Department edition](https://www.legislative.gov.in/static/uploads/2025/08/cb1b190ea633a1746368ed1fac35fb30.pdf)
to `data/Constitution_of_India.pdf`. Ingestion skips empty PDFs.

To build a fresh FAISS index after changing the PDFs, set `FAISS_INDEX_PATH` to a
new directory before starting the app. The default path already contains a saved
index, so updating the PDFs alone does not change retrieval results.

The index is loaded with `allow_dangerous_deserialization=True` because LangChain stores
metadata with pickle. **Only load indexes you built yourself**; never accept index files
from untrusted sources.

## Project structure

| Path | Role |
| --- | --- |
| `run.py` | Entry point |
| `app/__init__.py` | Application factory, initializes the RAG service |
| `app/routes.py` | Web endpoints |
| `app/services.py` | `RAGService`: ingestion, retrieval, generation |
| `app/templates/`, `app/static/` | Frontend |
| `data/` | Source PDFs |

## Limitations

- No evaluation set: retrieval quality and answer accuracy have not been measured.
- Answers cite `[Source: file, Page N]` inline and the API returns the retrieved pages, but
  there is no authentication or rate limiting; run locally only.
- Chat memory keeps only the last 3 turns, truncated, because Flask stores it in a cookie.
- Uploads are limited to PDFs of up to 20 MB.
- Depends on the Google Gemini API; usage may incur cost and is subject to Google's terms.
- Statute texts may be outdated relative to current law.

## License

MIT for the code. The legal PDFs are public documents with their own terms.
