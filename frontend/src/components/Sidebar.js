"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

const navItems = [
  { name: "Portfolio overview", href: "/" },
  { name: "Customer cases", href: "/cases" },
  { name: "Signal methodology", href: "/rules" },
  { name: "Real dataset benchmark", href: "/benchmarks" },
  { name: "System audit", href: "/system" },
];

export default function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState(null);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      const storedUser = localStorage.getItem("user");
      if (storedUser) {
        try { setUser(JSON.parse(storedUser)); } catch {}
      }
    }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  const logout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    router.push("/login");
  };

  return <aside className="hidden h-screen w-60 shrink-0 flex-col justify-between bg-[#13251f] px-5 py-6 text-white lg:sticky lg:top-0 lg:flex">
    <div>
      <div className="mb-9 flex items-center gap-3 px-2">
        <div className="flex h-9 w-9 items-center justify-center bg-emerald-500 text-sm font-black text-[#13251f]">BL</div>
        <div><p className="font-semibold">BankLens</p><p className="text-[10px] uppercase text-emerald-300">Statement intelligence</p></div>
      </div>
      <nav className="space-y-1">
        {navItems.map((item) => {
          const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
          return <Link key={item.href} href={item.href} className={`block border-l-2 px-3 py-3 text-sm font-medium ${active ? "border-emerald-400 bg-white/10 text-white" : "border-transparent text-emerald-50/65 hover:bg-white/5 hover:text-white"}`}>{item.name}</Link>;
        })}
      </nav>
    </div>
    <div className="border-t border-white/10 pt-5">
      <p className="truncate px-2 text-sm font-medium">{user?.email || "Analyst"}</p>
      <p className="mt-1 px-2 text-xs capitalize text-emerald-100/50">{user?.role?.replaceAll("_", " ") || "underwriting analyst"}</p>
      <button onClick={logout} className="mt-4 w-full border border-white/15 px-3 py-2 text-sm text-emerald-50/70 hover:border-white/30 hover:text-white">Sign out</button>
    </div>
  </aside>;
}
