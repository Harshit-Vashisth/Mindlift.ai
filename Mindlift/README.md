# MindLift AI

A mental‑health support web app: an empathetic AI companion with depression‑aware
progress tracking, plus an admin dashboard for managing users and monitoring wellbeing.

> ⚠️ **Not a medical device.** MindLift AI is for educational and supportive purposes
> only and is not a substitute for professional care. If you or someone you know is in
> crisis, call or text **988** (US Suicide & Crisis Lifeline) or your local emergency number.

## Features

- **AI chat** — supportive, conversational responses.
  - Tries a configurable **primary backend** (orchestrator) first, then automatically
    falls back to **Groq** if it's unreachable (per‑request, with a timeout).
  - On the Groq path, the model also returns a **PHQ‑8 depression score**, so progress
    tracking works even when the primary backend is down.
- **Progress tracking** — each message produces a wellness point (0–100) derived strictly
  from the depression model's PHQ‑8 score, charted over time per conversation.
- **Admin dashboard** (role‑gated) — manage user **tokens**, **revoke/restore** access,
  **monitor** all conversations, and view **every user's progress**.
- **Token system** with optional **Stripe** purchases.
- Persistent storage via **Postgres** (Drizzle ORM).

## Tech stack

- **Client:** React + Vite + TypeScript, Tailwind CSS, Radix UI, wouter, TanStack Query, Recharts
- **Server:** Express + TypeScript
- **DB:** Postgres (Neon) via Drizzle ORM
- **AI:** Groq (OpenAI‑compatible API) + optional primary orchestrator backend

## Getting started

```bash
# 1. Install
npm install

# 2. Configure
cp .env.example .env      # then fill in DATABASE_URL, GROQ_API_KEY, etc.

# 3. Create the database schema
npm run db:push

# 4. Run (dev)
npm run dev               # serves client + API on http://localhost:5000
```

### Environment

See [`.env.example`](./.env.example). At minimum you need `DATABASE_URL` and `GROQ_API_KEY`.
The primary backend (`MINDLIFT_BACKEND_URL`) is optional — without it, chat runs on Groq alone.

## Scripts

| Script | Description |
| --- | --- |
| `npm run dev` | Start the dev server (client + API) |
| `npm run build` | Build the client and bundle the server |
| `npm run start` | Run the production build |
| `npm run check` | TypeScript type‑check |
| `npm run db:push` | Apply the Drizzle schema to the database |

## License

MIT
