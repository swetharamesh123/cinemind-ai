"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api, guestId, type Movie, type Profile } from "@/lib/api";
import { MovieCard } from "@/components/ui";
export default function WatchlistPage() {
  const [movies, setMovies] = useState<Movie[]>([]);
  const [history, setHistory] = useState<{ runs: { id: number; query: string; latency_ms: number }[]; feedback: Profile } | null>(null);
  const [error, setError] = useState("");
  function load() {
    api<{ movies: Movie[] }>(`/api/watchlist?guest_id=${guestId()}`).then((d) => setMovies(d.movies)).catch(() => setError("API unreachable"));
    api<{ runs: { id: number; query: string; latency_ms: number }[]; feedback: Profile }>(`/api/history?guest_id=${guestId()}`)
      .then(setHistory).catch(() => {});
  }
  useEffect(load, []);
  async function remove(m: Movie) {
    await api("/api/feedback", { method: "POST", body: JSON.stringify({ guest_id: guestId(), movie_id: m.id, action: "unwatchlist" }) });
    load();
  }
  return (
    <div>
      <h1 className="text-3xl font-black">Watchlist</h1>
      {error && <p className="mt-3 text-sm text-rose-300">{error}</p>}
      {!movies.length && !error && (
        <p className="mt-3 text-zinc-400">Nothing saved yet. <Link href="/discover" className="text-amber-300 underline">Discover something →</Link></p>
      )}
      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {movies.map((m) => (
          <div key={m.id}>
            <MovieCard movie={m} />
            <button onClick={() => remove(m)} className="mt-2 text-xs text-zinc-400 underline">Remove from watchlist</button>
          </div>
        ))}
      </div>
      {history && (
        <>
          <h2 className="mt-10 text-xl font-black">Recent asks</h2>
          <ul className="mt-2 space-y-1 text-sm text-zinc-300">
            {history.runs.map((r) => <li key={r.id}>“{r.query}” <span className="text-zinc-500">· {r.latency_ms} ms</span></li>)}
            {!history.runs.length && <li className="text-zinc-500">No recommendation runs yet.</li>}
          </ul>
          <p className="mt-4 text-sm text-zinc-400">
            Liked {history.feedback.liked.length} · Disliked {history.feedback.disliked.length} ·
            Watched {history.feedback.watched.length} · Watchlist {history.feedback.watchlist.length}
          </p>
        </>
      )}
    </div>
  );
}
