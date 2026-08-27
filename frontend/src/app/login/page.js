"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

export default function Login() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => { if (localStorage.getItem("token")) router.push("/"); }, 0);
    return () => window.clearTimeout(timer);
  }, [router]);

  const submit = async (event) => {
    event.preventDefault(); setLoading(true); setError("");
    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const response = await fetch(`${apiUrl}/auth/login`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Authentication failed");
      localStorage.setItem("token", data.access_token);
      localStorage.setItem("user", JSON.stringify({ id: data.user_id, email: data.email, role: data.role }));
      router.push("/");
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  };

  return <div className="grid min-h-screen bg-[#f4f7f5] lg:grid-cols-[1fr_520px]">
    <section className="hidden bg-[#13251f] p-14 text-white lg:flex lg:flex-col lg:justify-between"><div className="flex items-center gap-3"><div className="flex h-10 w-10 items-center justify-center bg-emerald-400 font-black text-[#13251f]">BL</div><span className="font-semibold">BankLens</span></div><div className="max-w-xl"><p className="text-xs font-semibold uppercase text-emerald-300">Transaction narration intelligence</p><h1 className="mt-4 text-4xl font-semibold leading-tight">Trace financial behavior back to every transaction.</h1><p className="mt-5 max-w-lg text-base leading-7 text-emerald-50/65">Income identification, obligation detection, cash-flow stability, repayment signals, and grounded analyst summaries in one review workspace.</p></div><p className="text-xs text-emerald-100/45">Decision support only · Human underwriting review required</p></section>
    <main className="flex items-center justify-center px-6 py-12"><div className="w-full max-w-sm"><div className="mb-8 lg:hidden"><div className="flex h-10 w-10 items-center justify-center bg-emerald-800 font-black text-white">BL</div></div><p className="text-xs font-semibold uppercase text-emerald-700">Analyst access</p><h2 className="mt-2 text-2xl font-semibold">Sign in to BankLens</h2><p className="mt-2 text-sm text-zinc-500">Continue to the statement-intelligence workspace.</p>
      {error && <div className="mt-5 border-l-4 border-red-500 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}
      <form onSubmit={submit} className="mt-7 space-y-5"><label className="block"><span className="text-xs font-semibold uppercase text-zinc-500">Email</span><input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} className="mt-2 w-full border border-zinc-300 bg-white px-3 py-3 text-sm outline-none focus:border-emerald-700" placeholder="analyst@example.com" /></label><label className="block"><span className="text-xs font-semibold uppercase text-zinc-500">Password</span><input type="password" required value={password} onChange={(event) => setPassword(event.target.value)} className="mt-2 w-full border border-zinc-300 bg-white px-3 py-3 text-sm outline-none focus:border-emerald-700" /></label><button disabled={loading} className="w-full bg-emerald-800 px-4 py-3 text-sm font-semibold text-white hover:bg-emerald-900 disabled:opacity-50">{loading ? "Signing in..." : "Sign in"}</button></form>
      <p className="mt-6 text-sm text-zinc-500">New workspace? <Link href="/register" className="font-semibold text-emerald-700">Create analyst account</Link></p>
    </div></main>
  </div>;
}
