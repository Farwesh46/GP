"use client";

import { useState, useRef, useEffect } from "react";
import { useSession } from "next-auth/react";
import { useRouter } from "next/navigation";
import { createApiClient, extractErrorMessage } from "../lib/api";

export default function Chatbot() {
    const { data: session } = useSession();
    const router = useRouter();
    const [isOpen, setIsOpen] = useState(false);

    // Check if user is premium
    const isPremium = session?.user?.role?.toLowerCase() === "premium";
    const [messages, setMessages] = useState<{
        role: "bot" | "user";
        text: string;
        source?: string;
        papers?: { pmid: string; title: string; journal: string }[];
    }[]>([
        { role: "bot", text: "Hello! I am BioNova AI Assistant. How can I help you today?" }
    ]);
    const [input, setInput] = useState("");
    const [loading, setLoading] = useState(false);

    // For draggability (simple implementation)
    const [position, setPosition] = useState({ x: 0, y: 0 });
    const chatRef = useRef<HTMLDivElement>(null);
    const scrollRef = useRef<HTMLDivElement>(null);

    // Constant for bottom-right spacing
    const MARGIN = 24;

    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [messages, loading]);

    const handleSend = async () => {
        if (!input.trim() || loading) return;

        const userMsg = input.trim();
        setInput("");
        setMessages(prev => [...prev, { role: "user", text: userMsg }]);
        setLoading(true);

        try {
            if (!session?.accessToken) {
                setMessages(prev => [...prev, { role: "bot", text: "Session expired or not ready. Please refresh." }]);
                return;
            }
            const api = createApiClient(session.accessToken);
            const response = await api.post("/ai/chatbot", {
                message: userMsg
            });

            if (response.data.success || response.data.reply) {
                setMessages(prev => [...prev, {
                    role: "bot",
                    text: response.data.reply,
                    source: response.data.source,
                    papers: response.data.papers
                }]);
            } else {
                setMessages(prev => [...prev, { role: "bot", text: "Something went wrong." }]);
            }
        } catch (err: any) {
            console.error("Chatbot error:", err);
            const errorMessage = extractErrorMessage(err);
            setMessages(prev => [...prev, { role: "bot", text: errorMessage }]);
        } finally {
            setLoading(false);
        }
    };

    const toggleChat = () => setIsOpen(!isOpen);

    return (
        <div className="fixed bottom-6 right-6 z-[9999] font-sans">
            {/* Floating Action Button */}
            {!isOpen && (
                <button
                    onClick={toggleChat}
                    className="group relative flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-[#1E3A8A] to-[#2563EB] text-white shadow-2xl transition-all duration-300 hover:scale-110 active:scale-95"
                >
                    <svg className="h-7 w-7 transition-transform group-hover:rotate-12" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
                    </svg>
                    <span className="absolute -top-1 -right-1 flex h-4 w-4">
                        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-blue-400 opacity-75"></span>
                        <span className="relative inline-flex h-4 w-4 rounded-full bg-blue-500"></span>
                    </span>
                </button>
            )}

            {/* Chat Window */}
            {isOpen && (
                <div
                    ref={chatRef}
                    className="flex h-[500px] w-[380px] flex-col overflow-hidden rounded-2xl bg-white shadow-[0_20px_50px_rgba(0,0,0,0.2)] border border-[#E2E8F0] transition-all duration-300 animate-in fade-in zoom-in slide-in-from-bottom-10"
                >
                    {/* Header */}
                    <div className="flex items-center justify-between bg-gradient-to-r from-[#0F172A] to-[#1E293B] p-4 text-white">
                        <div className="flex items-center gap-3">
                            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-500/20 text-blue-400">
                                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                                </svg>
                            </div>
                            <div>
                                <h3 className="text-sm font-bold tracking-tight">BioNova AI Assistant</h3>
                                <div className="flex items-center gap-1.5">
                                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-500"></span>
                                    <span className="text-[10px] font-medium text-slate-400 uppercase tracking-widest">Online</span>
                                </div>
                            </div>
                        </div>
                        <div className="flex items-center gap-2">
                            <button onClick={toggleChat} className="rounded-lg p-1 hover:bg-white/10 transition-colors">
                                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                                </svg>
                            </button>
                        </div>
                    </div>

                    {isPremium ? (
                        <>
                            {/* Messages Area */}
                            <div
                                ref={scrollRef}
                                className="flex-1 overflow-y-auto bg-[#F8FAFC] p-4 space-y-4"
                            >
                                {messages.map((msg, idx) => {
                                    const cleanAIText = (text: string) => {
                                        return text
                                            .replace(/\*\*/g, "")       // remove bold markers
                                            .replace(/---/g, "")        // remove dividers
                                            .replace(/\|/g, " ")        // remove table pipes
                                            .replace(/#+\s/g, "");      // remove markdown headings
                                    };

                                    return (
                                        <div key={idx} className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
                                            <div
                                                className={`max-w-[85%] rounded-[18px] p-3 text-[14px] leading-[1.6] whitespace-pre-line shadow-sm ${msg.role === 'user'
                                                    ? 'bg-[#2563EB] text-white rounded-tr-none'
                                                    : 'bg-white text-[#0F172A] border border-[#E2E8F0] rounded-tl-none'
                                                    }`}
                                            >
                                                {msg.role === 'bot' ? cleanAIText(msg.text) : msg.text}

                                                {/* Meta Info for Bot Messages */}
                                                {msg.role === 'bot' && msg.source && (
                                                    <div className="mt-2 pt-2 border-t border-slate-100 flex items-center gap-1.5">
                                                        <span className="text-[10px] font-bold text-blue-600 uppercase tracking-tighter">Source:</span>
                                                        <span className="text-[10px] font-medium text-slate-500 uppercase tracking-tighter">{msg.source}</span>
                                                    </div>
                                                )}

                                                {/* Referenced Papers */}
                                                {msg.role === 'bot' && msg.papers && msg.papers.length > 0 && (
                                                    <div className="mt-2 space-y-1">
                                                        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-tighter">Referenced Evidence:</p>
                                                        {msg.papers.map((p, pidx) => (
                                                            <a
                                                                key={pidx}
                                                                href={`https://pubmed.ncbi.nlm.nih.gov/${p.pmid}/`}
                                                                target="_blank"
                                                                rel="noopener noreferrer"
                                                                className="flex flex-col bg-slate-50 p-1.5 rounded-lg border border-slate-100 hover:bg-blue-50 hover:border-blue-200 transition-colors group"
                                                            >
                                                                <span className="text-[11px] font-bold text-slate-800 line-clamp-1 group-hover:text-blue-700">{p.title}</span>
                                                                <div className="flex items-center gap-2 mt-0.5">
                                                                    <span className="text-[9px] font-medium text-blue-600">PMID: {p.pmid}</span>
                                                                    <span className="text-[9px] text-slate-400 truncate">{p.journal}</span>
                                                                    <svg className="h-2.5 w-2.5 text-slate-300 group-hover:text-blue-400 ml-auto" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                                                                    </svg>
                                                                </div>
                                                            </a>
                                                        ))}
                                                    </div>
                                                )}
                                            </div>
                                        </div>
                                    );
                                })}
                                {loading && (
                                    <div className="flex justify-start">
                                        <div className="max-w-[85%] rounded-[18px] rounded-tl-none p-3 bg-white border border-[#E2E8F0] shadow-sm">
                                            <div className="flex gap-1">
                                                <div className="h-1 w-1 animate-bounce rounded-full bg-slate-400"></div>
                                                <div className="h-1 w-1 animate-bounce rounded-full bg-slate-400 [animation-delay:0.2s]"></div>
                                                <div className="h-1 w-1 animate-bounce rounded-full bg-slate-400 [animation-delay:0.4s]"></div>
                                            </div>
                                        </div>
                                    </div>
                                )}
                            </div>

                            {/* Input Area */}
                            <div className="border-t border-[#F1F5F9] bg-white p-4">
                                <div className="relative flex items-center">
                                    <input
                                        type="text"
                                        value={input}
                                        onChange={(e) => setInput(e.target.value)}
                                        onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                                        placeholder="How can I help with your research?"
                                        className="w-full rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] py-2.5 pl-4 pr-12 text-sm text-[#0F172A] placeholder:text-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-4 focus:ring-blue-500/10 transition-all"
                                    />
                                    <button
                                        onClick={handleSend}
                                        disabled={!input.trim() || loading}
                                        className={`absolute right-1.5 rounded-lg p-1.5 transition-all ${input.trim() && !loading
                                            ? 'bg-[#2563EB] text-white shadow-lg'
                                            : 'text-slate-300'
                                            }`}
                                    >
                                        <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                                        </svg>
                                    </button>
                                </div>
                            </div>
                        </>
                    ) : (
                        <div className="chatbot-upgrade">
                            <h3>BioNova AI Assistant</h3>
                            <p>This feature is available for Premium Members only.</p>
                            <button onClick={() => router.push('/settings')}>
                                Upgrade to Premium
                            </button>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
