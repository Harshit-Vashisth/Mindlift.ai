#!/usr/bin/env bash
# tunnel_keepalive.sh — durable public tunnel for the MindLift backend.
#
# Why this is robust:
#   * Uses an SSH KEY (not anonymous nokey@) -> localhost.run gives the SAME
#     subdomain every time, so your URL stops changing.
#   * Auto-reconnects in a loop if the tunnel drops.
#   * Uses port 22 (SSH), which works on networks that TLS-intercept 443.
#
# Usage:
#   chmod +x tunnel_keepalive.sh
#   nohup ./tunnel_keepalive.sh 18080 > tunnel.out 2>&1 &
#   # then read your stable URL:
#   grep -oE 'https://[a-z0-9.-]+\.(lhr\.life|localhost\.run)' tunnel.out | tail -1
#
# Stop it:  pkill -f tunnel_keepalive.sh ; pkill -f 'ssh.*localhost.run'

set -u
PORT="${1:-18080}"
KEY="$HOME/.ssh/id_ed25519"

# Make a key if there isn't one (the key is what pins your subdomain).
if [ ! -f "$KEY" ]; then
    echo "No SSH key found — generating one (pins your stable subdomain)..."
    ssh-keygen -t ed25519 -N "" -f "$KEY"
fi

echo "🔑 Key:  $KEY"
echo "🔌 Forwarding localhost:$PORT  ->  localhost.run (stable subdomain)"
echo "------------------------------------------------------------------"

while true; do
    ssh -i "$KEY" \
        -o StrictHostKeyChecking=no \
        -o ServerAliveInterval=30 \
        -o ServerAliveCountMax=3 \
        -o ExitOnForwardFailure=yes \
        -R 80:localhost:"$PORT" localhost.run
    echo "$(date '+%F %T') ⚠️  tunnel dropped — reconnecting in 5s..."
    sleep 5
done
