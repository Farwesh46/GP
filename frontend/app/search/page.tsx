"use client";

import SearchInterface from "../../components/SearchInterface";

export default function SearchPage() {
  return (
    <div className="pb-20 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div className="mb-12 pt-8 text-center lg:text-left">
        <h1 className="text-3xl font-semibold text-slate-900 tracking-tight">
          Research
        </h1>
        <p className="text-slate-500 mt-1">Literature exploration and analysis</p>
      </div>

      <SearchInterface />
    </div>
  );
}
