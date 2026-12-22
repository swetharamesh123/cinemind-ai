"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api, guestId, type Movie, type Profile } from "@/lib/api";
import { BarChart, Poster } from "@/components/ui";
export default function ProfilePage() {
  const [movies, setMovies] = useState<Movie[]>([]);
  const [genres, setGenres] = useState<string[]>([]);
  const [moods, setMoods] = useState<string[]>([]);
  const [picks, setPicks] = useState<string[]>([]);
  const [selGenres, setSelGenres] = useState<string[]>([]);
  const [selMoods, setSelMoods] = useState<string[]>([]);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [msg, setMsg] = useState("");
  useEffect(() => {
    api<{ movies: Movie[]; genres: string[]; moods: string[] }>("/api/movies?limit=126")
      .then((d) => { setMovies(d.movies); setGenres(d.genres); setMoods(d.moods.slice(0, 18)); }).catch(() => {});
    api<Profile>(`/api/profile?guest_id=${guestId()}`).then((p) => { setProfile(p); setPicks(p.picks); }).catch(() => {});
  }, []);
  const toggle = (list: string[], set: (v: string[]) => void, v: string) =>
    set(list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);
  async function save() {
    const p = await api<Profile>("/api/profile/onboarding", {
      method: "POST", body: JSON.stringify({ guest_id: guestId(), picks, genres: selGenres, moods: selMoods }),
    });
    setProfile(p); setMsg("Taste profile saved — recommendations will now rank against it.");
  }
  const featured = movies.filter((m) => m.rating >= 8.3).slice(0, 24);
  return (
    <div>
      <h1 className="text-3xl font-black">Your taste profile</h1>
      <p className="mt-1 text-zinc-400">Pick 5+ movies you love, plus favourite genres and moods. The Taste agent turns this into weighted vectors.</p>
      {msg && <p className="mt-4 rounded-xl border border-amber-400/40 bg-amber-400/10 px-4 py-3 text-sm text-amber-200">{msg} <Link className="underline" href="/discover">Try Discover →</Link></p>}
      <h2 className="mt-6 font-bold">Loved movies ({picks.length} picked)</h2>
      <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {featured.map((m) => (
          <button key={m.id} onClick={() => toggle(picks, setPicks, m.id)}
            className={`rounded-2xl border p-1 text-left ${picks.includes(m.id) ? "border-amber-400 ring-2 ring-amber-400/50" : "border-white/10"}`}>
            <Poster movie={m} />
          </button>
        ))}
      </div>
      <h2 className="mt-6 font-bold">Genres</h2>
      <div className="mt-2 flex flex-wrap gap-2">
        {genres.map((g) => (
          <button key={g} onClick={() => toggle(selGenres, setSelGenres, g)}
            className={`rounded-full border px-3 py-1.5 text-sm ${selGenres.includes(g) ? "border-amber-400 bg-amber-400/20 text-amber-200" : "border-white/15 text-zinc-300"}`}>{g}</button>
        ))}
      </div>
      <h2 className="mt-6 font-bold">Moods</h2>
      <div className="mt-2 flex flex-wrap gap-2">
        {moods.map((m) => (
          <button key={m} onClick={() => toggle(selMoods, setSelMoods, m)}
            className={`rounded-full border px-3 py-1.5 text-sm ${selMoods.includes(m) ? "border-amber-400 bg-amber-400/20 text-amber-200" : "border-white/15 text-zinc-300"}`}>{m}</button>
        ))}
      </div>
      <button onClick={save} className="mt-6 rounded-full bg-amber-400 px-6 py-3 font-bold text-black">Save taste profile</button>
      {profile && (
        <div className="mt-10 grid gap-6 sm:grid-cols-2">
          {Object.entries(profile.top_preferences).map(([cat, items]) => (
            <div key={cat} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
              <h3 className="mb-3 font-bold capitalize">{cat}</h3>
              <BarChart data={items} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
