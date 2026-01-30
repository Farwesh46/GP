"use client";

import Link from "next/link";
import { useSession, signOut } from "next-auth/react";
import { usePathname } from "next/navigation";
import { useState, useRef, useEffect } from "react";

export default function Navbar() {
  const { data: session } = useSession();
  const pathname = usePathname();
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const profileRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
        setIsProfileOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  if (!session) return null;

  return (
    <nav className="sticky top-0 z-50 border-b border-slate-200 bg-white">
      <div className="px-6">
        <div className="flex h-16 items-center justify-between">
          <div className="flex items-center gap-10">
            <Link href="/dashboard" className="flex flex-col items-start ml-2 pl-0">
              <div className="flex items-center gap-2">
                <div className="flex h-10 w-10 items-center justify-center overflow-hidden">
                  <img
                    src="/logo.jpg"
                    alt="BioNova AI Logo"
                    className="h-full w-full object-contain"
                  />
                </div>
                <span className="text-[24px] font-bold text-slate-900 tracking-tight">
                  BioNova AI
                </span>
              </div>
              <span className="text-[10px] text-[#2563EB] font-bold uppercase tracking-wider leading-none ml-12">
                POWERED BY AGILISIUM CONSULTING
              </span>
            </Link>

            <div className="hidden md:flex items-center gap-6">
              {/* Dashboard link removed per user request */}
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="relative" ref={profileRef}>
              <button
                onClick={() => setIsProfileOpen(!isProfileOpen)}
                className="flex items-center gap-3 border border-slate-200 bg-white px-3 py-1.5 rounded-lg hover:border-slate-300 transition-colors"
              >
                <div className="flex flex-col items-end">
                  <span className="text-sm font-medium text-slate-900 leading-none">{session.user?.name}</span>
                  <span className="text-[10px] text-slate-500 font-medium uppercase tracking-wider mt-1">{session.user?.role || 'Standard'} Member</span>
                </div>
                <div className="h-2 w-2 bg-emerald-500 rounded-full"></div>
              </button>

              {isProfileOpen && (
                <div className="absolute right-0 mt-2 w-56 border border-slate-200 bg-white p-1 rounded-xl shadow-lg z-[60]">
                  <div className="px-3 py-3 border-b border-slate-100 mb-1">
                    <p className="text-[10px] font-semibold text-slate-400 uppercase tracking-widest mb-0.5">Account</p>
                    <p className="text-xs font-medium text-slate-700 truncate">{session.user?.email}</p>
                  </div>

                  <Link
                    href="/dashboard"
                    onClick={() => setIsProfileOpen(false)}
                    className="flex w-full items-center px-3 py-2 text-sm text-slate-600 hover:bg-slate-50 hover:text-slate-900 rounded-lg transition-colors"
                  >
                    Dashboard Overview
                  </Link>
                  <Link
                    href="/settings"
                    onClick={() => setIsProfileOpen(false)}
                    className="flex w-full items-center px-3 py-2 text-sm text-slate-600 hover:bg-slate-50 hover:text-slate-900 rounded-lg transition-colors"
                  >
                    Account Settings
                  </Link>

                  <div className="my-1 border-t border-slate-100"></div>

                  <button
                    onClick={() => signOut({ callbackUrl: "/login" })}
                    className="flex w-full items-center px-3 py-2 text-sm text-slate-500 hover:bg-red-50 hover:text-red-600 rounded-lg transition-colors"
                  >
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </nav>
  );
}
