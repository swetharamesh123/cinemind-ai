"use client";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import type { AgentEvent, Movie, TmdbEnrichment, TmdbSearchResult } from "@/lib/api";
import { fetchTmdbEnrichment, formatProviders, posterGradient, searchTmdb } from "@/lib/api";
const LINKS = [["/", "Home"], ["/discover", "Discover"], ["/profile", "Taste profile"],
  ["/group", "Group night"], ["/watchlist", "Watchlist"], ["/evals", "Evals"],
  ["/traces", "Traces"], ["/settings", "Settings"], ["/login", "Login"]] as const;
export function Nav() {
  const path = usePathname();
  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-black/60 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3">
        <Link href="/" className="text-lg font-black tracking-tight">🎬 Cine<span className="text-amber-400">Mind</span></Link>
        <nav className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
          {LINKS.map(([href, label]) => (
            <Link key={href} href={href} className={path === href ? "font-semibold text-amber-300" : "text-zinc-300 hover:text-white"}>{label}</Link>
          ))}
        </nav>
        <span className="ml-auto hidden rounded-full border border-amber-400/40 px-2 py-0.5 text-xs text-amber-300 sm:block">demo catalogue</span>
      </div>
    </header>
  );
}
export function Poster({ movie, large, posterUrl }: {
  movie: Movie; large?: boolean; posterUrl?: string | null;
}) {
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  if (posterUrl && failedUrl !== posterUrl) {
    return (
      <div className={`relative overflow-hidden rounded-xl ${large ? "h-64" : "h-44"}`}>
        <Image src={posterUrl} alt={`${movie.title} poster`} fill
          sizes={large ? "240px" : "(max-width: 640px) 100vw, 320px"}
          className="object-cover" onError={() => setFailedUrl(posterUrl)} />
      </div>
    );
  }
  return (
    <div className={`relative flex flex-col justify-between overflow-hidden rounded-xl p-3 ${large ? "h-64" : "h-44"}`}
      style={{ background: posterGradient(movie.id) }}>
      <div className="text-[10px] font-bold uppercase tracking-[0.2em] text-white/70">{movie.language} · {movie.year}</div>
      <div>
        <div className={`${large ? "text-3xl" : "text-xl"} font-black leading-tight text-white drop-shadow`}>{movie.title}</div>
        <div className="mt-1 text-xs text-white/80">{movie.genres.join(" · ")}</div>
      </div>
      <div className="flex justify-between text-xs font-semibold text-white/90">
        <span>★ {movie.rating.toFixed(1)}</span><span>{movie.runtime_min} min</span>
      </div>
    </div>
  );
}
export function MovieCard({ movie, onFeedback, onOpen, feedbackState }: {
  movie: Movie;
  onFeedback?: (m: Movie, action: string) => void;
  onOpen?: (m: Movie) => void;
  feedbackState?: string;
}) {
  return (
    <article className="flex flex-col gap-3 rounded-2xl border border-white/10 bg-white/[0.04] p-3">
      <button onClick={() => onOpen?.(movie)} className="text-left"><Poster movie={movie} /></button>
      <div className="flex items-center gap-2 text-xs">
        {movie.match_pct !== undefined && <span className="rounded-full bg-amber-400 px-2 py-0.5 font-bold text-black">{movie.match_pct}% match</span>}
        {movie.similarity !== undefined && <span className="rounded-full bg-white/10 px-2 py-0.5">similarity {movie.similarity.toFixed(2)}</span>}
        <span className="text-zinc-400">{movie.moods.slice(0, 3).join(" · ")}</span>
      </div>
      {movie.explanation && <p className="text-sm leading-relaxed text-zinc-200">{movie.explanation}</p>}
      {movie.per_person_fit && (
        <p className="text-xs text-zinc-400">Per-person fit: {movie.per_person_fit.map((f) => f.toFixed(2)).join(" · ")}</p>
      )}
      {movie.score_breakdown && (
        <details className="text-xs text-zinc-400">
          <summary className="cursor-pointer text-zinc-300">Score breakdown</summary>
          <ul className="mt-1 space-y-0.5">
            <li>Semantic match: {movie.score_breakdown.semantic.toFixed(3)}</li>
            <li>Taste fit: {movie.score_breakdown.taste_fit.toFixed(3)}</li>
            <li>Quality: {movie.score_breakdown.quality.toFixed(3)}</li>
            <li>Diversity penalty: −{movie.score_breakdown.diversity_penalty.toFixed(3)}</li>
            <li>Final score: {movie.score_breakdown.final_score.toFixed(3)}</li>
          </ul>
        </details>
      )}
      {onFeedback && (
        <div className="mt-auto flex flex-wrap gap-1.5 text-xs">
          {[["like", "👍 Like"], ["dislike", "👎 Nope"], ["watched", "✓ Watched"], ["watchlist", "＋ Watchlist"]].map(([action, label]) => (
            <button key={action} onClick={() => onFeedback(movie, action)}
              className={`rounded-full border px-2.5 py-1 ${feedbackState === action ? "border-amber-400 bg-amber-400/20 text-amber-200" : "border-white/15 text-zinc-300 hover:bg-white/10"}`}>
              {label}
            </button>
          ))}
        </div>
      )}
    </article>
  );
}
export function AgentTimeline({ events }: { events: AgentEvent[] }) {
  if (!events.length) return null;
  return (
    <ol className="space-y-2">
      {events.map((e, i) => (
        <li key={i} className="flex gap-3 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2 text-sm">
          <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-amber-400 text-xs font-black text-black">{i + 1}</span>
          <div>
            <span className="font-bold">{e.agent} agent</span>
            <span className="ml-2 text-xs text-zinc-500">{e.latency_ms} ms</span>
            <p className="text-zinc-300">{e.summary}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}
export function BarChart({ data }: { data: { name: string; weight: number }[] }) {
  if (!data.length) return <p className="text-sm text-zinc-500">No signal yet — pick or like some movies.</p>;
  const max = Math.max(...data.map((d) => Math.abs(d.weight)), 0.1);
  return (
    <div className="space-y-1.5">
      {data.map((d) => (
        <div key={d.name} className="flex items-center gap-2 text-sm">
          <span className="w-28 shrink-0 truncate text-zinc-300">{d.name}</span>
          <div className="h-3 flex-1 rounded bg-white/10">
            <div className={`h-3 rounded ${d.weight >= 0 ? "bg-amber-400" : "bg-rose-500"}`}
              style={{ width: `${Math.round((Math.abs(d.weight) / max) * 100)}%` }} />
          </div>
          <span className="w-12 text-right text-zinc-400">{d.weight.toFixed(2)}</span>
        </div>
      ))}
    </div>
  );
}
export function MovieModal({ movie, similar, onClose, onFeedback }: {
  movie: Movie; similar: Movie[]; onClose: () => void;
  onFeedback?: (m: Movie, action: string) => void;
}) {
  // Live TMDB enrichment (real poster/overview/rating + India providers).
  // Without TMDB_API_KEY on the API this resolves connected:false and the
  // demo poster card + labelled placeholder below stay exactly as before.
  const [loaded, setLoaded] = useState<{ movieId: string; data: TmdbEnrichment } | null>(null);
  useEffect(() => {
    let cancelled = false;
    fetchTmdbEnrichment(movie.id)
      .then((data) => { if (!cancelled) setLoaded({ movieId: movie.id, data }); })
      .catch(() => { /* API unreachable: demo presentation stays */ });
    return () => { cancelled = true; };
  }, [movie.id]);
  const tmdb = loaded?.movieId === movie.id ? loaded.data : null;
  const enriched = tmdb?.available ? tmdb : null;
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/80 p-4" onClick={onClose}>
      <div className="w-full max-w-3xl rounded-2xl border border-white/15 bg-zinc-950 p-5" onClick={(e) => e.stopPropagation()}>
        <div className="grid gap-5 sm:grid-cols-[240px_1fr]">
          <Poster movie={movie} large posterUrl={enriched?.poster_url} />
          <div>
            <h2 className="text-2xl font-black">{movie.title} <span className="text-zinc-500">({movie.year})</span></h2>
            <p className="mt-1 text-sm text-zinc-400">
              {movie.genres.join(" · ")} · {movie.language} · {movie.runtime_min} min · ★ {movie.rating}
              {enriched?.rating != null && <span className="text-amber-300"> · TMDB ★ {enriched.rating.toFixed(1)}</span>}
            </p>
            <p className="mt-3 leading-relaxed text-zinc-200">{enriched?.overview || movie.synopsis}</p>
            <p className="mt-2 text-sm text-zinc-400">Moods: {movie.moods.join(", ")}<br />Themes: {movie.themes.join(", ")}</p>
            {enriched ? (
              <p className="mt-2 text-sm text-zinc-300">
                <span className="font-semibold text-amber-300">Where to watch (India):</span>{" "}
                {enriched.where_to_watch.length
                  ? formatProviders(enriched.where_to_watch)
                  : "no stream/rent/buy listings on TMDB right now."}
                {enriched.watch_link && (
                  <> <a href={enriched.watch_link} target="_blank" rel="noreferrer" className="text-amber-300 underline">All options ↗</a></>
                )}
                <span className="mt-1 block text-xs text-zinc-500">Poster, overview &amp; availability via TMDB.</span>
              </p>
            ) : (
              <p className="mt-2 text-xs text-zinc-500">Where to watch: {movie.where_to_watch}</p>
            )}
            {onFeedback && (
              <div className="mt-4 flex flex-wrap gap-1.5 text-xs">
                {[["like", "👍 Like"], ["dislike", "👎 Nope"], ["watched", "✓ Watched"], ["watchlist", "＋ Watchlist"]].map(([a, l]) => (
                  <button key={a} onClick={() => onFeedback(movie, a)} className="rounded-full border border-white/15 px-2.5 py-1 hover:bg-white/10">{l}</button>
                ))}
              </div>
            )}
          </div>
        </div>
        {similar.length > 0 && (
          <>
            <h3 className="mt-6 font-bold">Similar movies (embedding neighbours)</h3>
            <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
              {similar.slice(0, 4).map((m) => <MovieCard key={m.id} movie={m} />)}
            </div>
          </>
        )}
        <button onClick={onClose} className="mt-6 rounded-full bg-white px-4 py-2 text-sm font-bold text-black">Close</button>
      </div>
    </div>
  );
}
/** Live search across TMDB's full catalogue (needs TMDB_API_KEY on the API;
 *  without it, explains that instead of failing). */
export function TmdbSearchBox() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<TmdbSearchResult[] | null>(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  async function search() {
    if (!query.trim()) return;
    setBusy(true); setNotice("");
    try {
      const data = await searchTmdb(query.trim());
      setResults(data.results);
      if (!data.connected) setNotice("TMDB is not connected yet — set TMDB_API_KEY on the API to search TMDB's full catalogue here.");
      else if (!data.available) setNotice(data.message ?? "TMDB search is unavailable right now.");
      else if (!data.results.length) setNotice(`No TMDB results for “${query.trim()}”.`);
    } catch { setNotice("TMDB search failed — is the API running?"); setResults(null); }
    finally { setBusy(false); }
  }
  return (
    <section className="mt-10 border-t border-white/10 pt-6">
      <h2 className="text-xl font-black">Search TMDB live</h2>
      <p className="mt-1 text-sm text-zinc-400">Beyond the 126-title demo catalogue: search TMDB&apos;s full movie database for real posters and ratings.</p>
      <div className="mt-4 flex flex-col gap-3 sm:flex-row">
        <input value={query} onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && search()}
          className="flex-1 rounded-full border border-white/15 bg-white/[0.05] px-5 py-3 outline-none focus:border-amber-400"
          placeholder="e.g. Manjummel Boys, Oppenheimer, Oldboy…" />
        <button onClick={search} disabled={busy}
          className="rounded-full border border-amber-400/60 px-6 py-3 font-bold text-amber-300 disabled:opacity-50">
          {busy ? "Searching…" : "Search TMDB"}
        </button>
      </div>
      {notice && <p className="mt-4 rounded-xl border border-amber-400/40 bg-amber-400/10 px-4 py-3 text-sm text-amber-200">{notice}</p>}
      {results && results.length > 0 && (
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {results.map((m) => (
            <article key={m.tmdb_id} className="flex gap-3 rounded-2xl border border-white/10 bg-white/[0.04] p-3">
              {m.poster_url ? (
                <div className="relative h-32 w-[86px] shrink-0 overflow-hidden rounded-lg">
                  <Image src={m.poster_url} alt={`${m.title} poster`} fill sizes="86px" className="object-cover" />
                </div>
              ) : (
                <div className="flex h-32 w-[86px] shrink-0 items-center justify-center rounded-lg bg-white/10 text-xs text-zinc-400">No poster</div>
              )}
              <div className="min-w-0">
                <h3 className="font-bold leading-tight">{m.title} {m.year && <span className="text-zinc-500">({m.year})</span>}</h3>
                <p className="mt-0.5 text-xs text-zinc-400">
                  {m.rating != null && <>TMDB ★ {m.rating.toFixed(1)}</>}
                  {m.language && <> · {m.language.toUpperCase()}</>}
                </p>
                {m.overview && <p className="mt-1 line-clamp-4 text-sm leading-relaxed text-zinc-300">{m.overview}</p>}
              </div>
            </article>
          ))}
        </div>
      )}
      {results && results.length > 0 && <p className="mt-3 text-xs text-zinc-500">Posters, overviews &amp; ratings via TMDB.</p>}
    </section>
  );
}
