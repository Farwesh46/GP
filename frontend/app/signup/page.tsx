"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { createApiClient } from "../../lib/api";

export default function SignupPage() {
    const router = useRouter();
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [fullName, setFullName] = useState("");
    const [error, setError] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setError(null);

        // Client-side validations
        if (password !== confirmPassword) {
            setError("Passwords do not match. Please re-enter matching passwords.");
            setLoading(false);
            return;
        }

        if (password.length < 8) {
            setError("Password must be at least 8 characters long for security.");
            setLoading(false);
            return;
        }

        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            setError("Please enter a valid email address.");
            setLoading(false);
            return;
        }

        try {
            const api = createApiClient();
            await api.post("/auth/signup", {
                email,
                password,
                full_name: fullName,
            });

            // Success - redirect to login
            router.push("/login?signup=success");
        } catch (err: any) {
            // ✅ FIX: Use helper to prevent object rendering crash
            const { extractErrorMessage } = require("../../lib/api");
            setError(extractErrorMessage(err));
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
            <div className="w-full max-w-md animate-fade-in space-y-8 rounded-2xl bg-white p-8 shadow-xl ring-1 ring-slate-200">
                <div className="text-center">
                    <div className="mx-auto flex h-16 w-16 items-center justify-center overflow-hidden rounded-xl bg-white mb-4 shadow-lg ring-1 ring-slate-100">
                        <img
                            src="/logo.jpg"
                            alt="BioNova AI Logo"
                            className="h-full w-full object-contain p-1"
                        />
                    </div>
                    <h1 className="text-2xl font-black tracking-tight text-slate-900">BioNova AI</h1>
                    <p className="mt-2 text-sm text-slate-500 font-medium">Join the next generation of scientific monitoring</p>
                    <p className="text-[10px] text-blue-600 font-bold uppercase tracking-widest mt-1">Powered by Agilisium Consulting</p>
                </div>

                <form className="space-y-5" onSubmit={handleSubmit}>
                    <div>
                        <label className="block text-sm font-medium text-slate-700">Full Name</label>
                        <input
                            type="text"
                            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 text-sm"
                            value={fullName}
                            onChange={(e) => setFullName(e.target.value)}
                            placeholder="Dr. Jane Doe"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-slate-700">Email Address</label>
                        <input
                            type="email"
                            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 text-sm"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            required
                            placeholder="you@example.com"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-slate-700">Password</label>
                        <input
                            type="password"
                            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 text-sm"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            required
                            placeholder="Min. 8 characters"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-slate-700">Confirm Password</label>
                        <input
                            type="password"
                            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 text-sm"
                            value={confirmPassword}
                            onChange={(e) => setConfirmPassword(e.target.value)}
                            required
                            placeholder="Re-enter password"
                        />
                    </div>

                    {error && (
                        <div className="rounded-lg bg-red-50 p-3 text-sm text-red-600 border border-red-100 font-medium">
                            {error}
                        </div>
                    )}

                    <div className="flex items-start gap-2 pt-1">
                        <input
                            type="checkbox"
                            required
                            id="terms"
                            className="mt-1 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                        />
                        <label htmlFor="terms" className="text-xs text-slate-500 leading-relaxed">
                            I agree to the <a href="#" className="text-blue-600 hover:underline font-semibold">Terms of Service</a> and <a href="#" className="text-blue-600 hover:underline font-semibold">Privacy Policy</a>
                        </label>
                    </div>

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full transform rounded-lg bg-blue-600 px-4 py-2.5 text-center text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500/40 disabled:opacity-70 disabled:cursor-not-allowed"
                    >
                        {loading ? "Processing..." : "Create Account"}
                    </button>
                </form>

                <div className="text-center text-sm">
                    <span className="text-slate-500">Already have an account? </span>
                    <Link href="/login" className="font-semibold text-blue-600 hover:text-blue-500 transition-all">
                        Sign in
                    </Link>
                </div>
            </div>
        </div>
    );
}
