"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import { apiCall } from "@/lib/api";

const bands = {
  low: "border-emerald-200 bg-emerald-50 text-emerald-800",
  moderate: "border-amber-200 bg-amber-50 text-amber-800",
  high: "border-orange-200 bg-orange-50 text-orange-800",
  critical: "border-red-200 bg-red-50 text-red-800",
};

export default function CustomerCases() {
  const router = useRouter();
  const [cases, setCases] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");

  const loadCases = async () => {
    try { setCases(await apiCall("/cases")); }
    catch (err) { if (err.status === 401) router.replace("/login"); else setError(err.message); }
    finally { setLoading(false); }
  };

  useEffect(() => {
    const timer = window.setTimeout(() => { void loadCases(); }, 0);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  const createCase = async (event) => {
    event.preventDefault(); setCreating(true); setError("");
    try {
      const created = await apiCall("/cases", { method: "POST", body: JSON.stringify({ name, description }) });
      setModalOpen(false); setName(""); setDescription(""); router.push(`/cases/${created.id}`);
    } catch (err) { setError(err.message); }
    finally { setCreating(false); }
  };

  if (loading) return <div className="flex h-screen items-center justify-center bg-[#f4f7f5] text-sm text-zinc-600">Loading customer registry...</div>;

  return <div className="flex min-h-screen bg-[#f4f7f5] text-zinc-900">
    <Sidebar />
    <main className="min-w-0 flex-1 px-6 py-7 md:px-10">
      <header className="flex flex-wrap items-end justify-between gap-5 border-b border-zinc-200 pb-6">
        <div><p className="text-xs font-semibold uppercase text-emerald-700">Underwriting operations</p><h1 className="mt-2 text-2xl font-semibold">Customer case registry</h1><p className="mt-2 text-sm text-zinc-500">Create and review bank-statement analysis cases.</p></div>
        <button onClick={() => setModalOpen(true)} className="bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-900">New customer case</button>
      </header>
      {error && <div className="mt-5 border-l-4 border-red-500 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}

      <section className="mt-7 border border-zinc-200 bg-white shadow-sm">
        {cases.length ? <div className="overflow-x-auto"><table className="w-full min-w-[850px] text-left text-sm"><thead className="bg-zinc-50 text-xs font-semibold uppercase text-zinc-500"><tr><th className="px-5 py-3">Customer case</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Risk band</th><th className="px-5 py-3">Statements</th><th className="px-5 py-3">Created</th><th className="px-5 py-3"></th></tr></thead><tbody className="divide-y divide-zinc-100">{cases.map((item) => <tr key={item.id} className="hover:bg-zinc-50">
          <td className="max-w-md px-5 py-4"><p className="font-semibold">{item.name}</p><p className="mt-1 truncate text-xs text-zinc-500">{item.description || "Bank-statement behavior review"}</p></td>
          <td className="px-5 py-4 capitalize text-zinc-600">{item.status}</td>
          <td className="px-5 py-4"><span className={`border px-2 py-1 text-xs font-bold uppercase ${bands[item.classification] || "border-zinc-200 bg-zinc-50 text-zinc-500"}`}>{item.classification || "pending"}</span></td>
          <td className="px-5 py-4 font-mono text-xs">{item.documents?.length || 0}</td>
          <td className="px-5 py-4 text-xs text-zinc-500">{new Date(item.created_at).toLocaleDateString("en-IN")}</td>
          <td className="px-5 py-4 text-right"><button onClick={() => router.push(`/cases/${item.id}`)} className="font-semibold text-emerald-700 hover:text-emerald-900">Open review →</button></td>
        </tr>)}</tbody></table></div> : <div className="px-6 py-20 text-center"><p className="font-semibold">No customer cases</p><p className="mt-2 text-sm text-zinc-500">Create a case to begin narration and cash-flow analysis.</p><button onClick={() => setModalOpen(true)} className="mt-5 bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white">Create first case</button></div>}
      </section>
    </main>

    {modalOpen && <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/35 p-4"><div className="w-full max-w-lg border border-zinc-200 bg-white p-6 shadow-xl"><div className="flex items-start justify-between"><div><h2 className="text-lg font-semibold">Create customer case</h2><p className="mt-1 text-sm text-zinc-500">Use a synthetic or anonymized identifier only.</p></div><button onClick={() => setModalOpen(false)} className="px-2 text-xl text-zinc-400 hover:text-zinc-700" aria-label="Close">×</button></div>
      <form onSubmit={createCase} className="mt-6 space-y-5"><label className="block"><span className="text-xs font-semibold uppercase text-zinc-500">Case name</span><input required value={name} onChange={(event) => setName(event.target.value)} placeholder="Customer 0247 · Personal loan review" className="mt-2 w-full border border-zinc-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-700" /></label><label className="block"><span className="text-xs font-semibold uppercase text-zinc-500">Review context</span><textarea value={description} onChange={(event) => setDescription(event.target.value)} placeholder="Applicant bank-statement review for unsecured lending" className="mt-2 h-24 w-full resize-none border border-zinc-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-700" /></label>{error && <p className="text-sm text-red-700">{error}</p>}<div className="flex justify-end gap-3"><button type="button" onClick={() => setModalOpen(false)} className="border border-zinc-300 px-4 py-2 text-sm font-semibold text-zinc-700">Cancel</button><button disabled={creating} className="bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{creating ? "Creating..." : "Create case"}</button></div></form>
    </div></div>}
  </div>;
}
