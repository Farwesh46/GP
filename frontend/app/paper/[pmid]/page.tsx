"use client";

import Link from "next/link";
import { useSession } from "next-auth/react";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { createApiClient } from "../../../lib/api";
import AISummary from "../../../components/AISummary";

type Paper = {
  pmid: string;
  title: string;
  journal: string | null;
  pub_date: string | null;
  abstract: string | null;
  url: string;
};

export default function PaperPage() {
  const { pmid } = useParams<{ pmid: string }>();
  const { data: session } = useSession();
  const [paper, setPaper] = useState<Paper | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const saveRecentlyViewed = (p: Paper) => {
    try {
      const existing = JSON.parse(localStorage.getItem("recentlyViewed") || "[]");
      const newEntry = {
        pmid: p.pmid,
        title: p.title,
        journal: p.journal,
        viewedAt: new Date().toISOString()
      };
      const filtered = existing.filter((e: any) => e.pmid !== p.pmid);
      const updated = [newEntry, ...filtered].slice(0, 10);
      localStorage.setItem("recentlyViewed", JSON.stringify(updated));
    } catch (e) {
      console.error("Failed to save viewed paper", e);
    }
  };

  useEffect(() => {
    const fetchPaper = async () => {
      if (!pmid || !session?.accessToken) return;
      setLoading(true);
      setError(null);
      try {
        const api = createApiClient(session.accessToken);
        const res = await api.get(`/pubmed/${pmid}`);
        setPaper(res.data);
        if (res.data) saveRecentlyViewed(res.data);
      } catch (err: any) {
        setError(err?.response?.data?.detail || "Unable to fetch paper data");
      } finally {
        setLoading(false);
      }
    };
    fetchPaper();
  }, [pmid, session?.accessToken]);

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-20 text-center text-slate-500">
        <p className="animate-pulse">Loading analysis report...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-20">
        <div className="bg-red-50 border border-red-100 p-6 rounded-xl">
          <h2 className="text-red-900 font-semibold mb-2">Access Error</h2>
          <p className="text-red-700 text-sm">{error}</p>
          <Link href="/dashboard" className="mt-6 inline-block text-sm font-semibold text-red-900 hover:underline">
            Return to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  if (!paper) return null;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20 pt-8">
      {/* HEADER SECTION */}
      <div className="bg-white border border-slate-200 rounded-xl p-8 shadow-sm mb-10">
        <div className="flex flex-col lg:flex-row items-start justify-between gap-8 pb-8 border-b border-slate-100">
          <div className="flex-1">
            <span className="text-xs font-semibold text-blue-600 bg-blue-50 px-2.5 py-1 rounded-md mb-4 inline-block">
              {paper.journal || "Academic Publication"}
            </span>
            <h1 className="text-3xl font-semibold text-slate-900 leading-tight tracking-tight">
              {paper.title}
            </h1>
          </div>
          <div className="shrink-0">
            <a
              href={paper.url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center bg-blue-600 px-6 py-2.5 rounded-lg text-sm font-semibold text-white hover:bg-blue-700 transition-all shadow-sm"
            >
              PubMed Source
            </a>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-10 mt-8 pt-2">
          <div>
            <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-widest block mb-1.5">Identifier</span>
            <span className="text-sm font-medium text-slate-900">PMID: {paper.pmid}</span>
          </div>
          <div>
            <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-widest block mb-1.5">Published</span>
            <span className="text-sm font-medium text-slate-900">{paper.pub_date}</span>
          </div>
          <div>
            <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-widest block mb-1.5">Verified</span>
            <span className="text-sm font-medium text-emerald-600">PubMed Validated</span>
          </div>
          <div>
            <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-widest block mb-1.5">Classification</span>
            <span className="text-sm font-medium text-slate-900">Research Paper</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-10">
        {/* MAIN BODY */}
        <div className="lg:col-span-2 space-y-10">
          <div className="bg-white border border-slate-200 rounded-xl p-8 shadow-sm">
            <h2 className="text-sm font-semibold text-slate-900 uppercase tracking-widest mb-6 border-b border-slate-100 pb-4">
              Abstract
            </h2>
            <div className="text-slate-700 leading-relaxed text-sm lg:text-base font-normal space-y-4">
              {paper.abstract || "Full abstract text is unavailable for this specific entry via the current API stream."}
            </div>
          </div>
        </div>

        {/* SIDEBAR INTELLIGENCE */}
        <div className="lg:col-span-1">
          <div className="sticky top-24">
            <AISummary pmid={paper.pmid} />
          </div>
        </div>
      </div>
    </div>
  );
}
