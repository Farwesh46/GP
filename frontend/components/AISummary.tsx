"use client";

import { useState, useEffect } from "react";
import { createApiClient } from "../lib/api";
import { useSession } from "next-auth/react";

interface AISummaryProps {
    pmid: string;
}

export default function AISummary({ pmid }: AISummaryProps) {
    const { data: session } = useSession();
    const [data, setData] = useState<any>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const fetchAnalysis = async () => {
        if (!session?.accessToken) return;
        setLoading(true);
        setError(null);
        try {
            const api = createApiClient(session.accessToken);
            const res = await api.get(`/ai/paper/${pmid}/summary`);
            setData(res.data);
        } catch (err: any) {
            console.error("AI Generation failed:", err);
            setError("Analysis unavailable.");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchAnalysis();
    }, [pmid, !!session?.accessToken]);

    if (!session) return null;

    return (
        <div className="flex flex-col gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
                <div className="flex items-center justify-between mb-8 border-b border-slate-100 pb-4">
                    <div>
                        <h3 className="text-sm font-black text-slate-900 uppercase tracking-widest">BioNova AI Intelligence</h3>
                        <p className="text-[10px] font-bold text-blue-600 uppercase">llama3.1:8b-instruct</p>
                    </div>
                </div>

                {loading ? (
                    <div className="space-y-6">
                        <div className="h-20 bg-slate-50 rounded-xl animate-pulse"></div>
                        <div className="h-40 bg-slate-50 rounded-xl animate-pulse"></div>
                    </div>
                ) : data ? (
                    <div className="space-y-6">
                        {/* Summary */}
                        <div>
                            <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-wider mb-2">Scientific Summary</h4>
                            <p className="text-sm text-slate-700 leading-relaxed font-medium italic">
                                {data.summary}
                            </p>
                        </div>

                        {/* Impact Fields */}
                        <div className="space-y-4">
                            <div className="bg-blue-50 border-l-4 border-blue-600 p-4 rounded-r-lg">
                                <h4 className="text-[10px] font-black text-blue-700 uppercase tracking-wider mb-1">💡 Why This Matters</h4>
                                <p className="text-xs text-slate-800 font-semibold">{data.why_it_matters}</p>
                            </div>
                            <div className="bg-emerald-50 border-l-4 border-emerald-600 p-4 rounded-r-lg">
                                <h4 className="text-[10px] font-black text-emerald-700 uppercase tracking-wider mb-1">🏠 Clinical Significance</h4>
                                <p className="text-xs text-slate-800 font-semibold">{data.clinical_significance}</p>
                            </div>
                            <div className="bg-purple-50 border-l-4 border-purple-600 p-4 rounded-r-lg">
                                <h4 className="text-[10px] font-black text-purple-700 uppercase tracking-wider mb-1">🔬 Research Impact</h4>
                                <p className="text-xs text-slate-800 font-semibold">{data.research_impact}</p>
                            </div>
                        </div>

                        {/* Metrics */}
                        <div className="pt-4 border-t border-slate-100">
                            <div className="grid grid-cols-2 gap-4">
                                <div className="text-center">
                                    <span className="block text-[9px] font-black text-slate-400 uppercase">Match Rate</span>
                                    <span className="text-lg font-black text-slate-900">{data.matching_rate || 0}%</span>
                                </div>
                                <div className="text-center">
                                    <span className="block text-[9px] font-black text-slate-400 uppercase">Rating</span>
                                    <span className={`text-lg font-black ${data.rating === 'High' ? 'text-green-600' : 'text-blue-700'}`}>{data.rating || 'Medium'}</span>
                                </div>
                            </div>
                        </div>
                    </div>
                ) : (
                    <div className="text-center py-10">
                        <button onClick={fetchAnalysis} className="btn-primary text-xs">Generate Analysis</button>
                    </div>
                )}
            </div>

            <div className="bg-slate-900 rounded-xl p-6 text-white">
                <p className="text-[10px] font-black uppercase tracking-widest text-blue-400 mb-2">Automated Pipeline Notice</p>
                <p className="text-[10px] leading-relaxed opacity-70">
                    Proprietary analysis powered by BioNova AI. Clinical decisions must match institutional protocols.
                </p>
                <div className="mt-4 pt-4 border-t border-white/10 flex items-center gap-2">
                    <span className="text-[9px] font-bold">AGILISIUM CONSULTING</span>
                </div>
            </div>
        </div>
    );
}
