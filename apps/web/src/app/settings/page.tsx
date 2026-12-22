"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
export default function SettingsPage() {
  const [status, setStatus] = useState<Record<string, unknown> | null>(null);
  useEffect(() => { api<Record<string, unknown>>("/api/settings/status").then(setStatus).catch(() => {}); }, []);
  return (
    <div>
      <h1 className="text-3xl font-black">Settings & status</h1>
      <div className="mt-4 max-w-xl space-y-2 rounded-2xl border border-white/10 bg-white/[0.04] p-5 text-sm">
        {status ? Object.entries(status).map(([k, v]) => (
          <div key={k} className="flex justify-between gap-4">
            <span className="text-zinc-400">{k}</span>
            <span className="font-semibold">{Array.isArray(v) ? v.join(" → ") : String(v)}</span>
          </div>
        )) : <p className="text-zinc-500">API unreachable — start the backend with make api.</p>}
      </div>
      <div className="mt-6 max-w-xl space-y-2 text-sm text-zinc-300">
        <p><b>Demo mode:</b> deterministic agents over a built-in demo catalogue — no API key needed.</p>
        <p><b>OPENAI_API_KEY:</b> enables the OpenAI-compatible provider path (same pipeline, safety and evals).</p>
        <p><b>TMDB_API_KEY:</b> (set on the API) enables real TMDB posters, overviews and ratings in the movie view, India where-to-watch providers, and live TMDB search on Discover. Without it, posters are generated cards and where-to-watch stays a labelled placeholder. Check <b>tmdb_connected</b> above.</p>
        <p><b>Family mode:</b> toggle on Discover excludes adult-rated titles via the Critic agent.</p>
      </div>
    </div>
  );
}
