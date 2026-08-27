"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import { apiCall } from "@/lib/api";

const bands = {
  low: "border-emerald-200 bg-emerald-50 text-emerald-800",
  moderate: "border-amber-200 bg-amber-50 text-amber-800",
  high: "border-orange-200 bg-orange-50 text-orange-800",
  critical: "border-red-200 bg-red-50 text-red-800",
};

export default function PortfolioOverview() {
  const router = useRouter();
  const [cases, setCases] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const timer = window.setTimeout(async () => {
      try { setCases(await apiCall("/cases")); }
      catch (error) { if (error.status === 401) router.replace("/login"); }
      finally { setLoading(false); }
    }, 0);
    return () => window.clearTimeout(timer);
  }, [router]);

  const counts = useMemo(() => cases.reduce((acc, item) => {
    const band = item.classification || "pending";
    acc[band] = (acc[band] || 0) + 1;
    return acc;
  }, {}), [cases]);
  const analyzed = cases.filter((item) => item.status === "analyzed").length;

  if (loading) return <div className="flex h-screen items-center justify-center bg-[#f4f7f5] text-sm text-zinc-600">Loading portfolio...</div>;

  return <div className="flex min-h-screen bg-[#f4f7f5] text-zinc-900">
    <Sidebar />
    <main className="min-w-0 flex-1 px-6 py-7 md:px-10">
      <header className="flex flex-wrap items-end justify-between gap-5 border-b border-zinc-200 pb-6">
        <div><p className="text-xs font-semibold uppercase text-emerald-700">Portfolio monitoring</p><h1 className="mt-2 text-2xl font-semibold">Bank statement intelligence</h1><p className="mt-2 text-sm text-zinc-500">Income, obligations, repayment behavior, and risk signals across customer cases.</p></div>
        <Link href="/cases" className="bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-900">Open customer registry</Link>
      </header>

      <section className="grid grid-cols-2 gap-4 py-7 lg:grid-cols-5">
        {[["Total cases", cases.length], ["Analyzed", analyzed], ["Low risk", counts.low || 0], ["Elevated risk", (counts.moderate || 0) + (counts.high || 0)], ["Critical", counts.critical || 0]].map(([label, value]) => <div key={label} className="border border-zinc-200 bg-white px-5 py-4 shadow-sm"><p className="text-xs font-semibold uppercase text-zinc-500">{label}</p><p className="mt-2 text-3xl font-semibold">{value}</p></div>)}
      </section>

      <section className="border border-zinc-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-zinc-200 px-5 py-4"><div><h2 className="font-semibold">Recent customer reviews</h2><p className="mt-1 text-xs text-zinc-500">Latest cases and current financial-risk bands.</p></div><Link href="/cases" className="text-sm font-semibold text-emerald-700">View all</Link></div>
        {cases.length ? <div className="divide-y divide-zinc-100">{cases.slice(0, 8).map((item) => <button key={item.id} onClick={() => router.push(`/cases/${item.id}`)} className="grid w-full grid-cols-[1fr_auto] items-center gap-4 px-5 py-4 text-left hover:bg-zinc-50 md:grid-cols-[1fr_150px_130px_auto]">
          <div className="min-w-0"><p className="truncate text-sm font-semibold">{item.name}</p><p className="mt-1 truncate text-xs text-zinc-500">{item.description || "Customer bank-statement review"}</p></div>
          <span className="hidden text-xs capitalize text-zinc-500 md:block">{item.status}</span>
          <span className={`hidden w-fit border px-2 py-1 text-xs font-bold uppercase md:block ${bands[item.classification] || "border-zinc-200 bg-zinc-50 text-zinc-500"}`}>{item.classification || "pending"}</span>
          <span className="text-sm font-semibold text-emerald-700">Review →</span>
        </button>)}</div> : <div className="px-5 py-16 text-center"><p className="font-semibold">No customer cases yet</p><p className="mt-2 text-sm text-zinc-500">Create the first case and upload a bank-statement CSV.</p></div>}
      </section>
    </main>
  </div>;
}
