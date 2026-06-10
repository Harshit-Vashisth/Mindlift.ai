import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft, Users as UsersIcon, MessageSquare, TrendingUp, Plus,
  Ban, CheckCircle, ShieldCheck, Coins,
} from "lucide-react";
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from "recharts";
import { useAuth } from "@/contexts/auth-context";
import { Button } from "@/components/ui/button";
import { format } from "date-fns";

interface AdminProps {
  onNavigateBack: () => void;
}

interface AdminUser {
  id: string;
  username: string;
  email: string | null;
  firstName: string | null;
  lastName: string | null;
  tokens: number | null;
  isRevoked: boolean | null;
  createdAt: string | null;
}

interface AdminConversation {
  id: string;
  userId: string | null;
  title: string;
  createdAt: string | null;
}

interface AdminMessage {
  id: string;
  role: string;
  content: string;
  source: string | null;
  createdAt: string | null;
}

interface AdminMoodPoint {
  id: string;
  userId: string | null;
  wellness: number;
  severity: string | null;
  createdAt: string | null;
}

type Tab = "users" | "chats" | "progress";

export function Admin({ onNavigateBack }: AdminProps) {
  const { user } = useAuth();
  const [tab, setTab] = useState<Tab>("users");

  // All admin requests carry the admin's id; the server re-verifies it.
  const adminFetch = async (path: string, options: RequestInit = {}) => {
    const res = await fetch(path, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        "x-user-id": user?.id || "",
        ...(options.headers || {}),
      },
    });
    if (!res.ok) throw new Error((await res.json().catch(() => ({})))?.error || `Request failed (${res.status})`);
    return res.json();
  };

  return (
    <div className="min-h-screen p-4 md:p-6 max-w-6xl mx-auto" data-testid="admin-page">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={onNavigateBack} className="p-2 hover:bg-accent rounded-lg transition-colors" data-testid="button-admin-back">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <ShieldCheck className="w-6 h-6 text-primary" />
        <h1 className="text-2xl font-semibold"><span className="gradient-text">Admin Dashboard</span></h1>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 mb-6 border-b border-border">
        {([
          ["users", "Users & Tokens", UsersIcon],
          ["chats", "Chat Monitor", MessageSquare],
          ["progress", "Progress", TrendingUp],
        ] as [Tab, string, any][]).map(([key, label, Icon]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`flex items-center gap-2 px-4 py-2 text-sm font-medium border-b-2 -mb-px transition-colors ${
              tab === key ? "border-primary text-primary" : "border-transparent text-muted-foreground hover:text-foreground"
            }`}
            data-testid={`tab-${key}`}
          >
            <Icon className="w-4 h-4" /> {label}
          </button>
        ))}
      </div>

      {tab === "users" && <UsersTab adminFetch={adminFetch} />}
      {tab === "chats" && <ChatsTab adminFetch={adminFetch} />}
      {tab === "progress" && <ProgressTab adminFetch={adminFetch} />}
    </div>
  );
}

// --------------------------------------------------------------------------
// Users & Tokens
// --------------------------------------------------------------------------
function UsersTab({ adminFetch }: { adminFetch: (p: string, o?: RequestInit) => Promise<any> }) {
  const queryClient = useQueryClient();
  const [amounts, setAmounts] = useState<Record<string, string>>({});

  const { data: users = [], isLoading } = useQuery({
    queryKey: ["admin-users"],
    queryFn: () => adminFetch("/api/admin/users") as Promise<AdminUser[]>,
  });

  const addTokens = useMutation({
    mutationFn: ({ id, amount }: { id: string; amount: number }) =>
      adminFetch(`/api/admin/users/${id}/add-tokens`, { method: "POST", body: JSON.stringify({ amount }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });

  const revoke = useMutation({
    mutationFn: ({ id, revoked }: { id: string; revoked: boolean }) =>
      adminFetch(`/api/admin/users/${id}/revoke`, { method: "POST", body: JSON.stringify({ revoked }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });

  if (isLoading) return <p className="text-muted-foreground">Loading users…</p>;

  return (
    <div className="space-y-3">
      <p className="text-sm text-muted-foreground">{users.length} user{users.length === 1 ? "" : "s"}</p>
      {users.map((u) => (
        <div key={u.id} className={`bg-card rounded-xl p-4 border ${u.isRevoked ? "border-destructive/50" : "border-border"}`} data-testid={`admin-user-${u.id}`}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="font-medium truncate">{u.firstName || u.username} {u.lastName || ""}</span>
                <span className="text-xs text-muted-foreground">@{u.username}</span>
                {u.isRevoked && <span className="text-xs px-2 py-0.5 rounded bg-destructive/15 text-destructive">revoked</span>}
              </div>
              <p className="text-xs text-muted-foreground truncate">{u.email || "no email"}</p>
            </div>
            <div className="flex items-center gap-1 text-sm font-semibold">
              <Coins className="w-4 h-4 text-yellow-500" /> {u.tokens ?? 0} tokens
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 mt-3">
            <input
              type="number"
              placeholder="amount"
              value={amounts[u.id] || ""}
              onChange={(e) => setAmounts((a) => ({ ...a, [u.id]: e.target.value }))}
              className="w-24 px-2 py-1 text-sm rounded-md border border-border bg-background"
              data-testid={`input-tokens-${u.id}`}
            />
            <Button
              size="sm"
              variant="outline"
              disabled={addTokens.isPending}
              onClick={() => {
                const amount = parseInt(amounts[u.id], 10);
                if (!Number.isFinite(amount) || amount === 0) return;
                addTokens.mutate({ id: u.id, amount });
                setAmounts((a) => ({ ...a, [u.id]: "" }));
              }}
              data-testid={`button-add-tokens-${u.id}`}
            >
              <Plus className="w-4 h-4 mr-1" /> Add tokens
            </Button>
            <Button
              size="sm"
              variant={u.isRevoked ? "outline" : "destructive"}
              disabled={revoke.isPending}
              onClick={() => revoke.mutate({ id: u.id, revoked: !u.isRevoked })}
              data-testid={`button-revoke-${u.id}`}
            >
              {u.isRevoked ? <><CheckCircle className="w-4 h-4 mr-1" /> Restore access</> : <><Ban className="w-4 h-4 mr-1" /> Revoke access</>}
            </Button>
          </div>
        </div>
      ))}
    </div>
  );
}

// --------------------------------------------------------------------------
// Chat monitor
// --------------------------------------------------------------------------
function ChatsTab({ adminFetch }: { adminFetch: (p: string, o?: RequestInit) => Promise<any> }) {
  const [openId, setOpenId] = useState<string | null>(null);

  const { data: users = [] } = useQuery({
    queryKey: ["admin-users"],
    queryFn: () => adminFetch("/api/admin/users") as Promise<AdminUser[]>,
  });
  const { data: conversations = [], isLoading } = useQuery({
    queryKey: ["admin-conversations"],
    queryFn: () => adminFetch("/api/admin/conversations") as Promise<AdminConversation[]>,
  });
  const { data: messages = [] } = useQuery({
    queryKey: ["admin-messages", openId],
    queryFn: () => adminFetch(`/api/admin/conversations/${openId}/messages`) as Promise<AdminMessage[]>,
    enabled: !!openId,
  });

  const userLabel = (id: string | null) => {
    const u = users.find((x) => x.id === id);
    return u ? `${u.firstName || u.username} (@${u.username})` : "Unknown user";
  };

  if (isLoading) return <p className="text-muted-foreground">Loading conversations…</p>;

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      <div className="space-y-2 md:max-h-[70vh] md:overflow-y-auto pr-1">
        <p className="text-sm text-muted-foreground">{conversations.length} conversation{conversations.length === 1 ? "" : "s"} across all users</p>
        {conversations.map((c) => (
          <button
            key={c.id}
            onClick={() => setOpenId(c.id)}
            className={`w-full text-left p-3 rounded-lg border transition-colors ${openId === c.id ? "border-primary bg-muted/40" : "border-border bg-muted/20 hover:bg-muted/40"}`}
            data-testid={`admin-conv-${c.id}`}
          >
            <p className="text-sm font-medium truncate">{c.title}</p>
            <p className="text-xs text-muted-foreground">{userLabel(c.userId)}</p>
            {c.createdAt && <p className="text-[11px] text-muted-foreground">{format(new Date(c.createdAt), "MMM d, yyyy h:mm a")}</p>}
          </button>
        ))}
      </div>

      <div className="bg-card rounded-xl p-4 border border-border md:max-h-[70vh] md:overflow-y-auto">
        {!openId ? (
          <p className="text-sm text-muted-foreground">Select a conversation to read it.</p>
        ) : messages.length === 0 ? (
          <p className="text-sm text-muted-foreground">No messages.</p>
        ) : (
          <div className="space-y-3">
            {messages.map((m) => (
              <div key={m.id} className={`text-sm ${m.role === "user" ? "" : "pl-3 border-l-2 border-primary/40"}`}>
                <span className="text-xs font-semibold text-muted-foreground">
                  {m.role === "user" ? "User" : `Assistant${m.source ? ` · ${m.source}` : ""}`}
                </span>
                <p className="whitespace-pre-wrap">{m.content}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// --------------------------------------------------------------------------
// Progress (all users)
// --------------------------------------------------------------------------
function ProgressTab({ adminFetch }: { adminFetch: (p: string, o?: RequestInit) => Promise<any> }) {
  const { data, isLoading } = useQuery({
    queryKey: ["admin-progress"],
    queryFn: () => adminFetch("/api/admin/progress") as Promise<{ points: AdminMoodPoint[]; users: AdminUser[] }>,
  });

  if (isLoading) return <p className="text-muted-foreground">Loading progress…</p>;

  const points = data?.points || [];
  const users = data?.users || [];

  // Group points per user.
  const byUser: Record<string, AdminMoodPoint[]> = {};
  for (const p of points) {
    const key = p.userId || "unknown";
    (byUser[key] ||= []).push(p);
  }
  const userIdsWithData = Object.keys(byUser);

  if (userIdsWithData.length === 0) {
    return <p className="text-sm text-muted-foreground">No progress data yet. It appears here as users chat.</p>;
  }

  const label = (id: string) => {
    const u = users.find((x) => x.id === id);
    return u ? `${u.firstName || u.username} (@${u.username})` : "Unknown user";
  };

  return (
    <div>
      <p className="text-sm text-muted-foreground mb-3">
        Wellness over time per user (higher = better). {points.length} data points across {userIdsWithData.length} user{userIdsWithData.length === 1 ? "" : "s"}.
      </p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {userIdsWithData.map((uid) => {
          const series = byUser[uid].map((p, i) => ({ idx: i + 1, wellness: p.wellness }));
          const first = series[0]?.wellness ?? 0;
          const last = series[series.length - 1]?.wellness ?? 0;
          const delta = last - first;
          return (
            <div key={uid} className="bg-card rounded-xl p-4 border border-border" data-testid={`admin-progress-${uid}`}>
              <div className="flex items-center justify-between mb-2">
                <h4 className="text-sm font-medium truncate">{label(uid)}</h4>
                <span className={`text-sm font-semibold ${delta >= 0 ? "text-green-500" : "text-red-500"}`}>
                  {delta >= 0 ? "+" : ""}{delta}
                </span>
              </div>
              <ResponsiveContainer width="100%" height={160}>
                <LineChart data={series} margin={{ top: 6, right: 8, bottom: 0, left: -24 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="idx" tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" />
                  <Tooltip
                    contentStyle={{ background: "hsl(var(--card))", border: "1px solid hsl(var(--border))", borderRadius: 8 }}
                    formatter={(v: any) => [`${v}/100`, "Wellness"]}
                  />
                  <Line type="monotone" dataKey="wellness" stroke="#7c5cff" strokeWidth={2} dot={{ r: 2 }} />
                </LineChart>
              </ResponsiveContainer>
              <p className="text-[11px] text-muted-foreground mt-1">{series.length} point{series.length === 1 ? "" : "s"}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
