// Mood / wellness tracking for the Progress page.
//
// Each assistant reply from the MindLift backend carries a depression
// assessment + sentiment. We derive a single 0-100 "wellness" score from it
// (higher = better / lower depression intensity) and store a time series per
// user in localStorage. The Progress page charts it: a rising line means the
// user is improving.

export interface MoodPoint {
  t: number;                 // timestamp (ms)
  wellness: number;          // 0-100, higher = better
  severity: string;          // e.g. "Mild", or "—" if unknown
  phq8: number | null;       // 0-24 if the model reported it
  positive: boolean | null;  // sentiment of the reply
  conv?: string;             // conversation id this point belongs to
  convTitle?: string;        // conversation title (for display)
}

function activeConversation(): { id?: string; title?: string } {
  try {
    return JSON.parse(localStorage.getItem("mindlift_active_conv") || "{}");
  } catch {
    return {};
  }
}

const KEY_PREFIX = "mindlift_mood_";

function currentUserId(): string {
  try {
    const u = JSON.parse(localStorage.getItem("currentUser") || "null");
    return u?.id || "anon";
  } catch {
    return "anon";
  }
}

// Lower severity -> higher wellness baseline.
const SEVERITY_WELLNESS: Record<string, number> = {
  minimal: 90,
  mild: 70,
  moderate: 50,
  "moderately severe": 30,
  severe: 12,
};

// Words the USER might use, to gauge how they feel when the clinical score is
// unavailable. Negative lowers wellness, positive raises it.
const NEG_WORDS = [
  "sad", "hopeless", "depress", "worthless", "tired", "exhaust", "empty",
  "alone", "lonely", "cry", "anxious", "worried", "stress", "bad", "terrible",
  "awful", "hate", "suicid", "die", "death", "pain", "hurt", "worse", "useless",
  "fail", "numb", "lost", "can't", "cant", "give up", "miserable", "broken",
];
const POS_WORDS = [
  "better", "good", "great", "happy", "hope", "calm", "relax", "improv",
  "progress", "grateful", "thankful", "confident", "strong", "okay", "fine",
  "positive", "joy", "excit", "motivat", "proud", "peace", "love", "enjoy",
];

function userTextWellness(text: string): number | null {
  if (!text) return null;
  const low = text.toLowerCase();
  let neg = 0, pos = 0;
  for (const w of NEG_WORDS) if (low.includes(w)) neg++;
  for (const w of POS_WORDS) if (low.includes(w)) pos++;
  if (neg === 0 && pos === 0) return null; // neutral / no signal
  const score = 50 + (pos - neg) * 15;
  return Math.max(5, Math.min(95, score));
}

export function computeWellness(data: any, userMessage = ""): {
  wellness: number;
  severity: string;
  phq8: number | null;
  positive: boolean | null;
} {
  const ds = data?.depression_score || {};
  const phq8 =
    typeof ds.phq8_score === "number"
      ? Math.max(0, Math.min(24, ds.phq8_score))
      : null;
  const severityRaw =
    ds.severity && ds.severity !== "Unknown" ? String(ds.severity) : "";
  const isPos =
    typeof data?.is_positive === "boolean" ? data.is_positive : null;

  let wellness: number;
  if (phq8 !== null) {
    // STRICT: follow the depression model. Wellness is a direct mapping of the
    // PHQ-8 score (0 = best → 100, 24 = worst → 0). This is the source of truth.
    wellness = ((24 - phq8) / 24) * 100;
  } else if (severityRaw && SEVERITY_WELLNESS[severityRaw.toLowerCase()] !== undefined) {
    // Still from the depression model, just the categorical severity.
    wellness = SEVERITY_WELLNESS[severityRaw.toLowerCase()];
  } else {
    // No depression score at all (e.g. Groq / local fallback answered, not the
    // depression model). Best-effort from the user's own words, then sentiment.
    const userW = userTextWellness(userMessage);
    if (userW !== null) wellness = userW;
    else if (isPos !== null) wellness = isPos ? 72 : 28;
    else wellness = 50;
  }

  return {
    wellness: Math.round(Math.max(0, Math.min(100, wellness))),
    severity: severityRaw || "—",
    phq8,
    positive: isPos,
  };
}

export function recordMood(data: any, userMessage = ""): MoodPoint | null {
  if (!data && !userMessage) return null;
  const { wellness, severity, phq8, positive } = computeWellness(data, userMessage);
  const conv = activeConversation();
  const point: MoodPoint = {
    t: Date.now(), wellness, severity, phq8, positive,
    conv: conv.id, convTitle: conv.title,
  };
  const key = KEY_PREFIX + currentUserId();
  const series = getMoodSeries();
  series.push(point);
  // Keep the series bounded.
  localStorage.setItem(key, JSON.stringify(series.slice(-200)));

  // Persist server-side too, so the admin can monitor every user's progress.
  // Fire-and-forget — the local copy above is the source of truth for this user.
  const uid = currentUserId();
  if (uid && uid !== "anon") {
    fetch("/api/mood", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        userId: uid,
        wellness,
        severity,
        phq8,
        positive,
        conversationId: conv.id ?? null,
        conversationTitle: conv.title ?? null,
      }),
    }).catch(() => { /* ignore network errors; localStorage already updated */ });
  }
  return point;
}

export function getMoodSeries(): MoodPoint[] {
  try {
    return JSON.parse(
      localStorage.getItem(KEY_PREFIX + currentUserId()) || "[]"
    ) as MoodPoint[];
  } catch {
    return [];
  }
}

export function clearMood(): void {
  localStorage.removeItem(KEY_PREFIX + currentUserId());
}

export interface ConvMood {
  conv: string;
  title: string;
  points: MoodPoint[];
  pre: number;   // wellness at the start of the conversation
  post: number;  // wellness at the end
  delta: number; // post - pre  (positive = improved)
}

/** Group the mood series by conversation, with pre/post/delta per conversation. */
export function getMoodByConversation(): ConvMood[] {
  const series = getMoodSeries();
  const groups: Record<string, MoodPoint[]> = {};
  const order: string[] = [];
  for (const p of series) {
    const key = p.conv || "general";
    if (!groups[key]) {
      groups[key] = [];
      order.push(key);
    }
    groups[key].push(p);
  }
  return order.map((key) => {
    const points = groups[key];
    const pre = points[0].wellness;
    const post = points[points.length - 1].wellness;
    return {
      conv: key,
      title: points[0].convTitle || (key === "general" ? "Earlier sessions" : "Conversation"),
      points,
      pre,
      post,
      delta: post - pre,
    };
  });
}
