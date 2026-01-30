"use client";

import { useState, useEffect } from "react";
import { useSession } from "next-auth/react";
import Link from "next/link";
import { createApiClient } from "../lib/api";

type InsightPaper = {
    pmid: string;
    title: string;
    journal: string | null;
    pub_date: string | null;
    why_it_matters?: string;
    rating?: string;
    matching_rate?: number;
};

type InsightResponse = {
    insight_text: string;
    papers: InsightPaper[];
    therapeutic_areas?: string[];
};

export default function OurInsight() {
    const { data: session } = useSession();
    const [insightData, setInsightData] = useState<InsightResponse | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const isPremium = session?.user?.role?.toLowerCase() === "premium";

    useEffect(() => {
        if (!session) return;

        const fetchInsights = async () => {
            if (!isPremium) {
                setLoading(false);
                return;
            }

            try {
                const api = createApiClient(session.accessToken);
                const res = await api.get("/premium/insights");
                setInsightData(res.data);
            } catch (err: any) {
                console.error("Failed to fetch insights:", err);
                const { extractErrorMessage } = require("../lib/api");
                setError(extractErrorMessage(err));
            } finally {
                setLoading(false);
            }
        };

        fetchInsights();

        // Listen for search completion to refetch insights
        const handleSearchComplete = () => {
            fetchInsights();
        };

        window.addEventListener("searchComplete", handleSearchComplete);
        return () => window.removeEventListener("searchComplete", handleSearchComplete);
    }, [session, isPremium]);

    if (!session) return null;

    // Premium users see personalized insights
    if (isPremium) {
        return (
            <div className="bg-gradient-to-br from-blue-50 via-white to-indigo-50 rounded-2xl border border-blue-200 overflow-hidden shadow-lg">
                <div className="bg-gradient-to-r from-blue-700 to-indigo-700 px-6 py-4 flex justify-between items-center">
                    <div className="flex items-center gap-2">
                        {/* Target Icon */}
                        <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
                        <div>
                            <h2 className="text-white font-black text-lg tracking-tight">
                                Our Insight
                            </h2>
                            <p className="text-blue-100 text-xs font-semibold mt-0.5">
                                Personalized for your therapeutic areas
                            </p>
                        </div>
                    </div>
                    <span className="badge-premium text-[9px] flex items-center gap-1 bg-white/20 px-2 py-0.5 rounded text-white font-bold">
                        {/* Crown Icon */}
                        <svg className="w-3 h-3 text-yellow-300" fill="currentColor" viewBox="0 0 24 24"><path d="M11.645 20.91l-.007-.003-.022-.012a15.247 15.247 0 01-.383-.218 25.18 25.18 0 01-4.244-3.17C4.688 15.36 2.25 12.174 2.25 8.25 2.25 5.322 4.714 3 7.688 3A5.5 5.5 0 0112 5.052 5.5 5.5 0 0116.313 3c2.973 0 5.437 2.322 5.437 5.25 0 3.925-2.438 7.111-4.739 9.256a25.175 25.175 0 01-4.244 3.17 15.247 15.247 0 01-.383.219l-.022.012-.007.004-.003.001a.752.752 0 01-.704 0l-.003-.001z" /></svg>
                        PREMIUM STAKEHOLDER
                    </span>
                </div>

                <div className="p-6">
                    {loading ? (
                        <div className="space-y-4">
                            {[1, 2, 3].map((i) => (
                                <div key={i} className="h-24 bg-slate-100 rounded-lg animate-pulse" />
                            ))}
                        </div>
                    ) : error ? (
                        <div className="text-center py-8">
                            <p className="text-sm text-slate-500">{error}</p>
                            <Link
                                href="/settings"
                                className="text-sm text-blue-600 hover:underline font-semibold inline-block mt-2"
                            >
                                Configure preferences
                            </Link>
                        </div>
                    ) : !insightData || !insightData.papers || insightData.papers.length === 0 ? (
                        <div className="text-center py-10">
                            {/* Book Icon */}
                            <svg className="w-12 h-12 text-slate-300 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" /></svg>
                            <p className="text-sm text-slate-600 font-medium mb-2">
                                {insightData?.insight_text || "No personalized insights yet"}
                            </p>
                            <Link
                                href="/settings"
                                className="inline-flex items-center gap-2 mt-4 px-4 py-2 bg-blue-100 text-blue-700 rounded-lg text-xs font-bold hover:bg-blue-200 transition-colors"
                            >
                                Configure preferences
                            </Link>
                        </div>
                    ) : (
                        <div className="space-y-6">
                            <div className="prose prose-sm max-w-none text-slate-700 leading-relaxed bg-blue-50/50 p-4 rounded-xl border border-blue-100">
                                <p>{insightData.insight_text}</p>
                            </div>

                            <div className="space-y-3">
                                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                                    Highly Relevant Evidence ({insightData.papers.length})
                                </h3>
                                <div className="space-y-3 max-h-[600px] overflow-y-auto pr-2 custom-scrollbar">
                                    {insightData.papers.map((paper) => (
                                        <div
                                            key={paper.pmid}
                                            className="flex gap-4 p-4 bg-white rounded-xl border border-slate-100 shadow-sm hover:shadow-md transition-shadow group cursor-pointer"
                                            onClick={() => window.open(`https://pubmed.ncbi.nlm.nih.gov/${paper.pmid}/`, '_blank')}
                                        >
                                            <div className="flex-1 min-w-0">
                                                <h4 className="font-bold text-slate-900 text-sm leading-snug hover:text-blue-700 transition-colors line-clamp-2">
                                                    <a
                                                        href={`https://pubmed.ncbi.nlm.nih.gov/${paper.pmid}/`}
                                                        target="_blank"
                                                        rel="noopener noreferrer"
                                                    >
                                                        {paper.title}
                                                    </a>
                                                </h4>
                                                <div className="flex items-center gap-3 mt-2 text-xs text-slate-500">
                                                    <span className="font-medium text-slate-700">{paper.journal || "Unknown Journal"}</span>
                                                    <span>•</span>
                                                    <span>{paper.pub_date || "Unknown Date"}</span>
                                                </div>
                                                {paper.why_it_matters && (
                                                    <p className="mt-2 text-xs text-blue-600 bg-blue-50 inline-block px-2 py-1 rounded font-medium">
                                                        💡 {paper.why_it_matters}
                                                    </p>
                                                )}
                                            </div>
                                            <div className="flex flex-col items-end gap-1">
                                                <span className="text-xs font-bold text-slate-400">Match</span>
                                                <div className="flex items-center gap-1 bg-green-50 text-green-700 px-2 py-1 rounded font-bold text-xs">
                                                    {/* Star */}
                                                    <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 24 24"><path d="M11.48 3.499a.562.562 0 011.04 0l2.125 5.111a.563.563 0 00.475.345l5.518.442c.499.04.701.663.321.988l-4.204 3.602a.563.563 0 00-.182.557l1.285 5.385a.562.562 0 01-.84.61l-4.725-2.885a.563.563 0 00-.586 0L6.982 20.54a.562.562 0 01-.84-.61l1.285-5.386a.562.562 0 00-.182-.557l-4.204-3.602a.563.563 0 01.321-.988l5.518-.442a.563.563 0 00.475-.345L11.48 3.5z" /></svg>
                                                    {paper.matching_rate ? Math.round(paper.matching_rate) : "95"}%
                                                </div>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        );
    }

    // Basic User Upgrade CTA
    return (
        <div className="bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 rounded-2xl p-8 text-center text-white relative overflow-hidden shadow-xl group">
            {/* Background Pattern */}
            <div className="absolute top-0 left-0 w-full h-full opacity-10 pointer-events-none">
                <svg className="w-full h-full" fill="currentColor" viewBox="0 0 100 100" preserveAspectRatio="none">
                    <path d="M0 100 L100 0 L100 100 Z" />
                </svg>
            </div>

            <div className="relative z-10 max-w-lg mx-auto">
                <div className="w-16 h-16 bg-white/10 rounded-2xl flex items-center justify-center mx-auto mb-6 backdrop-blur-sm group-hover:bg-white/20 transition-all cursor-pointer">
                    <svg className="w-8 h-8 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
                </div>
                <h2 className="text-2xl font-black mb-3 tracking-tight">
                    Upgrade to Premium
                </h2>
                <p className="text-slate-400 mb-8 leading-relaxed">
                    Get personalized AI insights tailored to your specific therapeutic areas.
                    Our engine filters through noise to find exactly what impacts your trials.
                </p>
                <div className="flex items-center justify-center gap-4">
                    <button className="bg-blue-600 hover:bg-blue-500 text-white font-bold py-3 px-8 rounded-xl transition-all shadow-lg hover:shadow-blue-600/50 transform hover:-translate-y-0.5">
                        Start Free Trial
                    </button>
                    <button className="text-slate-400 hover:text-white font-semibold text-sm transition-colors">
                        Learn more
                    </button>
                </div>
            </div>
        </div>
    );
}
