"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { fetchTmdbHome, posterGradient, type TmdbSearchResult } from "@/lib/api";

const AGENTS = [
  ["Intent", "Parses mood, occasion, constraints and reference movies from plain English."],
  ["Taste", "Loads your learned profile — genres, moods, themes, languages, eras."],
  ["Retrieval", "Hybrid TF-IDF semantic search over the catalogue."],
  ["Ranking", "Semantic + taste + quality, with an MMR diversity penalty."],
  ["Explainer", "Grounded why-this-fits-you reasons from catalogue fields only."],
  ["Critic", "Swaps out anything violating runtime, language, family or watched rules."],
];

function PosterCard({ m, rank, fluid }: { m: TmdbSearchResult; rank?: number; fluid?: boolean }) {
  return (
    <Link href="/discover" className={`group relative shrink-0 snap-start ${fluid ? "w-full" : "w-32 sm:w-40"}`}>
      {rank !== undefined && (
        <span className="absolute -left-1 bottom-8 z-10 text-6xl font-black text-transparent [-webkit-text-stroke:2px_#fbbf24] drop-shadow">
          {rank}
        </span>
      )}
      <div className="overflow-hidden rounded-xl border border-white/10 shadow-lg transition duration-300 group-hover:scale-[1.04] group-hover:border-amber-400/60">
        {m.poster_url ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={m.poster_url} alt={m.title} loading="lazy" className="aspect-[2/3] w-full object-cover" />
        ) : (
          <div className="flex aspect-[2/3] w-full items-end p-3 font-bold" style={{ background: posterGradient(m.title) }}>
            {m.title}
          </div>
        )}
      </div>
      <div className="mt-2 truncate text-sm font-semibold">{m.title}</div>
      <div className="text-xs text-zinc-400">
        {m.year ?? ""}{m.rating ? ` · ★ ${m.rating}` : ""}
      </div>
    </Link>
  );
}

function Row({ title, movies, ranked }: { title: string; movies: TmdbSearchResult[]; ranked?: boolean }) {
  if (!movies.length) return null;
  return (
    <section className="mt-10">
      <h2 className="text-xl font-black sm:text-2xl">{title}</h2>
      <div className="-mx-4 mt-4 flex snap-x gap-3 overflow-x-auto px-4 pb-2">
        {movies.map((m, i) => (
          <PosterCard key={m.tmdb_id} m={m} rank={ranked ? i + 1 : undefined} />
        ))}
      </div>
    </section>
  );
}

export default function Home() {
  const [trending, setTrending] = useState<TmdbSearchResult[]>([]);
  const [indian, setIndian] = useState<TmdbSearchResult[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    fetchTmdbHome()
      .then((d) => { setTrending(d.trending); setIndian(d.indian); })
      .catch(() => {})
      .finally(() => setLoaded(true));
  }, []);

  const hero = trending.find((m) => m.backdrop_url) ?? trending[0];

  return (
    <div>
      <section className="relative -mx-4 -mt-8 overflow-hidden px-4 pb-10 pt-16 sm:rounded-b-3xl">
        {hero?.backdrop_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={hero.backdrop_url} alt="" className="absolute inset-0 h-full w-full object-cover opacity-50" />
        )}
        <div className="absolute inset-0 bg-gradient-to-t from-[#0a0a0a] via-black/40 to-black/20" />
        <div className="relative">
          <p className="text-xs font-bold uppercase tracking-[0.25em] text-amber-400">
            Agentic AI · React · TypeScript · FastAPI
          </p>
          <h1 className="mt-3 max-w-3xl text-4xl font-black leading-[1.05] drop-shadow sm:text-6xl">
            “Like Interstellar, but shorter — Friday night with friends.”
          </h1>
          <p className="mt-4 max-w-2xl text-base text-zinc-200 sm:text-lg">
            Describe your mood in plain words. Six agents understand the ask, search
            semantically, rank against your taste, explain every pick — and police
            your constraints.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/discover" className="rounded-full bg-amber-400 px-6 py-3 font-black text-black transition hover:bg-amber-300">
              ▶ Ask CineMind
            </Link>
            <Link href="/profile" className="rounded-full bg-white/15 px-6 py-3 font-bold backdrop-blur transition hover:bg-white/25">
              Build my taste profile
            </Link>
            <Link href="/group" className="rounded-full bg-white/15 px-6 py-3 font-bold backdrop-blur transition hover:bg-white/25">
              Group movie night
            </Link>
          </div>
          {hero && (
            <p className="mt-6 text-xs uppercase tracking-widest text-zinc-400">
              Backdrop: {hero.title} ({hero.year}) · trending this week on TMDB
            </p>
          )}
        </div>
      </section>

      {!loaded && (
        <div className="mt-10 flex gap-3 overflow-hidden" aria-hidden>
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="aspect-[2/3] w-32 shrink-0 animate-pulse rounded-xl bg-white/10 sm:w-40" />
          ))}
        </div>
      )}

      <Row title="🔥 Trending this week" movies={trending} ranked />
      <Row title="🇮🇳 Indian cinema spotlight" movies={indian} />

      {trending.length > 0 && (
        <section className="mt-12">
          <h2 className="text-xl font-black sm:text-2xl">The poster wall</h2>
          <p className="mt-1 text-sm text-zinc-400">
            Real posters, ratings and where-to-watch (India) via TMDB.
          </p>
          <div className="mt-4 grid grid-cols-3 gap-3 sm:grid-cols-4 lg:grid-cols-6">
            {[...trending, ...indian].slice(0, 18).map((m) => (
              <PosterCard key={`wall-${m.tmdb_id}`} m={m} fluid />
            ))}
          </div>
        </section>
      )}

      <h2 className="mt-14 text-2xl font-black">The agent pipeline</h2>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {AGENTS.map(([name, desc], i) => (
          <div key={name} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
            <div className="text-xs font-bold uppercase tracking-widest text-amber-400">Agent {i + 1}</div>
            <div className="mt-1 text-lg font-bold">{name}</div>
            <p className="mt-1 text-sm text-zinc-300">{desc}</p>
          </div>
        ))}
      </div>
      <div className="mt-10 grid gap-3 sm:grid-cols-3">
        {[["Learns from feedback", "Every like, dislike, watched and watchlist tap updates weighted taste vectors you can inspect."],
          ["Explainable by design", "Match %, score breakdown and grounded reasons on every card — no black box."],
          ["Indian + world cinema", "Hindi, Tamil, Telugu, Malayalam, Kannada, Marathi and world cinema in one catalogue."]].map(([t, d]) => (
          <div key={t} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
            <div className="font-bold">{t}</div><p className="mt-1 text-sm text-zinc-300">{d}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
