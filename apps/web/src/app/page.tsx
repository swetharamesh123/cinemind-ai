import Link from "next/link";
const AGENTS = [
  ["Intent", "Parses mood, occasion, constraints and reference movies from plain English."],
  ["Taste", "Loads your learned profile — genres, moods, themes, languages, eras."],
  ["Retrieval", "Hybrid TF-IDF semantic search over the catalogue."],
  ["Ranking", "Semantic + taste + quality, with an MMR diversity penalty."],
  ["Explainer", "Grounded why-this-fits-you reasons from catalogue fields only."],
  ["Critic", "Swaps out anything violating runtime, language, family or watched rules."],
];
export default function Home() {
  return (
    <div>
      <p className="text-sm font-semibold uppercase tracking-widest text-amber-400">Portfolio project · React · TypeScript · FastAPI · Agentic AI</p>
      <h1 className="mt-3 max-w-3xl text-4xl font-black leading-tight sm:text-5xl">
        “Like Interstellar, but shorter — Friday night with friends.”
      </h1>
      <p className="mt-4 max-w-2xl text-lg text-zinc-300">
        CineMind is an agentic movie companion. Describe your mood in plain words; six agents
        understand the ask, search semantically, rank against your taste profile, explain every
        pick, and police the constraints. Like or dislike anything and the profile — and the
        recommendations — visibly change.
      </p>
      <div className="mt-6 flex flex-wrap gap-3">
        <Link href="/discover" className="rounded-full bg-amber-400 px-5 py-2.5 font-bold text-black">Ask CineMind</Link>
        <Link href="/profile" className="rounded-full border border-white/20 px-5 py-2.5 font-semibold">Build my taste profile</Link>
        <Link href="/group" className="rounded-full border border-white/20 px-5 py-2.5 font-semibold">Group movie night</Link>
      </div>
      <h2 className="mt-12 text-2xl font-black">The agent pipeline</h2>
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
          ["Indian + world cinema", "Hindi, Tamil, Telugu, Malayalam, Kannada, Marathi and world cinema in one demo catalogue."]].map(([t, d]) => (
          <div key={t} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
            <div className="font-bold">{t}</div><p className="mt-1 text-sm text-zinc-300">{d}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
