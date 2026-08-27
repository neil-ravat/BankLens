"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import { apiCall } from "@/lib/api";

export default function SystemAuditPage() {
  const router = useRouter();
  const [audit, setAudit] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const timer = window.setTimeout(async () => {
      try { setAudit(await apiCall("/system/audit")); }
      catch (err) { if (err.status === 401) router.replace("/login"); else setError(err.message); }
    }, 0);
    return () => window.clearTimeout(timer);
  }, [router]);

  const metrics = audit ? [["Customer cases", audit.cases], ["Source documents", audit.documents], ["Analysis snapshots", audit.statement_analyses], ["Narration signals", audit.narration_signals]] : [];

  return <div className="flex min-h-screen bg-[#f4f7f5] text-zinc-900"><Sidebar /><main className="min-w-0 flex-1 px-6 py-7 md:px-10">
    <header className="flex flex-wrap items-end justify-between gap-5 border-b border-zinc-200 pb-6"><div><p className="text-xs font-semibold uppercase text-emerald-700">Operational record</p><h1 className="mt-2 text-2xl font-semibold">System audit</h1><p className="mt-2 text-sm text-zinc-500">Read-only runtime and persistence summary for the statement-intelligence workspace.</p></div>{audit && <span className="border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800">Database {audit.database}</span>}</header>
    {error && <div className="mt-6 border-l-4 border-red-500 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}
    {!audit && !error && <p className="mt-7 text-sm text-zinc-500">Reading audit records...</p>}
    {audit && <><section className="grid grid-cols-2 gap-4 py-7 lg:grid-cols-4">{metrics.map(([label, value]) => <div key={label} className="border border-zinc-200 bg-white px-5 py-4 shadow-sm"><p className="text-xs font-semibold uppercase text-zinc-500">{label}</p><p className="mt-2 text-3xl font-semibold">{value}</p></div>)}</section><section className="border border-zinc-200 bg-white p-6 shadow-sm"><h2 className="font-semibold">Runtime details</h2><dl className="mt-5 grid gap-5 text-sm md:grid-cols-3"><div><dt className="text-zinc-500">Service</dt><dd className="mt-1 font-semibold">{audit.service}</dd></div><div><dt className="text-zinc-500">API version</dt><dd className="mt-1 font-mono">{audit.version}</dd></div><div><dt className="text-zinc-500">Latest analysis</dt><dd className="mt-1">{audit.last_analysis_at ? new Date(audit.last_analysis_at).toLocaleString() : "No runs yet"}</dd></div></dl></section></>}
  </main></div>;
}
