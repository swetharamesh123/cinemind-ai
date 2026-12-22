export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
export interface Movie {
  id: string; title: string; year: number; genres: string[]; runtime_min: number;
  rating: number; language: string; moods: string[]; themes: string[]; synopsis: string;
  family_safe: boolean; demo_data: boolean; where_to_watch: string;
  match_pct?: number; explanation?: string; similarity?: number;
  score_breakdown?: { semantic: number; taste_fit: number; quality: number; diversity_penalty: number; final_score: number };
  per_person_fit?: number[];
}
export interface AgentEvent { agent: string; status: string; summary: string; detail: Record<string, unknown>; latency_ms: number; }
export interface RecommendResult {
  blocked: string | null; intent: Record<string, unknown>; results: Movie[]; trace: AgentEvent[];
  latency_ms: number; provider: string; demo_mode: boolean; critic_swaps?: number; run_id?: number;
  group_members?: string[];
}
export interface Profile {
  guest_id: string; weights: Record<string, Record<string, number>>;
  top_preferences: Record<string, { name: string; weight: number }[]>;
  picks: string[]; liked: string[]; disliked: string[]; watched: string[]; watchlist: string[];
}
export function guestId(): string {
  if (typeof window === "undefined") return "guest";
  let id = localStorage.getItem("cinemind-guest");
  if (!id) { id = "guest-" + Math.random().toString(36).slice(2, 10); localStorage.setItem("cinemind-guest", id); }
  return id;
}
export function authHeaders(): Record<string, string> {
  if (typeof window === "undefined") return {};
  const t = localStorage.getItem("cinemind-token");
  return t ? { Authorization: `Bearer ${t}` } : {};
}
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(API_URL + path, {
    ...init, headers: { "Content-Type": "application/json", ...authHeaders(), ...(init?.headers ?? {}) },
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json() as Promise<T>;
}
export async function streamRecommend(
  body: { guest_id: string; query: string; limit?: number; family_mode?: boolean },
  onAgent: (e: AgentEvent) => void,
): Promise<RecommendResult> {
  const res = await fetch(API_URL + "/api/recommend/stream", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!res.ok || !res.body) throw new Error(`Stream failed: ${res.status}`);
  const reader = res.body.getReader(); const decoder = new TextDecoder();
  let buffer = ""; let final: RecommendResult | null = null;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n"); buffer = parts.pop() ?? "";
    for (const part of parts) {
      const event = /event: (\w+)/.exec(part)?.[1];
      const data = /data: ([\s\S]*)/.exec(part)?.[1];
      if (!data) continue;
      if (event === "agent") onAgent(JSON.parse(data) as AgentEvent);
      if (event === "final") final = JSON.parse(data) as RecommendResult;
    }
  }
  if (!final) throw new Error("No final result in stream");
  return final;
}
export interface TmdbSearchResult {
  tmdb_id: number; title: string; year: number | null; overview: string | null;
  rating: number | null; poster_url: string | null; backdrop_url?: string | null; language: string | null;
}
export interface TmdbProvider { name: string; type: "flatrate" | "rent" | "buy"; }
export interface TmdbEnrichment {
  connected: boolean; available: boolean; message: string | null;
  title: string; year: number | null; tmdb_id: number | null;
  poster_url: string | null; overview: string | null; rating: number | null;
  language: string | null; where_to_watch: TmdbProvider[];
  region: string; watch_link: string | null;
}
export interface TmdbSearchResponse {
  connected: boolean; available: boolean; message: string | null; results: TmdbSearchResult[];
}
/** Real poster/overview/rating + India providers for a catalogue movie.
 *  Resolves with connected:false (demo placeholders stay) when the API has
 *  no TMDB_API_KEY; rejects only if the CineMind API itself is unreachable. */
export function fetchTmdbEnrichment(movieId: string): Promise<TmdbEnrichment> {
  return api<TmdbEnrichment>(`/api/movies/${encodeURIComponent(movieId)}/enrich`);
}
export function searchTmdb(query: string): Promise<TmdbSearchResponse> {
  return api<TmdbSearchResponse>(`/api/tmdb/search?q=${encodeURIComponent(query)}`);
}
const PROVIDER_LABEL: Record<TmdbProvider["type"], string> = {
  flatrate: "stream", rent: "rent", buy: "buy",
};
export function formatProviders(providers: TmdbProvider[]): string {
  return providers.map((p) => `${p.name} (${PROVIDER_LABEL[p.type] ?? p.type})`).join(" · ");
}
export function posterGradient(id: string): string {
  let h = 0; for (const c of id) h = (h * 31 + c.charCodeAt(0)) % 360;
  return `linear-gradient(150deg, hsl(${h} 70% 32%), hsl(${(h + 60) % 360} 75% 16%) 70%)`;
}

export interface TmdbHomeResponse {
  connected: boolean; available: boolean; message: string | null;
  trending: TmdbSearchResult[]; indian: TmdbSearchResult[];
}
export function fetchTmdbHome(): Promise<TmdbHomeResponse> {
  return api<TmdbHomeResponse>(`/api/tmdb/home`);
}
