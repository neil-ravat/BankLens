"use client";

import Sidebar from "@/components/Sidebar";

const signals = [
  ["Income", "Salary, business receipts, rent, interest", "Recurring credits become the income basis; transfers, refunds, and loan proceeds are excluded."],
  ["Obligations", "EMI, loan, credit-card, and BNPL payments", "Recurring debt payments are aggregated into the fixed-obligation-to-income ratio."],
  ["Repayment risk", "NACH/ACH returns, cheque returns, EMI bounces", "Returned-payment narrations reduce repayment discipline and retain transaction evidence."],
  ["Cash behavior", "Cash deposits and ATM withdrawals", "Cash credits are measured against total credits to estimate cash dependency."],
  ["Essential spend", "Rent, utilities, medical, education, insurance", "Essential expenses support a more realistic monthly surplus profile."],
  ["High-risk spend", "Gaming and betting merchants", "Matches create an analyst-review flag; they do not determine a credit decision."],
  ["Unknown activity", "Unmatched credits and debits", "Low-confidence rows remain visible instead of being forced into a misleading category."],
];

const riskRules = [
  ["SIG001", "Limited statement history", "Medium", "Fewer than 3 dated months", "+8"],
  ["SIG002", "Repayment failures", "High", "Returned or failed payment narration", "+12 each, capped at 30"],
  ["SIG003", "Fixed obligations", "Medium / High", "FOIR above 35% / 50%", "+14 / +24"],
  ["SIG004", "Income volatility", "Medium", "Stability below 55/100", "+14"],
  ["SIG005", "Cash dependency", "Medium", "Cash deposits above 40% of credits", "+12"],
  ["SIG006", "Negative cash flow", "High", "Average monthly debits exceed credits", "+18"],
  ["SIG007", "Gaming or betting spend", "High", "Known merchant narration", "+7 each, capped at 20"],
  ["SIG008", "Large unexplained credits", "Medium", "Unclassified credit above dynamic threshold", "+6 each, capped at 16"],
];

export default function SignalMethodology() {
  return <div className="flex min-h-screen bg-[#f4f7f5] text-zinc-900"><Sidebar /><main className="min-w-0 flex-1 px-6 py-7 md:px-10">
    <header className="border-b border-zinc-200 pb-6"><p className="text-xs font-semibold uppercase text-emerald-700">Model governance</p><h1 className="mt-2 text-2xl font-semibold">Signal methodology</h1><p className="mt-2 max-w-3xl text-sm leading-6 text-zinc-500">A transparent rules-v1 narration taxonomy and statement-v1 risk engine. All outputs are review aids, not automated credit decisions.</p></header>
    <section className="py-7"><h2 className="text-lg font-semibold">Narration taxonomy</h2><div className="mt-4 grid gap-4 lg:grid-cols-2">{signals.map(([name, examples, behavior]) => <article key={name} className="border border-zinc-200 bg-white p-5 shadow-sm"><h3 className="font-semibold">{name}</h3><p className="mt-2 text-xs font-semibold uppercase text-emerald-700">{examples}</p><p className="mt-3 text-sm leading-6 text-zinc-600">{behavior}</p></article>)}</div></section>
    <section className="border border-zinc-200 bg-white shadow-sm"><div className="border-b border-zinc-200 p-5"><h2 className="font-semibold">Risk score rules</h2><p className="mt-1 text-sm text-zinc-500">Risk score is the capped sum of visible rule impacts.</p></div><div className="overflow-x-auto"><table className="w-full min-w-[780px] text-left text-sm"><thead className="bg-zinc-50 text-xs uppercase text-zinc-500"><tr><th className="px-5 py-3">Code</th><th className="px-5 py-3">Signal</th><th className="px-5 py-3">Severity</th><th className="px-5 py-3">Trigger</th><th className="px-5 py-3">Impact</th></tr></thead><tbody className="divide-y divide-zinc-100">{riskRules.map((row) => <tr key={row[0]}>{row.map((cell, index) => <td key={cell} className={`px-5 py-4 ${index === 0 ? "font-mono text-xs font-bold text-emerald-700" : "text-zinc-600"}`}>{cell}</td>)}</tr>)}</tbody></table></div></section>
  </main></div>;
}
