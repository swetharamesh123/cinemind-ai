import type { Metadata } from "next";
import "./globals.css";
import { Nav } from "@/components/ui";
export const metadata: Metadata = {
  title: "CineMind — Agentic Movie Companion",
  description: "Describe your mood; six agents find, rank and explain movies that fit your taste.",
};
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en"><body>
      <Nav />
      <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
      <footer className="border-t border-white/10 py-6 text-center text-xs text-zinc-500">
        CineMind · demo catalogue with original synopses · deterministic demo mode, no API key needed
        <span className="mt-1 block">This product uses the TMDB API but is not endorsed or certified by TMDB.</span>
      </footer>
    </body></html>
  );
}
