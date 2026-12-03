# BRAINVERSE

Gamified crowdsourcing platform that collects a diverse, correctly labeled dataset of
handwritten digits (0–9) through a short intellectual quiz.

> Tagline: **Your brain is your best weapon.**

This repository is built in the order recommended by the spec: **the drawing interface and
the recognition pipeline first**, then the quiz experience around them.

## Repository layout

```
mnist/
├── backend/    FastAPI service: sessions, questions, preprocessing, recognition, dataset storage
└── frontend/   Next.js app: drawing canvases, quiz UI, recognition confirmation
```

## Non-negotiable design rules (enforced in code)

1. Every digit has its own independent square canvas (280×280). A four-digit answer produces
   four separate image files — never a single wide canvas.
2. The raw 280×280 drawing is always preserved; a processed 28×28 MNIST-style image is
   generated alongside it (never a naive full-image resize).
3. Model prediction, confidence and the user-confirmed label are stored separately. A
   prediction is never treated as a label.
4. Dataset balance is driven by question selection / campaign stats, not by forcing users to
   redraw digits.
5. The backend calculates the score; the frontend is never trusted for correctness.

## Quick start

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows PowerShell
pip install -r requirements.txt
copy .env.example .env            # then edit values
python -m app.seed                # create tables + seed the 35 seed questions
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
copy .env.local.example .env.local   # points at the backend
npm run dev
```

App: http://localhost:3000

## Recognition model

The classifier is accessed through a replaceable provider abstraction
(`backend/app/services/recognition/`). The default provider is the **Hugging Face Inference
API** for an image-classification model. Configuration is entirely environment-driven — see
`backend/.env.example`:

| Variable            | Purpose                                                            |
|---------------------|--------------------------------------------------------------------|
| `MODEL_PROVIDER`    | `huggingface` (default) or `stub`                                  |
| `MODEL_API_URL`     | Base/model URL for the classifier                                  |
| `MODEL_API_KEY`     | Bearer token (never hardcoded)                                     |
| `MODEL_TIMEOUT`     | Per-request timeout in seconds                                     |
| `MODEL_VERSION`     | Version tag recorded on every sample                               |
| `MODEL_INPUT_FORMAT`| Input convention, e.g. `28x28_grayscale_png`                       |
| `MODEL_DEV_STUB`    | `true` only for local development without a real model             |

If the model is not configured or is unreachable, recognition **fails loud** with
`503 model_unavailable` — it never fabricates a real-looking prediction. Set
`MODEL_DEV_STUB=true` to get a clearly-labeled development stub.

### Connecting the real model

1. Pick a digit-classification model on Hugging Face (or host your own compatible endpoint).
2. Set `MODEL_API_URL=https://api-inference.huggingface.co/models/<owner>/<model>`.
3. Set `MODEL_API_KEY=<your token>`.
4. Set `MODEL_DEV_STUB=false`.
5. Restart the backend and confirm `GET /api/v1/health` reports the provider as live.

## Status

This drop implements **Phases 1–3** of the spec (foundation, drawing interface, recognition
integration) as a working vertical slice. Quiz scoring, leaderboard, dataset export and the
admin dashboard follow in later phases.
