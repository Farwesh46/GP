"use client";

import { useState } from "react";
import { useSession } from "next-auth/react";
import { useRouter } from "next/navigation";
import { createApiClient } from "../lib/api";

type SearchType = "prompt" | "pmid";

export default function Sidebar() {
    const { data: session, status: authStatus } = useSession();
    const router = useRouter();
    const [searchType, setSearchType] = useState<SearchType>("prompt");
    const [query, setQuery] = useState("");
    const [maxPapers, setMaxPapers] = useState(10);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const handleSearch = async () => {
        if (!query.trim()) {
            setError("Identification required (Query or PMID)");
            return;
        }

        // Fix: Prevent token race condition. Ensure session is ready.
        if (authStatus === "loading") {
            setError("Authenticating... please try again in a moment.");
            return;
        }

        if (authStatus === "unauthenticated" || !session?.accessToken) {
            router.push("/login");
            return;
        }

        // Rule 2: Notify app that search is starting (Reset Logic)
        window.dispatchEvent(new CustomEvent("searchStart"));

        setLoading(true);
        setError(null);

        try {
            const api = createApiClient(session.accessToken);

            const response = await api.post("/papers/search", {
                search_type: searchType,
                query: query.trim(),
                max_papers: maxPapers
            }, {
                timeout: 120000 // Increase to 120s for deep AI analysis
            });

            // Rule 7: Auth Safety
            if (response.status === 401 || !session?.accessToken) {
                router.push("/login");
                return;
            }

            if (response.data.success) {
                window.dispatchEvent(new CustomEvent("searchComplete", {
                    detail: response.data
                }));
            } else {
                const message = response.data.message || "Pipeline execution failed";
                setError(message);
                window.dispatchEvent(new CustomEvent("searchComplete", {
                    detail: { success: false, message: message }
                }));
            }

        } catch (err: any) {
            console.error("Search error:", err);
            // Rule 7: Handle catch block 401
            if (err.response?.status === 401) {
                router.push("/login");
                return;
            }
            const { extractErrorMessage } = require("../lib/api");
            const errorMessage = extractErrorMessage(err);
            setError(errorMessage);

            // CRITICAL: Stop the loading state in the Dashboard on error
            window.dispatchEvent(new CustomEvent("searchComplete", {
                detail: { success: false, message: errorMessage }
            }));
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="w-[320px] h-full bg-white border-r border-[#E2E8F0] flex flex-col shadow-sm">
            {/* Header / Branding */}
            <div className="p-6 border-b border-[#F1F5F9]">
                <div className="flex items-center gap-3">
                    <div className="p-2 bg-[#F8FAFC] rounded-lg border border-[#E2E8F0]">
                        <svg className="w-5 h-5 text-[#2563EB]" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>
                    </div>
                    <div>
                        <h2 className="text-[18px] font-bold text-[#0F172A] leading-tight">Search Pipeline</h2>
                        <p className="text-[12px] text-[#64748B] font-medium">PubMed Research Engine</p>
                    </div>
                </div>
            </div>

            <div className="flex-1 overflow-hidden p-[14px] flex flex-col gap-[14px] search-pipeline-panel">
                {/* Search Type Mode - Toggle variant */}
                <div className="flex flex-col gap-[10px]">
                    <label className="text-sm font-semibold text-[#0F172A]">Search Type</label>
                    <div className="flex flex-col gap-[8px]">
                        <label className={`flex items-start gap-3 p-[10px] px-[12px] rounded-[10px] border cursor-pointer transition-all ${searchType === 'prompt' ? 'bg-white border-[#2563EB] ring-1 ring-[#2563EB]' : 'bg-[#F8FAFC] border-[#E2E8F0]'}`}>
                            <input type="radio" checked={searchType === 'prompt'} onChange={() => setSearchType("prompt")} className="mt-1" />
                            <div>
                                <p className="text-[13px] font-bold text-[#0F172A]">Prompt Search</p>
                                <p className="text-[11px] text-[#64748B]">Search by keywords</p>
                            </div>
                        </label>
                        <label className={`flex items-start gap-3 p-[10px] px-[12px] rounded-[10px] border cursor-pointer transition-all ${searchType === 'pmid' ? 'bg-white border-[#2563EB] ring-1 ring-[#2563EB]' : 'bg-[#F8FAFC] border-[#E2E8F0]'}`}>
                            <input type="radio" checked={searchType === 'pmid'} onChange={() => setSearchType("pmid")} className="mt-1" />
                            <div>
                                <p className="text-[13px] font-bold text-[#0F172A]">PubMed ID</p>
                                <p className="text-[11px] text-[#64748B]">Direct PMID lookup</p>
                            </div>
                        </label>
                    </div>
                </div>

                <div className="flex flex-col gap-[10px]">
                    <label className="text-sm font-semibold text-[#0F172A]">
                        {searchType === 'prompt' ? 'Search Query' : 'PubMed ID (Numbers Only)'}
                    </label>
                    <input
                        type="text"
                        value={query}
                        onChange={(e) => {
                            const val = e.target.value;
                            if (searchType === 'pmid') {
                                // Rule: Only allow digits for PMID
                                if (/^\d*$/.test(val)) setQuery(val);
                            } else {
                                setQuery(val);
                            }
                        }}
                        placeholder={searchType === 'prompt' ? "e.g., Cancer Immunotherapy" : "e.g., 38291042"}
                        className="w-full h-10 px-3 py-2.5 bg-white border border-[#E2E8F0] rounded-[10px] text-sm text-[#0F172A] focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20 transition-all"
                    />
                    <p className="text-[11px] text-[#64748B] px-1">
                        {searchType === 'prompt' ? 'Enter keywords or research topic' : 'Enter numeric PubMed identifier'}
                    </p>
                </div>

                <div className="flex flex-col gap-[10px] number-of-papers-section">
                    <label className="text-sm font-semibold text-[#0F172A]">Number of Papers</label>
                    <div className="relative">
                        <select
                            value={maxPapers}
                            onChange={(e) => setMaxPapers(Number(e.target.value))}
                            className="w-full h-10 px-3 py-2 bg-white border border-[#E2E8F0] rounded-[10px] text-sm text-[#0F172A] appearance-none focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20"
                        >
                            <option value={10}>10 papers</option>
                            <option value={20}>20 papers</option>
                            <option value={50}>50 papers</option>
                        </select>
                        <div className="absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-[#64748B]">
                            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" /></svg>
                        </div>
                    </div>
                    <p className="text-[11px] text-[#64748B] px-1 depth-helper-text">Select depth for AI research pipeline</p>
                </div>

                {error && (
                    <div className="p-3 bg-red-50 border border-red-100 rounded-xl text-[12px] text-red-600 font-medium tracking-tight">
                        {error}
                    </div>
                )}
            </div>

            <div className="p-[14px] border-t border-[#F1F5F9]">
                <button
                    onClick={handleSearch}
                    disabled={loading}
                    className={`w-full px-4 py-3 rounded-[10px] flex items-center justify-center gap-2 text-white font-bold text-sm transition-all shadow-md active:scale-[0.98] ${loading ? 'bg-slate-400' : 'bg-gradient-to-r from-[#1E3A8A] to-[#2563EB] hover:shadow-lg'}`}
                >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>
                    <span>Run AI Pipeline</span>
                </button>
                <div className="mt-3 flex items-center justify-center gap-2 text-[#64748B] hover:text-[#2563EB] cursor-pointer transition-colors">
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /></svg>
                    <span className="text-[12px] font-bold">Settings & Preferences</span>
                </div>
            </div>
        </div>
    );
}
