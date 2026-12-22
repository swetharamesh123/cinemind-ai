"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { BarChart } from "@/components/ui";
interface EvalSummary {
  total: number; passed: number; pass_rate: number; caveat?: string;
  by_category: Record<string, { passed: number; total: number }>;
  results: { category: string; name: string; passed: boolean; error: string | null }[];
}
export default function EvalsPage() {
  const [summary, setSummary] = useState<EvalSummary | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => { api<EvalSummary>("/api/evals/latest").then(setSummary).catch(() => {}); }, []);
  async function run() {
    setBusy(true); setError("");
    try { setSummary(await api<EvalSummary>("/api/evals/run", { method: "POST" })); }
    catch { setError("Login required to run evals (demo admin on the login page)."); }
    finally { setBusy(false); }
  }
  return (
    <div>
      <h1 className="text-3xl font-black">Eval harness</h1>
      <p className="mt-1 max-w-2xl text-zinc-400">
        Golden cases across intent parsing, constraint satisfaction, similarity relevance,
        diversity, explanation groundedness and feedback learning.
      </p>
      <button onClick={run} disabled={busy} className="mt-4 rounded-full bg-amber-400 px-5 py-2.5 font-bold text-black disabled:opacity-50">
        {busy ? "Running…" : "Run evals"}
      </button>
      {error && <p className="mt-3 text-sm text-rose-300">{error} <Link href="/login" className="underline">Login</Link></p>}
      {summary && summary.total > 0 && (
        <>
          <div className="mt-6 grid gap-3 sm:grid-cols-3">
            {[["Passed", `${summary.passed}/${summary.total}`], ["Pass rate", `${Math.round(summary.pass_rate * 100)}%`],
              ["Categories", String(Object.keys(summary.by_category).length)]].map(([k, v]) => (
              <div key={k} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                <div className="text-xs uppercase tracking-widest text-zinc-500">{k}</div>
                <div className="mt-1 text-3xl font-black">{v}</div>
              </div>
            ))}
          </div>
          <div className="mt-6 max-w-xl">
            <BarChart data={Object.entries(summary.by_category).map(([name, b]) => ({ name, weight: b.total ? b.passed / b.total : 0 }))} />
          </div>
          {summary.caveat && <p className="mt-4 text-sm text-zinc-500">{summary.caveat}</p>}
          <ul className="mt-4 space-y-1 text-sm">
            {summary.results.map((r) => (
              <li key={r.category + r.name} className={r.passed ? "text-zinc-300" : "text-rose-300"}>
                {r.passed ? "✓" : "✗"} {r.category} · {r.name}{r.error ? ` — ${r.error}` : ""}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
