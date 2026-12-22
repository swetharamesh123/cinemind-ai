"use client";
import { useEffect, useState } from "react";
import { api, guestId, streamRecommend, type AgentEvent, type Movie, type Profile, type RecommendResult } from "@/lib/api";
import { AgentTimeline, MovieCard, MovieModal, TmdbSearchBox } from "@/components/ui";
const PROMPTS = [
  "Like Interstellar but shorter, not too sad, Friday night with friends",
  "A funny Malayalam movie under 2 hours",
  "Mind-bending sci-fi, highly rated",
  "Warm family movie for kids and parents",
  "Romantic Tamil movie for a date night",
  "Dark thriller, no horror, under 100 minutes",
];
export default function Discover() {
  const [query, setQuery] = useState(PROMPTS[0]);
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [result, setResult] = useState<RecommendResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [family, setFamily] = useState(false);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [modal, setModal] = useState<{ movie: Movie; similar: Movie[] } | null>(null);
  const [notice, setNotice] = useState("");
  useEffect(() => { api<Profile>(`/api/profile?guest_id=${guestId()}`).then(setProfile).catch(() => {}); }, []);
  async function ask(q: string) {
    setBusy(true); setError(""); setEvents([]); setResult(null); setNotice("");
    try {
      const final = await streamRecommend({ guest_id: guestId(), query: q, limit: 10, family_mode: family },
        (e) => setEvents((prev) => [...prev, e]));
      setResult(final);
      if (final.blocked) setError(final.blocked);
    } catch (err) { setError(err instanceof Error ? err.message : "Request failed — is the API running?"); }
    finally { setBusy(false); }
  }
  async function feedback(movie: Movie, action: string) {
    try {
      const p = await api<Profile>("/api/feedback", { method: "POST", body: JSON.stringify({ guest_id: guestId(), movie_id: movie.id, action }) });
      setProfile(p);
      setNotice(`Profile updated from ${action} on “${movie.title}”. Ask again to see recommendations shift.`);
    } catch { setError("Feedback failed — is the API running?"); }
  }
  async function open(movie: Movie) {
    try {
      const d = await api<{ movie: Movie; similar: Movie[] }>(`/api/movies/${movie.id}`);
      setModal(d);
    } catch { setModal({ movie, similar: [] }); }
  }
  const stateOf = (m: Movie) => profile?.liked.includes(m.id) ? "like" : profile?.disliked.includes(m.id) ? "dislike"
    : profile?.watched.includes(m.id) ? "watched" : profile?.watchlist.includes(m.id) ? "watchlist" : undefined;
  return (
    <div>
      <h1 className="text-3xl font-black">Discover</h1>
      <p className="mt-1 text-zinc-400">Describe mood, occasion and constraints. Six agents will show their work.</p>
      <div className="mt-5 flex flex-col gap-3 sm:flex-row">
        <input value={query} onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ask(query)}
          className="flex-1 rounded-full border border-white/15 bg-white/[0.05] px-5 py-3 outline-none focus:border-amber-400"
          placeholder="e.g. like Dune but shorter, for friends" />
        <button onClick={() => ask(query)} disabled={busy}
          className="rounded-full bg-amber-400 px-6 py-3 font-bold text-black disabled:opacity-50">
          {busy ? "Agents working…" : "Recommend"}
        </button>
      </div>
      <label className="mt-3 flex items-center gap-2 text-sm text-zinc-300">
        <input type="checkbox" checked={family} onChange={(e) => setFamily(e.target.checked)} />
        Family mode (exclude adult-rated titles)
      </label>
      <div className="mt-4 flex flex-wrap gap-2">
        {PROMPTS.map((p) => (
          <button key={p} onClick={() => { setQuery(p); ask(p); }}
            className="rounded-full border border-white/15 px-3 py-1.5 text-xs text-zinc-300 hover:bg-white/10">{p}</button>
        ))}
      </div>
      {error && <p className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">{error}</p>}
      {notice && <p className="mt-4 rounded-xl border border-amber-400/40 bg-amber-400/10 px-4 py-3 text-sm text-amber-200">{notice}</p>}
      {events.length > 0 && <div className="mt-6"><h2 className="mb-2 font-bold">Agent timeline</h2><AgentTimeline events={events} /></div>}
      {result && !result.blocked && (
        <>
          <p className="mt-6 text-sm text-zinc-400">
            {result.results.length} picks · {result.latency_ms} ms · {result.demo_mode ? "deterministic demo mode" : result.provider}
            {result.critic_swaps ? ` · critic swapped ${result.critic_swaps} violator(s)` : ""}
          </p>
          <div className="mt-3 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {result.results.map((m) => (
              <MovieCard key={m.id} movie={m} onFeedback={feedback} onOpen={open} feedbackState={stateOf(m)} />
            ))}
          </div>
        </>
      )}
      <TmdbSearchBox />
      {modal && <MovieModal movie={modal.movie} similar={modal.similar} onClose={() => setModal(null)} onFeedback={feedback} />}
    </div>
  );
}
