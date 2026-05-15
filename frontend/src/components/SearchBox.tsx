"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useRouter } from "next/navigation";
import { searchStocks, StockResult } from "@/lib/api";

export default function SearchBox() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<StockResult[]>([]);
  const [selectedIdx, setSelectedIdx] = useState(-1);
  const [loading, setLoading] = useState(false);
  const [focused, setFocused] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const router = useRouter();
  const debounceRef = useRef<NodeJS.Timeout>();

  const doSearch = useCallback(async (q: string) => {
    if (q.length < 1) {
      setResults([]);
      return;
    }
    setLoading(true);
    try {
      const res = await searchStocks(q);
      setResults(res);
      setSelectedIdx(-1);
    } catch {
      setResults([]);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => doSearch(query), 200);
    return () => { if (debounceRef.current) clearTimeout(debounceRef.current); };
  }, [query, doSearch]);

  const selectStock = (stock: StockResult) => {
    setQuery("");
    setResults([]);
    setFocused(false);
    router.push(`/analyze/${encodeURIComponent(stock.code)}`);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setSelectedIdx((i) => Math.min(i + 1, results.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setSelectedIdx((i) => Math.max(i - 1, 0));
    } else if (e.key === "Enter" && selectedIdx >= 0 && results[selectedIdx]) {
      selectStock(results[selectedIdx]);
    }
  };

  return (
    <div className="relative w-full max-w-[520px]">
      <div className={`
        relative flex items-center rounded-2xl border bg-white/80 backdrop-blur-xl
        shadow-[0_4px_24px_rgba(0,0,0,0.06)] transition-all duration-300
        ${focused ? "border-apple-blue/40 shadow-[0_8px_32px_rgba(0,113,227,0.12)]" : "border-black/5 hover:shadow-[0_8px_24px_rgba(0,0,0,0.08)]"}
      `}>
        <svg className="ml-4 h-5 w-5 shrink-0 text-apple-secondary" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
        <input
          ref={inputRef}
          type="text"
          className="flex-1 bg-transparent px-3 py-4 text-[17px] text-apple-text placeholder:text-apple-secondary/60 outline-none"
          placeholder="输入股票代码或公司名称..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => setFocused(true)}
          onBlur={() => setTimeout(() => setFocused(false), 200)}
          onKeyDown={handleKeyDown}
        />
        {loading && (
          <div className="mr-4 h-4 w-4 animate-spin rounded-full border-2 border-apple-blue border-t-transparent" />
        )}
      </div>

      <AnimatePresence>
        {focused && results.length > 0 && (
          <motion.ul
            initial={{ opacity: 0, y: -8, scaleY: 0.96 }}
            animate={{ opacity: 1, y: 4, scaleY: 1 }}
            exit={{ opacity: 0, y: -8, scaleY: 0.96 }}
            transition={{ duration: 0.15 }}
            className="absolute left-0 right-0 top-full z-50 mt-2 overflow-hidden rounded-2xl border border-black/5 bg-white/95 backdrop-blur-xl shadow-[0_12px_40px_rgba(0,0,0,0.1)]"
          >
            {results.map((stock, i) => (
              <li
                key={stock.code}
                className={`
                  flex items-center gap-3 px-4 py-3 cursor-pointer transition-colors duration-75
                  ${i === selectedIdx ? "bg-apple-blue/6" : "hover:bg-black/[0.03]"}
                `}
                onMouseDown={() => selectStock(stock)}
                onMouseEnter={() => setSelectedIdx(i)}
              >
                <span className="shrink-0 w-10 h-6 rounded-md bg-black/[0.04] flex items-center justify-center text-[11px] font-semibold text-apple-secondary">
                  {stock.market}
                </span>
                <span className="flex-1 text-[15px] font-medium text-apple-text truncate">
                  {stock.name}
                </span>
                <span className="text-[12px] text-apple-secondary font-mono shrink-0">
                  {stock.code}
                </span>
              </li>
            ))}
          </motion.ul>
        )}
      </AnimatePresence>
    </div>
  );
}
