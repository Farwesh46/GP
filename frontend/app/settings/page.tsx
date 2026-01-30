"use client";

import { useEffect, useState } from "react";
import { useSession } from "next-auth/react";
import { useRouter } from "next/navigation";
import { createApiClient } from "../../lib/api";
import TherapeuticAreaSelector from "../../components/TherapeuticAreaSelector";

export default function SettingsPage() {
    const { data: session, status, update } = useSession();
    const router = useRouter();

    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [selectedAreas, setSelectedAreas] = useState<string[]>([]);
    const [isActive, setIsActive] = useState(true);
    const [frequency, setFrequency] = useState("DAILY");
    const [msg, setMsg] = useState<{ type: 'success' | 'error', text: string } | null>(null);

    const isPremium = session?.user?.role?.toLowerCase() === "premium";

    useEffect(() => {
        if (status === "unauthenticated") {
            router.replace("/login");
            return;
        }

        const loadData = async () => {
            try {
                const api = createApiClient(session?.accessToken);
                const prefRes = await api.get("/preferences/me");
                setSelectedAreas(prefRes.data.therapeutic_areas || []);
                setIsActive(prefRes.data.is_active ?? true);
                setFrequency(prefRes.data.frequency || "DAILY");
            } catch (err) {
                console.error("Failed to load settings", err);
            } finally {
                setLoading(false);
            }
        };

        if (session?.accessToken) {
            loadData();
        }
    }, [status, session, router]);

    const handleSavePreferences = async () => {
        setSaving(true);
        setMsg(null);
        try {
            const api = createApiClient(session?.accessToken);
            await api.post("/preferences/save", {
                therapeutic_areas: selectedAreas,
                frequency: frequency,
                is_active: isActive
            });
            setMsg({ type: "success", text: "Preferences saved successfully." });
        } catch (err) {
            setMsg({ type: "error", text: "Failed to save preferences." });
        } finally {
            setSaving(false);
        }
    };

    const handleUpgrade = async () => {
        if (!confirm("Confirm Upgrade to Premium?")) return;
        try {
            const api = createApiClient(session?.accessToken);
            await api.post("/premium/upgrade");
            await update();
            window.location.reload();
        } catch (err) {
            alert("Upgrade failed.");
        }
    };

    if (loading) {
        return (
            <div className="flex flex-col items-center justify-center min-h-screen bg-white">
                <div className="w-8 h-8 border-3 border-slate-300 border-t-blue-600 rounded-full animate-spin"></div>
                <p className="mt-3 text-slate-600 text-sm font-medium">Loading settings...</p>
            </div>
        );
    }

    return (
        <div className="settings-page-wrapper">
            <div className="min-h-screen bg-slate-50">
                <div className="mx-auto max-w-6xl px-6 py-8 settings-content">

                    {/* Header */}
                    <div className="flex items-start justify-between mb-8 pb-6 border-b border-slate-200">
                        <div>
                            <h1 className="text-2xl font-bold text-slate-900 mb-1">BioNova AI</h1>
                            <p className="text-sm text-slate-600 font-medium">Powered by Agilisium Consulting</p>
                        </div>
                        <div className="bg-blue-50 border border-blue-200 px-4 py-2 rounded">
                            <span className="text-sm font-semibold text-blue-700">Premium Member</span>
                        </div>
                    </div>

                    {/* Subscription Information Card */}
                    <div className="bg-white border border-slate-200 rounded-lg shadow-sm mb-6 overflow-hidden">
                        <div className="px-6 py-4 bg-slate-50 border-b border-slate-200">
                            <h2 className="text-base font-bold text-slate-900">Subscription Information</h2>
                        </div>
                        <div className="p-6">
                            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                                <div>
                                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Current Status</p>
                                    <div className="flex items-center gap-2">
                                        <span className="inline-block h-2 w-2 rounded-full bg-green-500"></span>
                                        <span className="text-sm font-semibold text-slate-900">{isPremium ? "Active" : "Inactive"}</span>
                                    </div>
                                </div>
                                <div>
                                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Plan Type</p>
                                    <p className="text-sm font-semibold text-slate-900">{isPremium ? "Premium Member" : "Basic"}</p>
                                </div>
                                <div>
                                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Expiry Date</p>
                                    <p className="text-sm font-semibold text-slate-900">February 21, 2026</p>
                                </div>
                                <div className="flex items-end">
                                    {isPremium ? (
                                        <button className="text-sm font-semibold text-red-600 hover:text-red-700 hover:underline">
                                            Cancel Subscription
                                        </button>
                                    ) : (
                                        <button
                                            onClick={handleUpgrade}
                                            className="text-sm font-semibold text-blue-600 hover:text-blue-700 hover:underline"
                                        >
                                            Upgrade to Premium
                                        </button>
                                    )}
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Alert Preferences Card */}
                    <div className={`bg-white border border-slate-200 rounded-lg shadow-sm ${!isPremium ? "opacity-60 pointer-events-none" : ""}`}>
                        <div className="px-6 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                <svg className="w-5 h-5 text-slate-700" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
                                </svg>
                                <h2 className="text-base font-bold text-slate-900">Alert Preferences</h2>
                            </div>
                            <div className="flex items-center gap-3">
                                <span className="text-sm font-medium text-slate-600">Alerts On</span>
                                <button
                                    onClick={() => setIsActive(!isActive)}
                                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${isActive ? "bg-blue-600" : "bg-slate-300"}`}
                                >
                                    <span className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${isActive ? "translate-x-6" : "translate-x-1"}`} />
                                </button>
                            </div>
                        </div>

                        <div className="p-6 space-y-8">
                            {/* Alert Frequency */}
                            <div>
                                <div className="flex items-center gap-2 mb-3">
                                    <svg className="w-4 h-4 text-slate-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                                    </svg>
                                    <label className="text-sm font-bold text-slate-900">Alert Frequency</label>
                                </div>
                                <select
                                    value={frequency}
                                    onChange={(e) => setFrequency(e.target.value)}
                                    className="w-full max-w-md px-4 py-2.5 bg-white border border-slate-300 rounded text-sm text-slate-900 font-medium focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                                >
                                    <option value="DAILY">Daily Digest (9:00 AM)</option>
                                    <option value="WEEKLY">Weekly Summary</option>
                                    <option value="INSTANT">Real-Time Alerts</option>
                                </select>
                            </div>

                            {/* Therapeutic Areas */}
                            <div>
                                <div className="flex items-center gap-2 mb-3">
                                    <svg className="w-4 h-4 text-slate-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                                    </svg>
                                    <label className="text-sm font-bold text-slate-900">Therapeutic Areas of Interest</label>
                                </div>
                                <p className="text-xs text-slate-600 mb-4 font-medium">
                                    We monitor PubMed for papers related to these selected medical domains.
                                </p>
                                <TherapeuticAreaSelector
                                    selectedcheck={selectedAreas}
                                    onChange={setSelectedAreas}
                                    disabled={!isPremium}
                                />
                            </div>

                            {/* Save Section */}
                            <div className="pt-6 border-t border-slate-200 flex items-center justify-between">
                                <div>
                                    {msg && (
                                        <p className={`text-sm font-semibold ${msg.type === 'success' ? 'text-green-600' : 'text-red-600'}`}>
                                            {msg.type === 'error' && '🔴 '}
                                            {msg.text}
                                        </p>
                                    )}
                                </div>
                                <button
                                    onClick={handleSavePreferences}
                                    disabled={saving || !isPremium}
                                    className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-2.5 rounded font-semibold text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                                >
                                    {saving ? "Saving..." : "Save Preferences"}
                                </button>
                            </div>
                        </div>
                    </div>

                </div>
            </div>
        </div>
    );
}
