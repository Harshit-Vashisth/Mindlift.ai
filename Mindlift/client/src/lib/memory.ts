// Session memory for continuity of care.
//
// - Consolidates the conversation into a short summary every few messages and
//   stores it per-user in localStorage (survives restarts / new sessions).
// - On a NEW session, that summary is injected into the first message sent to
//   the backend so the counselor can acknowledge and build on the last session.

export interface SessionMemory {
  summary: string;
  severity?: string;
  updatedAt: number;
}

const KEY = "mindlift_memory_";

function currentUserId(): string {
  try {
    const u = JSON.parse(localStorage.getItem("currentUser") || "null");
    return u?.id || "anon";
  } catch {
    return "anon";
  }
}

export function getMemory(): SessionMemory | null {
  try {
    return JSON.parse(localStorage.getItem(KEY + currentUserId()) || "null");
  } catch {
    return null;
  }
}

export function setMemory(mem: SessionMemory): void {
  localStorage.setItem(KEY + currentUserId(), JSON.stringify(mem));
}

export function clearMemory(): void {
  localStorage.removeItem(KEY + currentUserId());
}

interface Turn { role: string; content: string; }

/**
 * Build a concise running summary from the conversation so far and store it.
 * Heuristic (no extra model call): the user's own statements + latest severity.
 */
export function consolidate(history: Turn[], severity?: string): SessionMemory {
  const userLines = history
    .filter((m) => m.role === "user")
    .map((m) => m.content.replace(/\s+/g, " ").trim())
    .filter(Boolean);

  // Keep the most recent things they shared, capped so the note stays short.
  const recent = userLines.slice(-6).join("; ");
  const topics = recent.length > 380 ? recent.slice(0, 380) + "…" : recent;

  let summary = topics ? `The user has shared: ${topics}.` : "";
  if (severity && severity !== "Unknown") {
    summary += ` Their most recent mood assessment was ${severity}.`;
  }

  const mem: SessionMemory = { summary: summary.trim(), severity, updatedAt: Date.now() };
  if (mem.summary) setMemory(mem);
  return mem;
}

/** Prefix to inject into the first message of a new session, if memory exists. */
export function continuityPrefix(): string {
  const mem = getMemory();
  if (!mem || !mem.summary) return "";
  return (
    `[Continuity note — summary of this user's previous session: ${mem.summary} ` +
    `Gently acknowledge that you remember them and continue supportively. Do NOT ` +
    `repeat this note back verbatim.]\n\n`
  );
}
