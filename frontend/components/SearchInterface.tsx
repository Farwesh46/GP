"use client";

import { useState, useEffect } from "react";
import { useSession } from "next-auth/react";
import Link from "next/link";
import { createApiClient } from "../lib/api";

type Paper = {
    pmid: string;
    title: string;
    journal: string | null;
    pub_date: string | null;
    abstract: string | null;
    ai_summary: string | null;
    why_it_matters: string | null;
    clinical_significance: string | null;
    research_impact: string | null;
    is_relevant: boolean;
    relevance_rating: string | null;
    confidence_score: number | null;
    matching_rate: number | null;
};

export default function SearchInterface() {
    const { data: session } = useSession();
    const [searchMode, setSearchMode] = useState<"prompt" | "pmid">("prompt");
    const [prompt, setPrompt] = useState("");
    const [pmid, setPmid] = useState("");
    const [loading, setLoading] = useState(false);
    const [results, setResults] = useState<Paper[]>([]);
    const [error, setError] = useState<string | null>(null);

    // Initial load for recommendations
    useEffect(() => {
        fetchRecommendations();
    }, []);

    const fetchRecommendations = async () => {
        try {
            const api = createApiClient();
            const res = await api.get("/recommendations");
            setResults(res.data || []);
        } catch (err) {
            console.error("Failed to fetch recommendations", err);
        }
    };

    const handleSearch = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setError(null);

        try {
            const api = createApiClient(session?.accessToken);
            const params = searchMode === "pmid" ? { pmid } : { query: prompt };
            const res = await api.get("/search", { params });
            setResults(res.data || []);
        } catch (err: any) {
            setError("Search failed. Ensure the backend is running and you are logged in.");
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
            {/* LEFT PANEL: SEARCH (40%) */}
            <div className="lg:col-span-5 flex flex-col gap-6">
                <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
                    <h2 className="text-xl font-bold text-slate-900 mb-6 flex items-center gap-2">
                        <span className="h-6 w-1 hover:bg-blue-600 bg-blue-700 rounded-full transition-all"></span>
                        Search Pipeline
                    </h2>

                    <div className="flex bg-slate-100 p-1 rounded-lg mb-6">
                        <button
                            onClick={() => setSearchMode("prompt")}
                            className={`flex-1 py-2 text-sm font-semibold rounded-md transition-all ${searchMode === "prompt" ? "bg-white text-blue-700 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
                        >
                            Prompt Search
                        </button>
                        <button
                            onClick={() => setSearchMode("pmid")}
                            className={`flex-1 py-2 text-sm font-semibold rounded-md transition-all ${searchMode === "pmid" ? "bg-white text-blue-700 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
                        >
                            PubMed ID
                        </button>
                    </div>

                    <form onSubmit={handleSearch} className="space-y-4">
                        {searchMode === "prompt" ? (
                            <div>
                                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Biomedical Query</label>
                                <textarea
                                    className="w-full bg-slate-50 border border-slate-200 rounded-lg p-3 text-sm focus:ring-2 focus:ring-blue-500 outline-none min-h-[100px]"
                                    placeholder="e.g., lung cancer therapy breakthroughs 2024"
                                    value={prompt}
                                    onChange={(e) => setPrompt(e.target.value)}
                                    required
                                />
                            </div>
                        ) : (
                            <div>
                                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">PubMed ID (PMID)</label>
                                <input
                                    type="text"
                                    className="w-full bg-slate-50 border border-slate-200 rounded-lg p-3 text-sm focus:ring-2 focus:ring-blue-500 outline-none"
                                    placeholder="e.g., 38291042"
                                    value={pmid}
                                    onChange={(e) => setPmid(e.target.value)}
                                    required
                                />
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full bg-blue-700 hover:bg-blue-800 text-white font-bold py-3 rounded-lg transition-all shadow-md flex justify-center items-center gap-2"
                        >
                            {loading ? (
                                <>
                                    <div className="h-4 w-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                                    Analyzing...
                                </>
                            ) : "Run AI Pipeline"}
                        </button>
                    </form>

                    {error && <p className="mt-4 text-xs text-red-600 font-medium">{error}</p>}
                </div>
            </div>

            {/* RIGHT PANEL: RECOMMENDATIONS (60%) */}
            <div className="lg:col-span-7">
                <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 min-h-[600px]">
                    <div className="flex justify-between items-center mb-8 pb-4 border-b border-slate-100">
                        <h2 className="text-xl font-bold text-slate-900">Top Recommended Papers</h2>
                        <span className="text-xs font-bold text-blue-600 uppercase tracking-widest bg-blue-50 px-3 py-1 rounded-full">
                            Live Intelligence
                        </span>
                    </div>

                    <div className="space-y-6">
                        {results.length === 0 && !loading && (
                            <div className="flex flex-col items-center justify-center py-20 text-slate-400">
                                <p>No insights generated yet.</p>
                                <p className="text-sm">Initiate a search to trigger the AI pipeline.</p>
                            </div>
                        )}

                        {results.map((paper) => (
                            <div key={paper.pmid} className="border border-slate-100 rounded-xl p-5 hover:border-blue-200 hover:bg-blue-50/20 transition-all">
                                <div className="flex justify-between items-start mb-3">
                                    <div className="flex flex-col">
                                        <span className="text-[10px] font-bold text-blue-600 uppercase tracking-tight">{paper.journal || "PubMed"}</span>
                                        <h3 className="text-lg font-bold text-slate-900 leading-tight mt-1">{paper.title}</h3>
                                    </div>
                                    <div className="flex flex-col items-end">
                                        <span className="text-[10px] font-bold text-slate-400">{paper.pub_date || "Unknown Date"}</span>
                                    </div>
                                </div>

                                {/* AI SCORES GRID */}
                                <div className="grid grid-cols-3 gap-2 my-4">
                                    <div className="bg-slate-50 p-2 rounded-lg text-center">
                                        <span className="block text-[8px] font-bold text-slate-400 uppercase">Relevance</span>
                                        <span className={`text-xs font-bold ${paper.relevance_rating === 'High' ? 'text-green-600' : 'text-orange-500'}`}>
                                            {paper.relevance_rating || "Medium"}
                                        </span>
                                    </div>
                                    <div className="bg-slate-50 p-2 rounded-lg text-center">
                                        <span className="block text-[8px] font-bold text-slate-400 uppercase">Confidence</span>
                                        <span className="text-xs font-bold text-blue-700">
                                            {((paper.confidence_score || 0) * 100).toFixed(0)}%
                                        </span>
                                    </div>
                                    <div className="bg-slate-50 p-2 rounded-lg text-center">
                                        <span className="block text-[8px] font-bold text-slate-400 uppercase">Match Rate</span>
                                        <span className="text-xs font-bold text-purple-600">
                                            {paper.matching_rate || 0}%
                                        </span>
                                    </div>
                                </div>

                                <div className="bg-white border border-slate-100 rounded-lg p-4 shadow-sm">
                                    <p className="text-xs text-slate-600 font-medium leading-relaxed line-clamp-3">
                                        <span className="text-blue-700 font-bold mr-2 uppercase text-[9px]">Summary:</span>
                                        {paper.ai_summary}
                                    </p>
                                </div>

                                <div className="mt-4 flex justify-between items-center">
                                    <Link
                                        href={`/paper/${paper.pmid}`}
                                        className="text-xs font-bold text-blue-700 hover:underline flex items-center gap-1"
                                    >
                                        Detailed AI Analysis →
                                    </Link>
                                    <a
                                        href={`https://pubmed.ncbi.nlm.nih.gov/${paper.pmid}/`}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="text-[10px] font-bold text-slate-400 hover:text-slate-600"
                                    >
                                        PMID: {paper.pmid}
                                    </a>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
}
