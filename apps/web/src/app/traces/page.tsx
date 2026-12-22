"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api, type AgentEvent } from "@/lib/api";
import { AgentTimeline } from "@/components/ui";
interface Trace { id: number; guest_id: string; query: string; result_ids: string[]; trace: AgentEvent[]; latency_ms: number; provider: string; }
export default function TracesPage() {
  const [traces, setTraces] = useState<Trace[]>([]);
  const [metrics, setMetrics] = useState<Record<string, number> | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api<{ traces: Trace[] }>("/api/traces").then((d) => setTraces(d.traces))
      .catch(() => setError("Login required (demo admin on the login page)."));
    api<Record<string, number>>("/api/metrics/summary").then(setMetrics).catch(() => {});
  }, []);
  return (
    <div>
      <h1 className="text-3xl font-black">Observability traces</h1>
      {error && <p className="mt-3 text-sm text-rose-300">{error} <Link href="/login" className="underline">Login</Link></p>}
      {metrics && (
        <div className="mt-4 grid gap-3 sm:grid-cols-4">
          {[["Runs", metrics.total_runs], ["Avg latency (ms)", metrics.avg_latency_ms],
            ["Profiles", metrics.profiles], ["Feedback events", metrics.feedback_events]].map(([k, v]) => (
            <div key={String(k)} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
              <div className="text-xs uppercase tracking-widest text-zinc-500">{k}</div>
              <div className="mt-1 text-2xl font-black">{v}</div>
            </div>
          ))}
        </div>
      )}
      <div className="mt-6 space-y-4">
        {traces.map((t) => (
          <details key={t.id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
            <summary className="cursor-pointer font-semibold">
              #{t.id} “{t.query}” <span className="text-sm font-normal text-zinc-500">· {t.latency_ms} ms · {t.provider} · {t.result_ids.length} picks</span>
            </summary>
            <div className="mt-3"><AgentTimeline events={t.trace} /></div>
          </details>
        ))}
        {!traces.length && !error && <p className="text-zinc-500">No runs yet — ask for a recommendation first.</p>}
      </div>
    </div>
  );
}
