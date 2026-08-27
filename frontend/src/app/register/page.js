"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

export default function Register() {
  const router = useRouter();
  const [form, setForm] = useState({ fullName: "", email: "", password: "", role: "investigator" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => { if (localStorage.getItem("token")) router.push("/"); }, 0);
    return () => window.clearTimeout(timer);
  }, [router]);
  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));

  const submit = async (event) => {
    event.preventDefault(); setLoading(true); setError("");
    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const response = await fetch(`${apiUrl}/auth/register`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: form.email, password: form.password, full_name: form.fullName, role: form.role }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Registration failed");
      localStorage.setItem("token", data.access_token);
      localStorage.setItem("user", JSON.stringify({ id: data.user_id, email: data.email, role: data.role }));
      router.push("/");
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  };

  return <div className="min-h-screen bg-[#f4f7f5] px-6 py-12"><main className="mx-auto max-w-lg border border-zinc-200 bg-white p-7 shadow-sm"><div className="flex items-center gap-3"><div className="flex h-10 w-10 items-center justify-center bg-emerald-800 font-black text-white">BL</div><div><p className="font-semibold">BankLens</p><p className="text-xs text-zinc-500">Create analyst access</p></div></div><h1 className="mt-8 text-2xl font-semibold">Set up your workspace account</h1><p className="mt-2 text-sm text-zinc-500">Use synthetic or anonymized customer data in this project environment.</p>
    {error && <div className="mt-5 border-l-4 border-red-500 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}
    <form onSubmit={submit} className="mt-7 space-y-5"><label className="block"><span className="text-xs font-semibold uppercase text-zinc-500">Full name</span><input required value={form.fullName} onChange={update("fullName")} className="mt-2 w-full border border-zinc-300 px-3 py-3 text-sm outline-none focus:border-emerald-700" /></label><label className="block"><span className="text-xs font-semibold uppercase text-zinc-500">Email</span><input type="email" required value={form.email} onChange={update("email")} className="mt-2 w-full border border-zinc-300 px-3 py-3 text-sm outline-none focus:border-emerald-700" /></label><label className="block"><span className="text-xs font-semibold uppercase text-zinc-500">Password</span><input type="password" required minLength={8} value={form.password} onChange={update("password")} className="mt-2 w-full border border-zinc-300 px-3 py-3 text-sm outline-none focus:border-emerald-700" /></label><label className="block"><span className="text-xs font-semibold uppercase text-zinc-500">Role</span><select value={form.role} onChange={update("role")} className="mt-2 w-full border border-zinc-300 bg-white px-3 py-3 text-sm"><option value="investigator">Underwriting analyst</option><option value="research_analyst">Portfolio analyst</option><option value="auditor">Model reviewer</option><option value="administrator">Administrator</option></select></label><button disabled={loading} className="w-full bg-emerald-800 px-4 py-3 text-sm font-semibold text-white hover:bg-emerald-900 disabled:opacity-50">{loading ? "Creating account..." : "Create account"}</button></form>
    <p className="mt-6 text-sm text-zinc-500">Already registered? <Link href="/login" className="font-semibold text-emerald-700">Sign in</Link></p>
  </main></div>;
}
