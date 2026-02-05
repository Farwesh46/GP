"use client";

import { useEffect, useState } from "react";
import { useSession } from "next-auth/react";
import { useRouter } from "next/navigation";
import Sidebar from "../../components/Sidebar";
import PapersTable from "../../components/PapersTable";
import Chatbot from "../../components/Chatbot";

export default function DashboardPage() {
  const { data: session, status } = useSession();
  const router = useRouter();

  // State Groups
  const [highlyRelevant, setHighlyRelevant] = useState<any[]>([]);
  const [topRecommended, setTopRecommended] = useState<any[]>([]);
  const [allResults, setAllResults] = useState<any[] | null>(null);
  const [metaInsight, setMetaInsight] = useState<string>("");
  const [loading, setLoading] = useState(false);

  // Pagination state
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 5;

  // Hydrate from localStorage on mount (survive reload)
  useEffect(() => {
    const cached = localStorage.getItem("bionova_last_search");
    if (cached) {
      try {
        const data = JSON.parse(cached);
        setHighlyRelevant(data.highly_relevant || []);
        setTopRecommended(data.top_recommended || []);
        setAllResults(data.all_results || []);
        setMetaInsight(data.meta_insight || "");
      } catch (e) {
        console.error("Failed to hydrate search state", e);
      }
    }
  }, []);

  useEffect(() => {
    if (status === "unauthenticated") {
      router.push("/login");
    }
  }, [status, router]);

  // Listen for search start and complete from Sidebar
  useEffect(() => {
    const handleSearchStart = () => {
      setHighlyRelevant([]);
      setTopRecommended([]);
      setAllResults(null);
      setMetaInsight("");
      setLoading(true);
    };

    const handleSearchComplete = (event: any) => {
      const data = (event as any).detail;
      setLoading(false);

      if (data?.success) {
        setHighlyRelevant(data.highly_relevant || []);
        setTopRecommended(data.top_recommended || []);
        setAllResults(data.all_results || []);
        setMetaInsight(data.meta_insight || "");
        setCurrentPage(1);

        // Persist for reloads
        localStorage.setItem("bionova_last_search", JSON.stringify(data));
      } else {
        // Handle failure to stop loading gracefully
        console.error("Dashboard: Pipeline reported failure", data?.message);
        setAllResults(prev => prev || []); // Reset to empty instead of null to stop loading view
      }
    };

    window.addEventListener("searchStart", handleSearchStart);
    window.addEventListener("searchComplete", handleSearchComplete);

    return () => {
      window.removeEventListener("searchStart", handleSearchStart);
      window.removeEventListener("searchComplete", handleSearchComplete);
    };
  }, []);

  if (status === "loading") {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  // Calculate pagination for Section 4
  const indexOfLastItem = currentPage * itemsPerPage;
  const indexOfFirstItem = indexOfLastItem - itemsPerPage;
  const currentTableResults = allResults ? allResults.slice(indexOfFirstItem, indexOfLastItem) : [];
  const totalPages = allResults ? Math.ceil(allResults.length / itemsPerPage) : 0;

  return (
    <div className="flex h-full overflow-hidden">
      {/* LEFT SIDEBAR */}
      <div className="flex-shrink-0">
        <Sidebar />
      </div>

      {/* MAIN CONTENT */}
      <div className="flex-1 overflow-y-auto bg-[#F8FAFC]">
        <div className="max-w-7xl mx-auto p-5 space-y-[14px]">
          {/* Dashboard Header Bar */}
          <div className="flex items-center justify-between mb-1">
            <div>
              <h1 className="text-[22px] font-black text-[#0F172A] tracking-tight">Pipeline Dashboard</h1>
              <p className="text-[#64748B] text-[13px] font-medium">Monitoring clinical research and therapeutic relevance</p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6">
            <div className="bg-white rounded-[12px] shadow-sm border border-[#E2E8F0] p-[16px] space-y-[14px]">
              <div className="flex flex-col gap-0.5">
                <div className="flex items-center gap-3">
                  <div className="p-1.5 bg-yellow-50 rounded-lg text-yellow-600">
                    <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20"><path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" /></svg>
                  </div>
                  <h2 className="text-[16px] font-black text-[#0F172A]">Highly Relevant Evidence</h2>
                </div>
                <p className="text-[12px] text-[#64748B] font-medium">Top 3 critical discoveries matching your prompt and therapeutic focus</p>
              </div>

              {metaInsight && (
                <div className="bg-blue-50/50 p-3.5 rounded-xl border border-blue-100">
                  <div className="flex items-start gap-3">
                    <div className="mt-0.5">
                      <svg className="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
                    </div>
                    <div>
                      <h3 className="text-[13px] font-bold text-blue-900 mb-0.5">AI Research Synthesis</h3>
                      <p className="text-[13px] text-slate-700 leading-relaxed">{metaInsight}</p>
                    </div>
                  </div>
                </div>
              )}
              <div className="pt-1">
                <PapersTable papers={highlyRelevant} />
              </div>
            </div>

            {topRecommended.length > 0 && (
              <div className="bg-white rounded-[12px] shadow-sm border border-[#E2E8F0] p-[16px] space-y-[14px]">
                <div className="flex flex-col gap-0.5">
                  <div className="flex items-center gap-3">
                    <div className="p-1.5 bg-blue-50 rounded-lg text-blue-600">
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" /></svg>
                    </div>
                    <h2 className="text-[16px] font-black text-[#0F172A]">Top Recommended Papers</h2>
                  </div>
                  <p className="text-[12px] text-[#64748B] font-medium">Ranked by composite score and publication freshness</p>
                </div>
                <div className="pt-1">
                  <PapersTable papers={topRecommended.slice(0, 5)} />
                </div>
              </div>
            )}

            {allResults && allResults.length > 0 && (
              <div className="bg-white rounded-[12px] shadow-sm border border-[#E2E8F0] p-[16px] space-y-[14px]">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="p-1.5 bg-slate-50 rounded-lg text-slate-600">
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M4 6h16M4 10h16M4 14h16M4 18h16" /></svg>
                    </div>
                    <h2 className="text-[16px] font-black text-[#0F172A]">Total Pipeline Results ({allResults.length})</h2>
                  </div>
                  {totalPages > 1 && (
                    <div className="flex items-center gap-2">
                      <button onClick={() => setCurrentPage(p => Math.max(1, p - 1))} className="p-1.5 px-3 bg-white border border-[#E2E8F0] rounded-lg text-[11px] font-bold hover:bg-slate-50 transition-colors">Prev</button>
                      <span className="text-[11px] font-bold text-[#64748B]">Page {currentPage} of {totalPages}</span>
                      <button onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))} className="p-1.5 px-3 bg-white border border-[#E2E8F0] rounded-lg text-[11px] font-bold hover:bg-slate-50 transition-colors">Next</button>
                    </div>
                  )}
                </div>
                <div className="pt-1">
                  <PapersTable papers={currentTableResults} />
                </div>
              </div>
            )}
          </div>

          {!loading && !allResults && (
            <div className="flex flex-col items-center justify-center py-32 text-center">
              <div className="w-20 h-20 bg-slate-50 rounded-[28px] flex items-center justify-center text-slate-200 mb-6 border border-dashed border-slate-200">
                <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>
              </div>
              <h2 className="text-xl font-black text-[#0F172A] tracking-tight">Ready for Research Pipeline</h2>
              <p className="text-[#64748B] text-[13px] font-medium mt-1 max-w-sm">Enter a query in the search pipeline to begin deep AI literature analysis.</p>
            </div>
          )}

          {loading && (
            <div className="flex flex-col items-center justify-center py-32 text-center">
              <div className="w-10 h-10 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mb-5"></div>
              <h2 className="text-[18px] font-bold text-[#0F172A]">Executing AI Pipeline...</h2>
              <p className="text-[#64748B] text-[13px] font-medium mt-1">Fetching papers and generating clinical insights</p>
            </div>
          )}
        </div>
      </div>
      <Chatbot />
    </div>
  );
}