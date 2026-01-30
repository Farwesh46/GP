"use client";

import Link from "next/link";
import { useSession } from "next-auth/react";
import { useEffect, useState } from "react";

interface Recommendation {
    pmid: string;
    title: string;
    journal: string | null;
    pub_date: string | null;
    rating: number;
    why_it_matters: string | null;
}

interface RecommendationsWidgetProps {
    query?: string;
}

export default function RecommendationsWidget({ query }: RecommendationsWidgetProps) {
    const { data: session } = useSession();
    const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        async function fetchRecs() {
            try {
                setLoading(true);
                const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
                let url = `${baseUrl}/ai/recommendations`;
                if (query) {
                    url += `?query=${encodeURIComponent(query)}`;
                }

                const response = await fetch(url, {
                    headers: {
                        'Authorization': `Bearer ${session?.accessToken}`
                    }
                });
                if (response.ok) {
                    const data = await response.json();
                    setRecommendations(data);
                }
            } catch (e) {
                console.error("Failed to fetch recommendations", e);
            } finally {
                setLoading(false);
            }
        }

        if (session?.accessToken) {
            fetchRecs();
        }
    }, [session, query]);

    if (loading) return (
        <div className="flex flex-col gap-4">
            {[1, 2, 3].map((i) => (
                <div key={i} className="h-32 rounded-lg border border-slate-200 bg-slate-50 animate-pulse"></div>
            ))}
        </div>
    );

    if (!recommendations || recommendations.length === 0) return (
        <div className="rounded-lg border border-slate-200 bg-white p-6 text-center text-slate-500 text-sm">
            No recommendations available at this time.
        </div>
    );

    return (
        <div className="flex flex-col gap-4">
            {recommendations.map((rec) => (
                <div
                    key={rec.pmid}
                    className="flex flex-col gap-2 rounded-lg border border-slate-200 bg-white p-5 hover:border-slate-300 transition-colors"
                >
                    <div className="flex items-start justify-between gap-4">
                        <div className="flex flex-col gap-1">
                            <Link href={`/paper/${rec.pmid}`} className="font-semibold text-slate-900 hover:text-blue-700 hover:underline text-lg leading-tight">
                                {rec.title}
                            </Link>
                            <div className="flex items-center gap-3 text-sm text-slate-500">
                                <span className="font-medium">{rec.journal || "Unknown Journal"}</span>
                                <span>•</span>
                                <span>{rec.pub_date || "N/A"}</span>
                            </div>
                        </div>

                        <div className="flex flex-col items-end gap-1 shrink-0">
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Score</span>
                            <div className="flex items-center gap-1">
                                <span className="text-xl font-bold text-slate-700">{Math.round(rec.rating || 0)}%</span>
                            </div>
                        </div>
                    </div>

                    {rec.why_it_matters && (
                        <p className="text-sm text-slate-600 mt-2 bg-slate-50 p-3 rounded-md border border-slate-100 italic">
                            "{rec.why_it_matters}"
                        </p>
                    )}

                    <div className="flex items-center justify-between mt-2 pt-3 border-t border-slate-100">
                        <span className="text-xs text-slate-400">PMID: {rec.pmid}</span>
                        <Link href={`/paper/${rec.pmid}`} className="text-sm font-medium text-blue-600 hover:text-blue-800">
                            View Details
                        </Link>
                    </div>
                </div>
            ))}
        </div>
    );
}
