"use client";

import { useState } from "react";

type Paper = {
    pmid: string;
    title: string;
    abstract?: string;
    journal?: string;
    pub_date?: string;
    matching_rate?: number;
    score?: number;
    authors?: string[];
    doi?: string;
    insight_text?: string;
    why_it_matters?: string;
};

interface PapersTableProps {
    papers: Paper[];
}

export default function PapersTable({ papers }: PapersTableProps) {
    const [expandedPaper, setExpandedPaper] = useState<string | null>(null);

    const toggleExpand = (pmid: string) => {
        setExpandedPaper(expandedPaper === pmid ? null : pmid);
    };

    if (!papers || papers.length === 0) {
        return (
            <div className="text-center py-12 bg-slate-50 rounded-lg border border-dashed border-slate-300">
                <p className="text-slate-500 font-medium">No papers found matching your criteria.</p>
            </div>
        );
    }

    return (
        <div className="overflow-x-auto">
            <table className="w-full text-left">
                <thead>
                    <tr className="border-b border-[#E2E8F0]">
                        <th className="py-3 px-4 text-[12px] font-bold text-[#64748B] uppercase tracking-wider">TITLE</th>
                        <th className="py-3 px-4 text-[12px] font-bold text-[#64748B] uppercase tracking-wider">JOURNAL</th>
                        <th className="py-3 px-4 text-[12px] font-bold text-[#64748B] uppercase tracking-wider text-center">SCORE</th>
                        <th className="py-3 px-4 text-[12px] font-bold text-[#64748B] uppercase tracking-wider">DATE</th>
                        <th className="py-3 px-4 text-[12px] font-bold text-[#64748B] uppercase tracking-wider">ACTION</th>
                    </tr>
                </thead>
                <tbody className="divide-y divide-[#F1F5F9]">
                    {papers && papers.map((paper) => {
                        if (!paper) return null;

                        const score = Math.round(paper.matching_rate ?? paper.score ?? 0);

                        return (
                            <tr
                                key={paper.pmid || Math.random().toString()}
                                className="group hover:bg-[#F8FAFC] transition-colors cursor-pointer"
                                onClick={() => window.open(`https://pubmed.ncbi.nlm.nih.gov/${paper.pmid}/`, '_blank')}
                            >
                                <td className="py-3 px-4 max-w-md">
                                    <h3 className="text-[13px] font-bold text-[#0F172A] leading-relaxed line-clamp-2">
                                        <a
                                            href={`https://pubmed.ncbi.nlm.nih.gov/${paper.pmid}/`}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="hover:text-[#2563EB] transition-colors cursor-pointer"
                                        >
                                            {paper.title || "No title available"}
                                        </a>
                                    </h3>
                                    {paper.why_it_matters && (
                                        <div className="mt-2 text-[12px] text-slate-600 bg-slate-50 p-2 rounded-lg border-l-2 border-indigo-500 font-medium leading-relaxed">
                                            <span className="text-[10px] uppercase tracking-wider text-indigo-600 font-bold block mb-1">AI Generated Abstract</span>
                                            {paper.why_it_matters}
                                        </div>
                                    )}
                                </td>
                                <td className="py-3 px-4">
                                    <span className="text-[12px] text-[#64748B] font-medium line-clamp-1">
                                        {paper.journal || "PubMed Central"}
                                    </span>
                                </td>
                                <td className="py-3 px-4 text-center">
                                    <div className="inline-flex items-center justify-center w-9 h-9 rounded-full bg-[#F1F5F9] text-[12px] font-black text-[#0F172A] border border-[#E2E8F0]">
                                        {score}
                                    </div>
                                </td>
                                <td className="py-3 px-4 whitespace-nowrap">
                                    <div className="flex flex-col">
                                        <span className="text-[12px] text-[#64748B] font-bold">{paper.pub_date?.split('-')[0] || "2026"}</span>
                                        <span className="text-[10px] text-[#94A3B8] font-medium uppercase">{paper.pub_date?.split('-')[1] || "JAN"}</span>
                                    </div>
                                </td>
                                <td className="py-3 px-4">
                                    <a
                                        href={`https://pubmed.ncbi.nlm.nih.gov/${paper.pmid}/`}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="text-[#2563EB] text-[13px] font-bold flex items-center gap-1 hover:underline"
                                    >
                                        View
                                        <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" /></svg>
                                    </a>
                                </td>
                            </tr>
                        );
                    })}
                </tbody>
            </table>
        </div>
    );
}
