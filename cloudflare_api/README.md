# MindLift Cloudflare API

Three FastAPI servers that expose the MindLift models over public Cloudflare
Tunnel URLs, wired into the pipeline:

```
            ┌─────────────────────────────────────────────────────────┐
 frontend   │                     orchestrator :8080                   │
   ───────► │  POST /chat                                              │
            │     1. ──► main model :8000  /chat                       │
            │            → { message, depression_score, is_positive }  │
            │     2. ──► empathy model :8001  /empathize               │
            │            → rewrite `message` until empathic            │
            │     3. return empathic reply ──────────────────────────► │ frontend
            └─────────────────────────────────────────────────────────┘
```

| File                       | Port | Role                                                            |
|----------------------------|------|-----------------------------------------------------------------|
| `main_model_server.py`     | 8000 | Fine-tuned MindLift counselor → reply + PHQ-8 score + positivity |
| `empathy_model_server.py`  | 8001 | RoBERTa empathy classifier + rewriter → makes the reply empathic |
| `orchestrator.py`          | 8080 | Chains the two; **the single URL the frontend calls**            |
| `tunnel.py`                | —    | Shared cross-platform Cloudflare Tunnel helper                   |
| `run_all.sh`               | —    | Launches all three on the GPU server                             |
| `test_client.py`           | —    | CLI to health-check / chat against the pipeline                  |

Only the **orchestrator** needs a public tunnel for the frontend. The model
servers are reached over `localhost`. If you want each model directly reachable
too (e.g. for debugging), set `ENABLE_TUNNEL=true` for them as well.

## Setup (remote GPU server)

```bash
cd cloudflare_api
pip install -r requirements.txt

# Point the servers at your trained models (or let auto-detection find them):
export MINDLIFT_MODEL_DIR=/home/jiit_2403030022/results/mindlift_model
export EMPATHY_ROBERTA_DIR=/path/to/roberta_empathy_final
# Empathy rewriter — either a local fine-tuned LLM ...
export EMPATHY_LLM_DIR=/path/to/final_model_empathetic
# ... or fall back to Gemini:
export GEMINI_API_KEY=your_key_here
```

## Run

```bash
chmod +x run_all.sh
./run_all.sh           # start main + empathy + orchestrator
./run_all.sh stop      # stop everything
```

Run it inside `tmux` or `screen` so the tunnels survive an SSH disconnect.
The orchestrator prints the public **FRONTEND URL** — give that to the app.

Or start them individually:

```bash
ENABLE_TUNNEL=false python main_model_server.py      # :8000
ENABLE_TUNNEL=false python empathy_model_server.py   # :8001
ENABLE_TUNNEL=true  python orchestrator.py           # :8080  (public)
```

Models load lazily on the first `/chat` call, so the first request is slow
(model weights load into GPU memory). Pre-warm with `POST /api/load` on each
model server if you prefer.

## Calling it from the frontend

```bash
curl -X POST https://<orchestrator>.trycloudflare.com/chat \
  -H "Content-Type: application/json" \
  -d '{
        "user_message": "I feel hopeless and I have lost interest in everything.",
        "history": []
      }'
```

Response:

```json
{
  "success": true,
  "data": {
    "reply": "<empathic counselor message — show this to the user>",
    "depression_score": { "phq8_score": 17, "severity": "Moderately Severe" },
    "is_positive": false,
    "empathy": { "is_empathetic": true, "rewrites": 1 },
    "raw_main_message": "<pre-empathy reply, for debugging>"
  }
}
```

`history` is a list of `{"role": "user"|"assistant", "content": "..."}` turns —
the frontend keeps the running conversation and passes it back each call.

## Quick test

```bash
python test_client.py --health                       # check all three servers
python test_client.py --url https://<orch>.trycloudflare.com \
    --message "I feel hopeless lately."              # one-shot
python test_client.py --url https://<orch>.trycloudflare.com --chat   # interactive
```

## Configuration reference

| Env var              | Default                      | Used by        |
|----------------------|------------------------------|----------------|
| `MINDLIFT_MODEL_DIR` | auto-detect                  | main           |
| `MINDLIFT_BASE_MODEL`| `Qwen/Qwen2.5-7B-Instruct`   | main           |
| `SENTIMENT_MODEL`    | `distilbert...sst-2-english` | main (`is_positive`; set "" to use heuristic) |
| `MAIN_PORT`          | `8000`                       | main           |
| `EMPATHY_ROBERTA_DIR`| auto-detect                  | empathy        |
| `EMPATHY_LLM_DIR`    | auto-detect                  | empathy        |
| `GEMINI_API_KEY`     | —                            | empathy        |
| `EMPATHY_MAX_RETRIES`| `2`                          | empathy        |
| `EMPATHY_PORT`       | `8001`                       | empathy        |
| `MAIN_MODEL_URL`     | `http://localhost:8000`      | orchestrator   |
| `EMPATHY_MODEL_URL`  | `http://localhost:8001`      | orchestrator   |
| `ORCH_PORT`          | `8080`                       | orchestrator   |
| `REQUEST_TIMEOUT`    | `180`                        | orchestrator   |
| `ENABLE_TUNNEL`      | `true`                       | all three      |

## Notes / things to tune

- **`is_positive`** uses a real sentiment classifier (`SENTIMENT_MODEL`,
  default DistilBERT SST-2) on the reply; the response includes
  `positivity.method` = `"classifier"` or `"heuristic"`. Set `SENTIMENT_MODEL=""`
  to skip the download and use the word heuristic instead.
- **Depression scoring** runs a second short generation each turn (the model is
  prompted for a compact PHQ-8 assessment, then parsed). It roughly doubles
  per-turn latency; remove the `depression_score()` call in `process()` if you
  only need the reply.
- If the RoBERTa classifier is missing, every reply is treated as
  non-empathetic and always rewritten. If no rewriter is configured, text is
  returned unchanged.
