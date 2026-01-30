"use client";

import { useEffect, useState } from "react";
import { createApiClient } from "../lib/api";
import { useSession } from "next-auth/react";

interface TherapeuticArea {
    id: string;
    name: string;
    keywords: string[];
}

interface Props {
    selectedcheck: string[];
    onChange: (selected: string[]) => void;
    disabled?: boolean;
}

export default function TherapeuticAreaSelector({ selectedcheck, onChange, disabled }: Props) {
    const { data: session } = useSession();
    const [areas, setAreas] = useState<TherapeuticArea[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchAreas = async () => {
            try {
                const api = createApiClient(session?.accessToken);
                const res = await api.get("/preferences/therapeutic-areas");
                setAreas(res.data);
            } catch (err) {
                console.error("Failed to load therapeutic areas", err);
            } finally {
                setLoading(false);
            }
        };

        if (session?.accessToken) {
            fetchAreas();
        }
    }, [session]);

    const toggleArea = (id: string) => {
        if (disabled) return;
        if (selectedcheck.includes(id)) {
            onChange(selectedcheck.filter((a) => a !== id));
        } else {
            onChange([...selectedcheck, id]);
        }
    };

    if (loading) {
        return (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {[...Array(6)].map((_, i) => (
                    <div key={i} className="h-8 animate-pulse bg-slate-100 rounded"></div>
                ))}
            </div>
        );
    }

    return (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-x-8 gap-y-4">
            {areas.map((area) => {
                const isSelected = selectedcheck.includes(area.id);
                return (
                    <div
                        key={area.id}
                        onClick={() => toggleArea(area.id)}
                        className={`flex items-center gap-3 p-2 rounded cursor-pointer transition-colors ${disabled ? "opacity-50 cursor-not-allowed" : "hover:bg-slate-50"}`}
                    >
                        <div className={`flex items-center justify-center w-5 h-5 border-2 rounded ${isSelected ? "bg-blue-600 border-blue-600" : "bg-white border-slate-300"}`}>
                            {isSelected && (
                                <svg className="w-3.5 h-3.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={4}>
                                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                                </svg>
                            )}
                        </div>
                        <span className="text-[14px] text-slate-700 font-semibold select-none">
                            {area.name}
                        </span>
                    </div>
                );
            })}
        </div>
    );
}
