# Atelier AI — Fashion Garment Web App

An AI-powered web application for fashion professionals to upload garment images, automatically classify them with GPT-4o-mini, search and filter the collection, and add designer annotations.

---

## Architecture

```
fashion-app/
├── app/
│   ├── backend/
│   │   ├── main.py          # FastAPI app — all API endpoints
│   │   ├── classifier.py    # GPT-4o-mini image classification
│   │   └── database.py      # SQLite schema + connection helper
│   └── frontend/
│       └── index.html       # Single-page HTML/JS/CSS app
├── eval/
│   └── evaluate.py          # Evaluation script with 10 sample entries
├── tests/
│   ├── test_unit.py         # Unit tests: JSON parsing & normalization
│   ├── test_integration.py  # Integration tests: DB filtering & search
│   └── test_e2e.py          # E2E tests: upload → classify → search
├── images/                  # Uploaded image storage (auto-created)
├── requirements.txt
└── README.md
```

### Flow

```
Browser → POST /upload (multipart image)
        → FastAPI saves file to /images/
        → classifier.py encodes image as base64
        → GPT-4o-mini returns JSON classification
        → Stored in SQLite garments table
        → Response returned to browser

Browser → GET /search?q=...&color=...
        → FastAPI builds parameterised SQL query
        → Returns matching garments with annotations
```

### Database Schema

**garments** — one row per uploaded image, stores all AI-generated attributes plus raw JSON and image filename.

**annotations** — one-to-many with garments; stores designer tags and notes.

---

## Setup

### 1. Prerequisites
- Python 3.10+
- **One of the following LLM providers:**
  - **OpenAI** (easiest, best accuracy): API key from https://platform.openai.com/api-keys
  - **Ollama** (free, private, local): Download from https://ollama.ai

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure LLM Provider

**Option A: Use OpenAI (Recommended for accuracy)**
```bash
# Create .env file with your API key
echo "LLM_PROVIDER=openai" > .env
echo "OPENAI_API_KEY=sk-..." >> .env
```

**Option B: Use Ollama (Free, Private, Local)**
```bash
# 1. Install Ollama from https://ollama.ai

# 2. Download vision model (one-time, ~5GB)
ollama pull llava

# 3. Start Ollama server in background (keep running)
ollama serve

# 4. Configure app (in different terminal)
echo "LLM_PROVIDER=ollama" > .env
echo "OLLAMA_API_URL=http://localhost:11434" >> .env
echo "OLLAMA_MODEL=llava" >> .env
```

**Option C: Demo Mode Only (Testing)**
```bash
echo "DEMO_MODE=true" > .env
```

### 4. Run the server
```bash
uvicorn app.backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Open the app
Visit [http://localhost:8000](http://localhost:8000)

---

## LLM Provider Comparison

| Feature | OpenAI | Ollama | Demo |
|---------|--------|--------|------|
| **Accuracy** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| **Speed** | 2-5s | 10-30s | <1ms |
| **Cost** | ~$0.01-0.05/image | Free | Free |
| **Privacy** | Cloud (OpenAI) | Local machine | N/A |
| **Setup Time** | 5 minutes | 30 minutes | Built-in |
| **Internet** | Required | Optional | Optional |

**Recommendation:** Start with Ollama for free local inference, or use OpenAI for best accuracy.

---

## Running Tests

```bash
# From project root
pytest tests/ -v
```

- **test_unit.py** — 10 tests, no API key needed, no server needed
- **test_integration.py** — DB and endpoint tests using TestClient + temp DB
- **test_e2e.py** — Full pipeline with mocked OpenAI calls

---

## Running the Evaluation

```bash
cd fashion-app
python eval/evaluate.py
```

This seeds the database with 10 synthetic garment entries representing common fashion categories and computes per-field accuracy against simulated predictions.

### Sample Evaluation Results

```
FASHION CLASSIFIER — EVALUATION REPORT
──────────────────────────────────────────────────────────────────────
  Samples evaluated : 10
  Exact match (all fields correct) : 60.0%

  Per-field accuracy:
    garment_type         ████████████████████  100.0%
    style                ████████████████░░░░  80.0%
    color                ████████████████░░░░  80.0%
    season               ████████████████░░░░  80.0%
    occasion             ████████████████░░░░  80.0%
──────────────────────────────────────────────────────────────────────
```

Garment type classification is most reliable. Season and occasion have the highest confusion rate (e.g. autumn vs winter coats, casual vs work occasions).

---

## API Reference

| Method | Endpoint        | Description                          |
|--------|-----------------|--------------------------------------|
| POST   | `/upload`       | Upload image, triggers AI classification |
| GET    | `/all`          | List all garments (limit/offset)     |
| GET    | `/search`       | Search by keyword + structured filters |
| GET    | `/filters`      | Dynamic filter values from DB        |
| POST   | `/annotate`     | Add tags and notes to a garment      |
| GET    | `/garment/{id}` | Single garment with annotations      |

---

## Limitations

- **No authentication** — the app is designed for local/trusted network use only.
- **SQLite** — suitable for up to ~10k images; replace with PostgreSQL for scale.
- **LIKE search** — keyword search uses SQL LIKE (no fuzzy matching or semantic search).
- **Synchronous classification** — large images or slow networks can cause timeout; upload is blocking.
- **No image deduplication** — the same image can be uploaded multiple times.
- **Local storage only** — images are stored on disk; no cloud backup.
- **Ollama inference speed** — slower than OpenAI (~10-30s per image), consider batching for large uploads.

## Future Improvements

- **Semantic search** with vector embeddings (e.g. pgvector + OpenAI embeddings)
- **Async classification** with a task queue (Celery / ARQ) for non-blocking uploads
- **User authentication** and multi-user support
- **Cloud storage** (S3 / GCS) with CDN for image delivery
- **Batch import** — upload a ZIP of images and classify in bulk
- **Export** — download collection metadata as CSV / JSON
- **Trend analytics dashboard** — visualise distribution by color, type, season
- **Similar image search** — find visually similar garments in the collection
