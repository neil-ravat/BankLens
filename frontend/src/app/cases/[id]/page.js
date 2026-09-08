"use client";

import { use, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import { apiCall } from "@/lib/api";
import { feedbackBySignal } from "@/lib/case-workspace.mjs";

const money = (value = 0) => new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", maximumFractionDigits: 0,
}).format(value);
const percent = (value = 0) => `${Math.round(value * 100)}%`;

const bandStyle = {
  low: "bg-emerald-50 text-emerald-800 border-emerald-200",
  moderate: "bg-amber-50 text-amber-800 border-amber-200",
  high: "bg-orange-50 text-orange-800 border-orange-200",
  critical: "bg-red-50 text-red-800 border-red-200",
};
const severityStyle = {
  low: "bg-sky-50 text-sky-800 border-sky-200",
  medium: "bg-amber-50 text-amber-800 border-amber-200",
  high: "bg-red-50 text-red-800 border-red-200",
};

function Metric({ label, value, detail, tone = "neutral" }) {
  const tones = { neutral: "border-zinc-200", positive: "border-emerald-300", warning: "border-amber-300", danger: "border-red-300" };
  return <div className={`border-l-4 ${tones[tone]} bg-white px-5 py-4 shadow-sm`}>
    <p className="text-xs font-semibold uppercase text-zinc-500">{label}</p>
    <p className="mt-2 text-2xl font-semibold text-zinc-900">{value}</p>
    {detail && <p className="mt-1 text-xs text-zinc-500">{detail}</p>}
  </div>;
}

function EmptyState({ title, children }) {
  return <div className="border border-dashed border-zinc-300 bg-white px-6 py-16 text-center">
    <p className="font-semibold text-zinc-800">{title}</p>
    <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-zinc-500">{children}</p>
  </div>;
}

export default function BankLensWorkspace({ params }) {
  const router = useRouter();
  const { id: caseId } = use(params);
  const [activeTab, setActiveTab] = useState("profile");
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisStep, setAnalysisStep] = useState("");
  const [error, setError] = useState("");
  const [caseData, setCaseData] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [signals, setSignals] = useState([]);
  const [agentReview, setAgentReview] = useState(null);
  const [agentReviews, setAgentReviews] = useState([]);
  const [feedback, setFeedback] = useState([]);
  const [correctionSignal, setCorrectionSignal] = useState(null);
  const [correctionValue, setCorrectionValue] = useState("");
  const [correctionNote, setCorrectionNote] = useState("");
  const [savingFeedback, setSavingFeedback] = useState(false);
  const [agentReviewing, setAgentReviewing] = useState(false);
  const [summaryProvider, setSummaryProvider] = useState("");
  const [narrationQuery, setNarrationQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");

  const fetchWorkspace = async () => {
    try {
      setError("");
      setCaseData(await apiCall(`/cases/${caseId}`));
      try { setTransactions(await apiCall(`/financial/cases/${caseId}/transactions?limit=1000`)); } catch {}
      try {
        setAnalysis(await apiCall(`/intelligence/cases/${caseId}/analysis`));
        setSignals(await apiCall(`/intelligence/cases/${caseId}/signals`));
        try { setFeedback(await apiCall(`/intelligence/cases/${caseId}/feedback`)); } catch {}
        try { setAgentReviews(await apiCall(`/intelligence/cases/${caseId}/agent-reviews`)); } catch {}
        try { setAgentReview(await apiCall(`/intelligence/cases/${caseId}/agent-review`)); } catch {}
      } catch {}
    } catch (err) {
      if (err.status === 401) router.replace("/login"); else setError(err.message);
    } finally { setLoading(false); }
  };

  useEffect(() => {
    const timer = window.setTimeout(() => { void fetchWorkspace(); }, 0);
    return () => window.clearTimeout(timer);
    // The route case ID is the only input that should reload the full workspace.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [caseId]);

  const signalByTransaction = useMemo(() => new Map(signals.map((signal) => [signal.transaction_id, signal])), [signals]);
  const feedbackBySignalId = useMemo(() => feedbackBySignal(feedback), [feedback]);
  const enrichedTransactions = useMemo(() => transactions.map((transaction) => ({ ...transaction, signal: signalByTransaction.get(transaction.id) })).filter((transaction) => {
    const query = narrationQuery.toLowerCase();
    const matchesQuery = !query || transaction.description?.toLowerCase().includes(query) || transaction.signal?.counterparty?.toLowerCase().includes(query);
    return matchesQuery && (categoryFilter === "all" || transaction.signal?.subcategory === categoryFilter);
  }), [transactions, signalByTransaction, narrationQuery, categoryFilter]);
  const categories = useMemo(() => [...new Set(signals.map((signal) => signal.subcategory))].sort(), [signals]);
  const correctionOptions = useMemo(() => [...new Set([...categories, "unknown"])].sort(), [categories]);

  const openCorrection = (signal) => {
    setCorrectionSignal(signal);
    setCorrectionValue(signal.subcategory);
    setCorrectionNote("");
  };

  const saveCorrection = async () => {
    if (!correctionSignal) return;
    setSavingFeedback(true); setError("");
    try {
      const saved = await apiCall(`/intelligence/cases/${caseId}/signals/${correctionSignal.id}/feedback`, {
        method: "POST",
        body: JSON.stringify({ corrected_subcategory: correctionValue, note: correctionNote }),
      });
      setFeedback((current) => [saved, ...current]);
      setCorrectionSignal(null);
    } catch (err) { setError(err.message); }
    finally { setSavingFeedback(false); }
  };

  const uploadStatement = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setError("");
    const formData = new FormData();
    formData.append("file", file);
    try {
      setAnalysisStep("Uploading statement");
      await apiCall(`/cases/${caseId}/documents?file_type=bank_statement`, { method: "POST", body: formData });
      await fetchWorkspace();
    } catch (err) { setError(err.message); }
    finally { setAnalysisStep(""); event.target.value = ""; }
  };

  const runAnalysis = async () => {
    setAnalyzing(true); setError("");
    try {
      setAnalysisStep("Normalizing bank transactions");
      await apiCall(`/financial/cases/${caseId}/normalise`, { method: "POST" });
      setAnalysisStep("Classifying narrations and computing signals");
      await apiCall(`/intelligence/cases/${caseId}/analyze`, { method: "POST" });
      setAgentReview(null);
      setAnalysisStep("Generating grounded assessment");
      const generated = await apiCall(`/intelligence/cases/${caseId}/summary`, { method: "POST" });
      setSummaryProvider(generated.provider);
      await fetchWorkspace(); setActiveTab("profile");
    } catch (err) { setError(err.message); }
    finally { setAnalyzing(false); setAnalysisStep(""); }
  };

  const runAgentReview = async () => {
    setAgentReviewing(true); setError("");
    try {
      const review = await apiCall(`/intelligence/cases/${caseId}/agent-review`, { method: "POST" });
      setAgentReview(review);
      setAgentReviews((current) => [review, ...current.filter((item) => item.id !== review.id)]);
      setActiveTab("agent-review");
    } catch (err) { setError(err.message); }
    finally { setAgentReviewing(false); }
  };

  if (loading) return <div className="flex h-screen items-center justify-center bg-[#f4f7f5] text-sm font-medium text-zinc-600">Loading statement workspace...</div>;
  if (!caseData) return <div className="p-10 text-zinc-800">Case not found.</div>;

  const metrics = analysis?.metrics || {};
  const cashFlow = analysis?.monthly_cash_flow || [];
  const maxFlow = Math.max(...cashFlow.flatMap((row) => [row.credits, row.debits]), 1);
  const tabs = [["profile", "Customer profile"], ["cash-flow", "Cash flow"], ["narrations", "Narration intelligence"], ["risk", "Risk evidence"], ["agent-review", "Agent review"], ["assessment", "AI assessment"], ["sources", "Source files"]];

  return <div className="flex min-h-screen bg-[#f4f7f5] text-zinc-900">
    <Sidebar />
    <main className="min-w-0 flex-1">
      <header className="border-b border-zinc-200 bg-white px-8 py-6">
        <div className="flex flex-wrap items-start justify-between gap-5">
          <div className="min-w-0">
            <button onClick={() => router.push("/cases")} className="mb-3 text-xs font-semibold text-emerald-700 hover:text-emerald-900">← Customer registry</button>
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="truncate text-2xl font-semibold text-zinc-950">{caseData.name}</h1>
              {analysis && <span className={`border px-2.5 py-1 text-xs font-bold uppercase ${bandStyle[analysis.risk_band]}`}>{analysis.risk_band} risk · {Math.round(analysis.risk_score)}/100</span>}
            </div>
            <p className="mt-2 max-w-3xl text-sm text-zinc-500">{caseData.description || "Bank-statement behavior and credit-risk review."}</p>
          </div>
          <div className="flex items-center gap-3">
            <label className="cursor-pointer border border-zinc-300 bg-white px-4 py-2.5 text-sm font-semibold text-zinc-700 hover:bg-zinc-50">Upload statement<input type="file" accept=".csv" onChange={uploadStatement} className="hidden" /></label>
            <button onClick={runAnalysis} disabled={analyzing || caseData.documents?.length === 0} className="bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-900 disabled:cursor-not-allowed disabled:opacity-40">{analyzing ? analysisStep : "Analyze statement"}</button>
            <button onClick={runAgentReview} disabled={agentReviewing || !analysis} className="border border-emerald-700 bg-white px-4 py-2.5 text-sm font-semibold text-emerald-800 hover:bg-emerald-50 disabled:cursor-not-allowed disabled:opacity-40">{agentReviewing ? "Running agent..." : "Run agent review"}</button>
          </div>
        </div>
        {error && <div className="mt-5 border-l-4 border-red-500 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}
        {analysisStep && !analyzing && <p className="mt-4 text-sm text-zinc-500">{analysisStep}</p>}
        <nav className="mt-7 flex gap-6 overflow-x-auto border-b border-zinc-200">
          {tabs.map(([id, label]) => <button key={id} onClick={() => setActiveTab(id)} className={`whitespace-nowrap border-b-2 pb-3 text-sm font-semibold ${activeTab === id ? "border-emerald-700 text-emerald-800" : "border-transparent text-zinc-500 hover:text-zinc-800"}`}>{label}</button>)}
        </nav>
      </header>

      <div className="mx-auto max-w-[1500px] px-8 py-7">
        {!analysis && activeTab !== "sources" && <EmptyState title="No financial profile yet">Upload a bank-statement CSV, then run the analysis. The statement should contain date, narration or description, credit, debit, and balance columns.</EmptyState>}

        {analysis && activeTab === "profile" && <div className="space-y-7">
          <section>
            <div className="mb-4 flex items-end justify-between"><div><h2 className="text-lg font-semibold">Underwriting profile</h2><p className="mt-1 text-sm text-zinc-500">Derived from identified transaction behavior, not self-reported fields.</p></div><span className="text-xs text-zinc-500">Engine {analysis.engine_version}</span></div>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
              <Metric label="Avg. monthly income" value={money(metrics.average_monthly_income)} detail={`${metrics.statement_months} months observed`} tone="positive" />
              <Metric label="Fixed obligation ratio" value={percent(metrics.fixed_obligation_to_income_ratio)} detail={`${money(metrics.average_monthly_obligations)} monthly obligations`} tone={metrics.fixed_obligation_to_income_ratio > 0.5 ? "danger" : metrics.fixed_obligation_to_income_ratio > 0.35 ? "warning" : "positive"} />
              <Metric label="Income stability" value={`${Math.round(metrics.income_stability_score)}/100`} detail="Consistency of identified monthly income" tone={metrics.income_stability_score < 55 ? "warning" : "positive"} />
              <Metric label="Repayment discipline" value={`${Math.round(metrics.repayment_discipline_score)}/100`} detail={`${metrics.returned_payment_count} returned payment${metrics.returned_payment_count === 1 ? "" : "s"}`} tone={metrics.returned_payment_count ? "danger" : "positive"} />
            </div>
          </section>
          <section className="grid gap-6 xl:grid-cols-[1.4fr_0.6fr]">
            <div className="border border-zinc-200 bg-white p-6 shadow-sm"><h3 className="font-semibold">Analyst summary</h3><p className="mt-4 max-w-4xl whitespace-pre-line text-sm leading-7 text-zinc-700">{analysis.summary}</p></div>
            <div className="border border-zinc-200 bg-white p-6 shadow-sm"><h3 className="font-semibold">Data quality</h3><dl className="mt-4 space-y-3 text-sm">
              <div className="flex justify-between"><dt className="text-zinc-500">Transactions</dt><dd className="font-semibold">{metrics.transaction_count}</dd></div>
              <div className="flex justify-between"><dt className="text-zinc-500">Classification coverage</dt><dd className="font-semibold">{percent(metrics.classification_coverage)}</dd></div>
              <div className="flex justify-between"><dt className="text-zinc-500">Cash dependency</dt><dd className="font-semibold">{percent(metrics.cash_dependency_ratio)}</dd></div>
              <div className="flex justify-between"><dt className="text-zinc-500">Avg. monthly surplus</dt><dd className={`font-semibold ${metrics.average_monthly_surplus < 0 ? "text-red-700" : "text-emerald-700"}`}>{money(metrics.average_monthly_surplus)}</dd></div>
            </dl></div>
          </section>
        </div>}

        {analysis && activeTab === "cash-flow" && <section className="border border-zinc-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-end justify-between gap-4"><div><h2 className="text-lg font-semibold">Monthly cash-flow behavior</h2><p className="mt-1 text-sm text-zinc-500">Credits, debits, identified income, and fixed obligations.</p></div><div className="flex gap-4 text-xs text-zinc-500"><span><i className="mr-1 inline-block h-2 w-2 bg-emerald-600" />Credits</span><span><i className="mr-1 inline-block h-2 w-2 bg-zinc-500" />Debits</span></div></div>
          <div className="mt-8 overflow-x-auto"><div className="min-w-[720px] space-y-5">{cashFlow.map((row) => <div key={row.month} className="grid grid-cols-[80px_1fr_1fr_130px] items-center gap-4 border-b border-zinc-100 pb-5">
            <span className="font-mono text-sm text-zinc-600">{row.month}</span>
            <div><div className="h-3 bg-emerald-100"><div className="h-full bg-emerald-600" style={{ width: `${(row.credits / maxFlow) * 100}%` }} /></div><p className="mt-1 text-xs text-zinc-500">{money(row.credits)} credits</p></div>
            <div><div className="h-3 bg-zinc-100"><div className="h-full bg-zinc-500" style={{ width: `${(row.debits / maxFlow) * 100}%` }} /></div><p className="mt-1 text-xs text-zinc-500">{money(row.debits)} debits</p></div>
            <span className={`text-right text-sm font-semibold ${row.net_flow < 0 ? "text-red-700" : "text-emerald-700"}`}>{money(row.net_flow)}</span>
          </div>)}</div></div>
        </section>}

        {analysis && activeTab === "narrations" && <section className="border border-zinc-200 bg-white shadow-sm">
          <div className="flex flex-wrap gap-3 border-b border-zinc-200 p-5"><input value={narrationQuery} onChange={(event) => setNarrationQuery(event.target.value)} placeholder="Search narration or counterparty" className="min-w-[260px] flex-1 border border-zinc-300 px-3 py-2 text-sm outline-none focus:border-emerald-700" /><select value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)} className="border border-zinc-300 bg-white px-3 py-2 text-sm"><option value="all">All signal types</option>{categories.map((category) => <option key={category} value={category}>{category.replaceAll("_", " ")}</option>)}</select><span className="self-center text-xs text-zinc-500">{enrichedTransactions.length} rows</span></div>
          <div className="overflow-x-auto"><table className="w-full min-w-[1120px] text-left text-sm"><thead className="bg-zinc-50 text-xs uppercase text-zinc-500"><tr><th className="px-5 py-3">Date</th><th className="px-5 py-3">Raw narration</th><th className="px-5 py-3">Signal</th><th className="px-5 py-3">Confidence</th><th className="px-5 py-3 text-right">Amount</th><th className="px-5 py-3">Review</th></tr></thead><tbody className="divide-y divide-zinc-100">{enrichedTransactions.map((transaction) => { const correction = transaction.signal && feedbackBySignalId.get(transaction.signal.id); return <tr key={transaction.id} className="align-top hover:bg-zinc-50">
            <td className="whitespace-nowrap px-5 py-4 font-mono text-xs text-zinc-500">{transaction.transaction_date || "—"}</td><td className="max-w-lg px-5 py-4"><p className="font-medium text-zinc-800">{transaction.description}</p><p className="mt-1 text-xs text-zinc-500">{transaction.signal?.explanation || "Awaiting classification"}</p></td><td className="px-5 py-4"><span className="border border-zinc-200 bg-zinc-50 px-2 py-1 text-xs font-semibold capitalize">{transaction.signal?.subcategory?.replaceAll("_", " ") || "unclassified"}</span>{correction && <p className="mt-2 text-xs font-semibold text-emerald-700">Analyst: {correction.corrected_subcategory.replaceAll("_", " ")}</p>}</td><td className="px-5 py-4 font-mono text-xs">{transaction.signal ? percent(transaction.signal.confidence) : "—"}</td><td className={`whitespace-nowrap px-5 py-4 text-right font-mono font-semibold ${transaction.transaction_type === "credit" ? "text-emerald-700" : "text-zinc-700"}`}>{transaction.transaction_type === "credit" ? "+" : "−"}{money(transaction.amount)}</td><td className="px-5 py-4">{transaction.signal && <button onClick={() => openCorrection(transaction.signal)} className="text-xs font-semibold text-emerald-700 hover:text-emerald-900">{correction ? "Update" : "Correct"}</button>}</td>
          </tr>; })}</tbody></table></div>
          {correctionSignal && <div className="border-t border-zinc-200 bg-zinc-50 p-5"><div className="max-w-2xl"><div className="flex items-start justify-between gap-4"><div><h3 className="font-semibold">Correct narration classification</h3><p className="mt-1 text-xs text-zinc-500">Original: {correctionSignal.subcategory.replaceAll("_", " ")}. This records analyst feedback without changing model evidence or risk score.</p></div><button onClick={() => setCorrectionSignal(null)} className="text-xl text-zinc-400 hover:text-zinc-700" aria-label="Close correction form">×</button></div><div className="mt-4 grid gap-4 md:grid-cols-[220px_1fr_auto] md:items-end"><label className="text-xs font-semibold uppercase text-zinc-500">Corrected signal<select value={correctionValue} onChange={(event) => setCorrectionValue(event.target.value)} className="mt-2 block w-full border border-zinc-300 bg-white px-3 py-2 text-sm font-normal">{correctionOptions.map((option) => <option key={option} value={option}>{option.replaceAll("_", " ")}</option>)}</select></label><label className="text-xs font-semibold uppercase text-zinc-500">Analyst note<input value={correctionNote} onChange={(event) => setCorrectionNote(event.target.value)} placeholder="Why should this classification change?" className="mt-2 block w-full border border-zinc-300 bg-white px-3 py-2 text-sm font-normal" /></label><button onClick={saveCorrection} disabled={savingFeedback || !correctionValue} className="bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{savingFeedback ? "Saving..." : "Save correction"}</button></div></div></div>}
        </section>}

        {analysis && activeTab === "risk" && <section><div className="mb-5"><h2 className="text-lg font-semibold">Risk evidence</h2><p className="mt-1 text-sm text-zinc-500">Each signal shows its score impact and supporting transactions.</p></div>{analysis.risk_flags.length === 0 ? <EmptyState title="No material risk flags">The current transparent rule set did not identify a material risk pattern in this statement.</EmptyState> : <div className="space-y-4">{analysis.risk_flags.map((flag) => <article key={flag.code} className="border border-zinc-200 bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4"><div><div className="flex items-center gap-2"><span className="font-mono text-xs font-bold text-zinc-500">{flag.code}</span><span className={`border px-2 py-0.5 text-xs font-bold uppercase ${severityStyle[flag.severity]}`}>{flag.severity}</span></div><h3 className="mt-3 font-semibold">{flag.title}</h3><p className="mt-1 text-sm text-zinc-600">{flag.description}</p></div><span className="text-sm font-semibold text-red-700">+{flag.score_impact} risk points</span></div>
          {flag.evidence.length > 0 && <div className="mt-5 overflow-x-auto"><table className="w-full min-w-[700px] text-left text-xs"><thead className="text-zinc-500"><tr><th className="pb-2">Date</th><th className="pb-2">Evidence narration</th><th className="pb-2 text-right">Amount</th></tr></thead><tbody className="divide-y divide-zinc-100">{flag.evidence.map((item) => <tr key={item.transaction_id}><td className="py-2 font-mono">{item.date || "—"}</td><td className="py-2">{item.narration}</td><td className="py-2 text-right font-mono">{money(item.amount)}</td></tr>)}</tbody></table></div>}
        </article>)}</div>}</section>}

        {analysis && activeTab === "agent-review" && <section className="space-y-6">
          {agentReviews.length > 0 && <section className="border border-zinc-200 bg-white p-6 shadow-sm"><div className="flex items-end justify-between gap-4"><div><h2 className="text-lg font-semibold">Review history</h2><p className="mt-1 text-sm text-zinc-500">Persisted agent snapshots remain available for comparison.</p></div><span className="text-xs text-zinc-500">{agentReviews.length} run{agentReviews.length === 1 ? "" : "s"}</span></div><div className="mt-4 divide-y divide-zinc-100">{agentReviews.map((review) => <div key={review.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm"><div><span className="font-semibold">{review.agent_version}</span><span className="ml-3 text-xs text-zinc-500">{new Date(review.created_at).toLocaleString()}</span></div><div className="flex items-center gap-3"><span className="text-xs capitalize text-zinc-500">{review.provider}</span><span className={`border px-2 py-1 text-xs font-semibold ${bandStyle[review.risk_band]}`}>{review.risk_band} · {Math.round(review.risk_score)}/100</span></div></div>)}</div></section>}
          {!agentReview ? <EmptyState title="No agent review yet">Run the agent review after statement analysis. The agent will plan checks, inspect persisted evidence, draft a memo, and surface follow-up questions without changing the risk score.</EmptyState> : <>
            <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
              <div className="border border-zinc-200 bg-white p-6 shadow-sm">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div><h2 className="text-lg font-semibold">Agent review plan</h2><p className="mt-1 text-sm text-zinc-500">Structured review steps over frozen statement evidence.</p></div>
                  <span className="border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-800">{agentReview.agent_version} · {agentReview.provider}</span>
                </div>
                <div className="mt-5 grid gap-3 md:grid-cols-2">
                  {agentReview.review_plan.map((step) => <div key={step.step} className={`border p-4 ${step.status === "attention" ? "border-amber-200 bg-amber-50" : "border-zinc-200 bg-white"}`}>
                    <div className="flex items-center justify-between gap-3"><h3 className="text-sm font-semibold">{step.step}</h3><span className={`border px-2 py-0.5 text-[11px] font-bold uppercase ${step.status === "attention" ? "border-amber-300 text-amber-800" : "border-emerald-200 text-emerald-800"}`}>{step.status}</span></div>
                    <p className="mt-2 text-xs leading-5 text-zinc-600">{step.rationale}</p>
                  </div>)}
                </div>
              </div>
              <aside className="border border-amber-200 bg-amber-50 p-5 text-sm leading-6 text-amber-950">
                <p className="font-semibold">Agent boundary</p>
                <ul className="mt-3 space-y-2">
                  {agentReview.guardrails.map((item) => <li key={item}>• {item}</li>)}
                </ul>
              </aside>
            </div>

            <div className="grid gap-6 xl:grid-cols-[1fr_0.85fr]">
              <div className="border border-zinc-200 bg-white p-7 shadow-sm">
                <h2 className="text-lg font-semibold">Grounded credit memo</h2>
                <div className="mt-6 whitespace-pre-line text-sm leading-7 text-zinc-700">{agentReview.memo}</div>
              </div>
              <div className="space-y-6">
                <div className="border border-zinc-200 bg-white p-6 shadow-sm">
                  <h2 className="font-semibold">Evidence findings</h2>
                  <div className="mt-4 space-y-4">
                    {agentReview.findings.map((finding) => <article key={`${finding.type}-${finding.citation}`} className="border-b border-zinc-100 pb-4 last:border-b-0 last:pb-0">
                      <div className="flex items-center gap-2"><span className={`border px-2 py-0.5 text-[11px] font-bold uppercase ${severityStyle[finding.severity] || "border-zinc-200 text-zinc-600"}`}>{finding.severity}</span><span className="font-mono text-xs text-zinc-500">{finding.citation}</span></div>
                      <h3 className="mt-2 text-sm font-semibold">{finding.title}</h3>
                      <p className="mt-1 text-xs leading-5 text-zinc-600">{finding.agent_note}</p>
                    </article>)}
                  </div>
                </div>
                <div className="border border-zinc-200 bg-white p-6 shadow-sm">
                  <h2 className="font-semibold">Analyst follow-up questions</h2>
                  <ul className="mt-4 space-y-3 text-sm leading-6 text-zinc-700">
                    {agentReview.follow_up_questions.map((question) => <li key={question} className="border-l-2 border-emerald-600 pl-3">{question}</li>)}
                  </ul>
                </div>
              </div>
            </div>
          </>}
        </section>}

        {analysis && activeTab === "assessment" && <section className="grid gap-6 xl:grid-cols-[1fr_280px]"><div className="border border-zinc-200 bg-white p-7 shadow-sm"><div className="flex items-center justify-between"><h2 className="text-lg font-semibold">Grounded assessment</h2><span className="text-xs text-zinc-500">{summaryProvider || "Latest saved output"}</span></div><div className="mt-6 whitespace-pre-line text-sm leading-7 text-zinc-700">{analysis.summary}</div></div><aside className="border border-amber-200 bg-amber-50 p-5 text-sm leading-6 text-amber-950"><p className="font-semibold">Decision boundary</p><p className="mt-2">The generated narrative can summarize supplied metrics and flags. It cannot approve or reject credit, infer intent, or replace human underwriting review.</p></aside></section>}

        {activeTab === "sources" && <section className="border border-zinc-200 bg-white shadow-sm"><div className="border-b border-zinc-200 p-5"><h2 className="font-semibold">Uploaded bank statements</h2><p className="mt-1 text-sm text-zinc-500">CSV files remain traceable to all derived narration signals.</p></div>{caseData.documents?.length ? <div className="divide-y divide-zinc-100">{caseData.documents.map((document) => <div key={document.id} className="flex items-center justify-between gap-4 px-5 py-4"><div><p className="text-sm font-medium">{document.filename}</p><p className="mt-1 text-xs text-zinc-500">Uploaded {new Date(document.created_at).toLocaleString()}</p></div><span className={`border px-2 py-1 text-xs font-semibold ${document.status === "failed" ? "border-red-200 bg-red-50 text-red-700" : "border-emerald-200 bg-emerald-50 text-emerald-700"}`}>{document.status}</span></div>)}</div> : <EmptyState title="No statement uploaded">Upload a CSV bank statement to begin the analysis workflow.</EmptyState>}</section>}
      </div>
    </main>
  </div>;
}
