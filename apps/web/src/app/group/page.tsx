"use client";
import { useEffect, useState } from "react";
import { api, guestId, type Movie, type RecommendResult } from "@/lib/api";
import { AgentTimeline, MovieCard } from "@/components/ui";
interface Persona { id: string; name: string; genres: string[]; moods: string[]; }
export default function GroupPage() {
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [selected, setSelected] = useState<string[]>(["action-fan", "comedy-lover"]);
  const [query, setQuery] = useState("a great movie for movie night with friends, under 2.5 hours");
  const [result, setResult] = useState<RecommendResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => { api<{ personas: Persona[] }>("/api/personas").then((d) => setPersonas(d.personas)).catch(() => {}); }, []);
  async function run() {
    setBusy(true); setError("");
    try {
      setResult(await api<RecommendResult>("/api/group", {
        method: "POST", body: JSON.stringify({ guest_id: guestId(), persona_ids: selected, query, limit: 9 }),
      }));
    } catch (err) { setError(err instanceof Error ? err.message : "Failed"); }
    finally { setBusy(false); }
  }
  return (
    <div>
      <h1 className="text-3xl font-black">Group movie night</h1>
      <p className="mt-1 max-w-2xl text-zinc-400">
        Merge your taste with preset personas. Ranking optimises consensus — the least-happy
        person matters most — and every card shows per-person fit.
      </p>
      <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {personas.map((p) => (
          <button key={p.id} onClick={() => setSelected(selected.includes(p.id) ? selected.filter((x) => x !== p.id) : [...selected, p.id].slice(0, 3))}
            className={`rounded-2xl border p-4 text-left ${selected.includes(p.id) ? "border-amber-400 bg-amber-400/10" : "border-white/10 bg-white/[0.04]"}`}>
            <div className="font-bold">{p.name}</div>
            <div className="mt-1 text-sm text-zinc-400">{p.genres.join(" · ")} — {p.moods.join(", ")}</div>
          </button>
        ))}
      </div>
      <div className="mt-5 flex flex-col gap-3 sm:flex-row">
        <input value={query} onChange={(e) => setQuery(e.target.value)}
          className="flex-1 rounded-full border border-white/15 bg-white/[0.05] px-5 py-3 outline-none focus:border-amber-400" />
        <button onClick={run} disabled={busy || !selected.length}
          className="rounded-full bg-amber-400 px-6 py-3 font-bold text-black disabled:opacity-50">
          {busy ? "Merging tastes…" : "Find consensus picks"}
        </button>
      </div>
      {error && <p className="mt-4 text-sm text-rose-300">{error}</p>}
      {result && (
        <>
          <p className="mt-6 text-sm text-zinc-400">Group: {(result.group_members ?? []).join(" + ")} · {result.latency_ms} ms</p>
          <div className="mt-3"><AgentTimeline events={result.trace} /></div>
          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {result.results.map((m: Movie) => <MovieCard key={m.id} movie={m} />)}
          </div>
        </>
      )}
    </div>
  );
}
