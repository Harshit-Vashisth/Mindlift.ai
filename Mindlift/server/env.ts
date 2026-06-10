// Centralized environment loading.
//
// All secrets/config live in ONE base-folder .env at the repo root
// (E:/git/Mindlift.ai/.env), NOT in Mindlift/.env. That base file is shared
// with the Python GPU backend, so keeping a single source of truth avoids
// drift between the two .env files.
//
// This module must be imported FIRST (before ./routes, ./db, etc.) so the
// vars are populated before those modules read process.env at load time.
//
// npm scripts run from the project dir (Mindlift/), so cwd/../.env points at
// the repo-root .env. On hosts like Render there is no .env file (it's
// git-ignored), so this is a silent no-op and the platform's real environment
// variables are used instead.
import { config } from "dotenv";
import { resolve } from "path";

config({ path: resolve(process.cwd(), "..", ".env") });
