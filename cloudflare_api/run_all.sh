#!/usr/bin/env bash
# run_all.sh — launch the full MindLift Cloudflare pipeline on the GPU server.
#
# Starts: main model (8000) -> empathy model (8001) -> orchestrator (8080).
# It auto-detects the python that has torch, auto-installs the web deps into it,
# and fills in sensible JIIT defaults. The orchestrator's public Cloudflare URL
# (the one the frontend uses) is printed at the end.
#
# Usage:
#   ./run_all.sh           # start everything
#   ./run_all.sh stop      # stop everything
#
# Override anything by exporting it first, e.g.:
#   export MINDLIFT_API_TOKEN="$(openssl rand -hex 24)"   # protect the endpoint
#   export PYTHON=python3.8                                # force an interpreter
#
# Tip: run inside tmux/screen so it survives an SSH disconnect.

set -uo pipefail
cd "$(dirname "$0")"
mkdir -p logs
PIDFILE=".mindlift_pids"

# ── JIIT environment (mirrors mindlift_train.py) ─────────────────────────────
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-3}"
export HF_HOME="${HF_HOME:-/home/jiit_2403030022/hf_cache}"
export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"
export TOKENIZERS_PARALLELISM="${TOKENIZERS_PARALLELISM:-false}"

# ── Model + security defaults (override by exporting before running) ─────────
export MINDLIFT_MODEL_DIR="${MINDLIFT_MODEL_DIR:-/home/jiit_2403030022/results/mindlift_model}"
export MINDLIFT_BASE_MODEL="${MINDLIFT_BASE_MODEL:-Qwen/Qwen2.5-7B-Instruct}"
export EMPATHY_ROBERTA_DIR="${EMPATHY_ROBERTA_DIR:-/home/jiit_2403030022/results/empathy_model}"
export EMPATHY_POSITIVE_LABEL="${EMPATHY_POSITIVE_LABEL:-1}"
export EMPATHY_MAX_RETRIES="${EMPATHY_MAX_RETRIES:-2}"
export RATE_LIMIT_PER_MIN="${RATE_LIMIT_PER_MIN:-30}"
export MINDLIFT_ALLOWED_ORIGINS="${MINDLIFT_ALLOWED_ORIGINS:-*}"
# Only the orchestrator gets a public tunnel; models stay on localhost.
export ENABLE_TUNNEL="${ENABLE_TUNNEL:-false}"

stop() {
    echo "🛑 Stopping MindLift pipeline..."
    if [[ -f "$PIDFILE" ]]; then
        while read -r pid; do kill "$pid" 2>/dev/null || true; done < "$PIDFILE"
        rm -f "$PIDFILE"
    fi
    pkill -f main_model_server.py 2>/dev/null || true
    pkill -f empathy_model_server.py 2>/dev/null || true
    pkill -f orchestrator.py 2>/dev/null || true
    pkill -f "cloudflared tunnel" 2>/dev/null || true
    echo "Done."
}

if [[ "${1:-start}" == "stop" ]]; then
    stop
    exit 0
fi

# ── Pick the interpreter that actually has torch ─────────────────────────────
pick_python() {
    if [[ -n "${PYTHON:-}" ]]; then echo "$PYTHON"; return; fi
    for p in python3.8 python3 python; do
        if command -v "$p" >/dev/null 2>&1 && "$p" -c "import torch" >/dev/null 2>&1; then
            echo "$p"; return
        fi
    done
    echo "python"   # fallback (will surface a clear error in the logs)
}
PY="$(pick_python)"

if ! "$PY" -c "import torch" >/dev/null 2>&1; then
    echo "❌ No python with torch found. Set one explicitly, e.g.: export PYTHON=python3.8"
    echo "   Checked: python3.8, python3, python"
    exit 1
fi

# ── Ensure the web deps are present in THAT python ───────────────────────────
if ! "$PY" -c "import fastapi, uvicorn, pydantic, requests" >/dev/null 2>&1; then
    echo "📦 Installing web deps into $PY ..."
    "$PY" -m pip install --user -q fastapi "uvicorn[standard]" pydantic requests nest_asyncio \
        || { echo "❌ pip install failed for $PY"; exit 1; }
fi

echo "🎮 CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES  HF_HOME=$HF_HOME"
echo "🐍 PYTHON=$PY ($($PY -c 'import torch;print("torch",torch.__version__)'))"
if [[ -z "${MINDLIFT_API_TOKEN:-}" ]]; then
    echo "⚠️  MINDLIFT_API_TOKEN not set — the public endpoint is OPEN."
    echo "    Protect it:  export MINDLIFT_API_TOKEN=\"\$(openssl rand -hex 24)\"  then re-run."
else
    echo "🔐 Auth token set — /chat requires Authorization: Bearer <token>"
fi

stop                  # clean slate
: > "$PIDFILE"

echo "▶️  Starting MAIN model (port 8000)..."
"$PY" main_model_server.py > logs/main.log 2>&1 &
echo $! >> "$PIDFILE"

echo "▶️  Starting EMPATHY model (port 8001)..."
"$PY" empathy_model_server.py > logs/empathy.log 2>&1 &
echo $! >> "$PIDFILE"

sleep 5   # give the model servers a head start

echo "▶️  Starting ORCHESTRATOR (port 8080, public tunnel ON)..."
ENABLE_TUNNEL=true "$PY" orchestrator.py > logs/orchestrator.log 2>&1 &
echo $! >> "$PIDFILE"

echo ""
echo "✅ All processes launched. Logs in ./logs/"
echo "   Waiting for the orchestrator's public URL..."
url=""
for _ in $(seq 1 60); do
    url=$(grep -oE 'https://[a-zA-Z0-9-]+\.trycloudflare\.com' logs/orchestrator.log 2>/dev/null | grep -v '://api\.' | head -n1 || true)
    if [[ -n "$url" ]]; then break; fi
    # bail early if a server already crashed
    if grep -qiE 'Traceback|Error' logs/main.log logs/empathy.log logs/orchestrator.log 2>/dev/null; then
        echo "⚠️  A server reported an error early — check logs/."
    fi
    sleep 1
done

echo ""
if [[ -n "$url" ]]; then
    echo "🌐 FRONTEND URL: $url"
    echo "   Chat: POST $url/chat   (send Authorization: Bearer \$MINDLIFT_API_TOKEN if set)"
else
    echo "⌛ URL not ready yet. Watch:  grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' logs/orchestrator.log"
fi
echo ""
echo "Models load lazily on the first /chat call (first request is slow)."
echo "Stop everything with: ./run_all.sh stop"
