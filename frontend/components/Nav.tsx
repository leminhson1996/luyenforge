"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Today" },
  { href: "/skills", label: "Skill tree" },
  { href: "/review", label: "Review" },
  { href: "/simulator", label: "Simulator" },
  { href: "/missions", label: "Missions" },
  { href: "/progress", label: "Progress" },
  { href: "/placement", label: "Placement" },
];

export default function Nav() {
  const path = usePathname();
  return (
    <header className="sticky top-0 z-20 border-b border-zinc-800 bg-[#0b0b0f]/90 backdrop-blur">
      <nav className="mx-auto flex max-w-[1500px] items-center gap-1 px-5 h-12 overflow-x-auto">
        <Link href="/" className="mr-4 shrink-0 font-bold tracking-tight text-zinc-50">
          <span className="text-violet-400">▲</span> LuyenForge
        </Link>
        {LINKS.map((l) => {
          const active = l.href === "/" ? path === "/" : path.startsWith(l.href);
          return (
            <Link
              key={l.href}
              href={l.href}
              className={`shrink-0 rounded-md px-3 py-1.5 text-sm transition-colors ${
                active ? "bg-zinc-800 text-zinc-50" : "text-zinc-400 hover:text-zinc-100"
              }`}
            >
              {l.label}
            </Link>
          );
        })}
      </nav>
    </header>
  );
}
