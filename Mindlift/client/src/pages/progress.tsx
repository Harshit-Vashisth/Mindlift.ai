import { useEffect, useState } from "react";
import { ArrowLeft, TrendingUp, TrendingDown, Activity, ArrowRight } from "lucide-react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  ReferenceLine,
} from "recharts";
import {
  getMoodSeries,
  getMoodByConversation,
  clearMood,
  type MoodPoint,
  type ConvMood,
} from "@/lib/mood";

interface ProgressPageProps {
  onNavigateBack: () => void;
}

function Sparkline({ points }: { points: MoodPoint[] }) {
  const data = points.map((p, i) => ({ i, w: p.wellness }));
  if (data.length < 2) {
    // Single point — show a flat dot line so the card isn't empty.
    data.push({ i: 1, w: data[0]?.w ?? 50 });
  }
  return (
    <ResponsiveContainer width="100%" height={48}>
      <LineChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: 4 }}>
        <YAxis domain={[0, 100]} hide />
        <Line
          type="monotone"
          dataKey="w"
          stroke="#7c5cff"
          strokeWidth={2}
          dot={false}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

function ConvCard({ c }: { c: ConvMood }) {
  const up = c.delta >= 0;
  return (
    <div className="bg-card rounded-xl p-3 border border-border">
      <h4 className="text-sm font-medium truncate mb-1" title={c.title}>
        {c.title}
      </h4>
      <Sparkline points={c.points} />
      <div className="flex items-center justify-between mt-2 text-sm">
        <span className="text-muted-foreground">
          {c.pre} <ArrowRight className="inline w-3 h-3" /> {c.post}
        </span>
        <span className={`flex items-center gap-1 font-semibold ${up ? "text-green-500" : "text-red-500"}`}>
          {up ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
          {up ? "+" : ""}{c.delta}
        </span>
      </div>
      <p className="text-[11px] text-muted-foreground mt-1">
        {c.points.length} message{c.points.length === 1 ? "" : "s"} · {up ? "improved" : "declined"} pre→post
      </p>
    </div>
  );
}

export function Progress({ onNavigateBack }: ProgressPageProps) {
  const [series, setSeries] = useState<MoodPoint[]>([]);
  const [byConv, setByConv] = useState<ConvMood[]>([]);

  useEffect(() => {
    setSeries(getMoodSeries());
    setByConv(getMoodByConversation());
  }, []);

  const chartData = series.map((p, i) => ({ idx: i + 1, wellness: p.wellness }));
  const last = series.length ? series[series.length - 1].wellness : null;
  const first = series.length ? series[0].wellness : null;
  const trend = first !== null && last !== null ? last - first : 0;
  const latestSeverity = series.length ? series[series.length - 1].severity : "—";

  return (
    <div className="min-h-screen p-4 md:p-6 max-w-6xl mx-auto" data-testid="progress-page">
      <div className="flex items-center gap-3 mb-6">
        <button
          onClick={onNavigateBack}
          className="p-2 hover:bg-accent rounded-lg transition-colors"
          data-testid="button-progress-back"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="text-2xl font-semibold">
          <span className="gradient-text">Your Progress</span>
        </h1>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* LEFT: per-conversation pre→post graphs */}
        <div className="md:col-span-1">
          <h2 className="text-sm font-semibold text-muted-foreground mb-3 flex items-center gap-2">
            <Activity className="w-4 h-4" /> Per conversation (pre → post)
          </h2>
          <div className="space-y-3 md:max-h-[70vh] md:overflow-y-auto pr-1">
            {byConv.length === 0 ? (
              <div className="bg-card rounded-xl p-4 border border-border text-sm text-muted-foreground">
                No conversations yet. Chat with a counselor and each conversation's
                pre→post progress will show here.
              </div>
            ) : (
              byConv.map((c) => <ConvCard key={c.conv} c={c} />)
            )}
          </div>
        </div>

        {/* RIGHT: overall trend */}
        <div className="md:col-span-2 space-y-4">
          <div className="grid grid-cols-3 gap-3">
            <div className="bg-card rounded-xl p-4 border border-border">
              <p className="text-xs text-muted-foreground">Wellness</p>
              <p className="text-2xl font-bold">{last ?? "—"}</p>
            </div>
            <div className="bg-card rounded-xl p-4 border border-border">
              <p className="text-xs text-muted-foreground">Overall trend</p>
              <p className={`text-2xl font-bold flex items-center gap-1 ${trend >= 0 ? "text-green-500" : "text-red-500"}`}>
                {trend >= 0 ? <TrendingUp className="w-5 h-5" /> : <TrendingDown className="w-5 h-5" />}
                {trend >= 0 ? "+" : ""}{trend}
              </p>
            </div>
            <div className="bg-card rounded-xl p-4 border border-border">
              <p className="text-xs text-muted-foreground">Severity</p>
              <p className="text-lg font-semibold">{latestSeverity}</p>
            </div>
          </div>

          <div className="bg-card rounded-xl p-4 border border-border">
            <div className="flex items-center gap-2 mb-3 text-muted-foreground">
              <Activity className="w-4 h-4" />
              <span className="text-sm">Overall wellness over time (higher = better)</span>
            </div>
            {chartData.length === 0 ? (
              <div className="h-64 flex items-center justify-center text-center text-muted-foreground text-sm">
                No data yet — chat with a counselor and your progress will appear here.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={320}>
                <LineChart data={chartData} margin={{ top: 10, right: 10, bottom: 0, left: -20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="idx" tick={{ fontSize: 12 }} stroke="hsl(var(--muted-foreground))" />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} stroke="hsl(var(--muted-foreground))" />
                  <Tooltip
                    contentStyle={{ background: "hsl(var(--card))", border: "1px solid hsl(var(--border))", borderRadius: 8 }}
                    formatter={(v: any) => [`${v}/100`, "Wellness"]}
                    labelFormatter={(l: any) => `Message ${l}`}
                  />
                  <ReferenceLine y={50} stroke="hsl(var(--muted-foreground))" strokeDasharray="4 4" />
                  <Line type="monotone" dataKey="wellness" stroke="#7c5cff" strokeWidth={3} dot={{ r: 3 }} activeDot={{ r: 6 }} />
                </LineChart>
              </ResponsiveContainer>
            )}
            <div className="mt-3 flex items-center justify-between text-sm text-muted-foreground">
              <span>{series.length} data point{series.length === 1 ? "" : "s"} across {byConv.length} conversation{byConv.length === 1 ? "" : "s"}</span>
              <button
                onClick={() => { clearMood(); setSeries([]); setByConv([]); }}
                className="hover:text-destructive transition-colors"
                data-testid="button-progress-reset"
              >
                Reset
              </button>
            </div>
          </div>

          <p className="text-xs text-muted-foreground">
            Each left-side graph shows one conversation from its first to last message
            (pre → post). A rising line means your depression intensity eased during
            that chat. The right chart is your overall trend across all conversations.
          </p>
        </div>
      </div>
    </div>
  );
}
