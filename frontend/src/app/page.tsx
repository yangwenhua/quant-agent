"use client";

import { motion } from "framer-motion";
import SearchBox from "@/components/SearchBox";

export default function HomePage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-6">
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6, ease: [0.25, 0.1, 0.25, 1] }}
        className="flex flex-col items-center gap-8 w-full max-w-[520px]"
      >
        {/* Logo / Title */}
        <div className="flex flex-col items-center gap-3">
          <motion.div
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="h-16 w-16 rounded-2xl bg-gradient-to-br from-apple-blue to-blue-500 flex items-center justify-center shadow-[0_4px_16px_rgba(0,113,227,0.25)]"
          >
            <svg className="h-8 w-8 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 013 19.875v-6.75zM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V8.625zM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V4.125z" />
            </svg>
          </motion.div>

          <h1 className="text-[28px] font-bold tracking-tight text-apple-text">
            QuantAgent
          </h1>
          <p className="text-[15px] text-apple-secondary -mt-1">
            智能量化投资分析助手
          </p>
        </div>

        {/* Search Box */}
        <SearchBox />
      </motion.div>

      {/* Footer */}
      <p className="fixed bottom-6 text-[12px] text-apple-secondary/60">
        数据仅供参考，不构成投资建议
      </p>
    </main>
  );
}
