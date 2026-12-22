"use client";
import { useState } from "react";
import { api } from "@/lib/api";
export default function LoginPage() {
  const [email, setEmail] = useState("admin@cinemind.ai");
  const [password, setPassword] = useState("demo1234");
  const [msg, setMsg] = useState("");
  async function login() {
    try {
      const d = await api<{ token: string; email: string }>("/api/auth/login",
        { method: "POST", body: JSON.stringify({ email, password }) });
      localStorage.setItem("cinemind-token", d.token);
      setMsg(`Logged in as ${d.email}. Evals, traces and metrics are unlocked.`);
    } catch { setMsg("Login failed — check credentials / API."); }
  }
  return (
    <div className="mx-auto max-w-md">
      <h1 className="text-3xl font-black">Login</h1>
      <p className="mt-1 text-sm text-zinc-400">Demo admin is prefilled. Guest discovery needs no login.</p>
      <div className="mt-5 space-y-3">
        <input value={email} onChange={(e) => setEmail(e.target.value)}
          className="w-full rounded-xl border border-white/15 bg-white/[0.05] px-4 py-3 outline-none focus:border-amber-400" />
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
          className="w-full rounded-xl border border-white/15 bg-white/[0.05] px-4 py-3 outline-none focus:border-amber-400" />
        <button onClick={login} className="w-full rounded-full bg-amber-400 py-3 font-bold text-black">Login</button>
        {msg && <p className="text-sm text-amber-200">{msg}</p>}
      </div>
    </div>
  );
}
