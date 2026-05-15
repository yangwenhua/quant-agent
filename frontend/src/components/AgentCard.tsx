"use client";

import { motion } from "framer-motion";
import { ProgressEvent } from "@/lib/api";

interface AgentCardProps {
  phase: string;
  agentName: string;
  agentRole: string;
  status: "pending" | "running" | "completed" | "error";
  summary?: string;
  index: number;
}

const statusColors = {
  pending:  { border: "border-black/5", bg: "", text: "text-apple-secondary", dot: "bg-apple-secondary/30" },
  running:  { border: "border-apple-blue/30", bg: "bg-apple-blue/[0.03]", text: "text-apple-text", dot: "bg-apple-blue animate-pulse" },
  completed:{ border: "border-apple-green/30", bg: "", text: "text-apple-text", dot: "bg-apple-green" },
  error:    { border: "border-apple-red/30", bg: "bg-apple-red/[0.03]", text: "text-apple-text", dot: "bg-apple-red" },
};

const statusLabels = {
  pending: "等待中",
  running: "分析中...",
  completed: "已完成",
  error: "出错",
};

export default function AgentCard({ phase, agentName, agentRole, status, summary, index }: AgentCardProps) {
  const colors = statusColors[status];

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: index * 0.08 }}
      className={`
        relative flex flex-col gap-2 rounded-2xl border p-5 transition-colors duration-500
        ${colors.border} ${colors.bg}
        ${status === "pending" ? "opacity-50" : "opacity-100"}
      `}
    >
      <div className="flex items-center gap-3">
        <div className={`h-2.5 w-2.5 rounded-full shrink-0 ${colors.dot}`} />
        <span className="text-[15px] font-semibold text-apple-text">{agentName}</span>
        <span className="ml-auto text-[12px] text-apple-secondary">{statusLabels[status]}</span>
      </div>

      <p className="text-[13px] text-apple-secondary leading-relaxed">{agentRole}</p>

      {status === "running" && (
        <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-black/[0.04]">
          <motion.div
            className="h-full rounded-full bg-apple-blue"
            initial={{ width: "0%" }}
            animate={{ width: "80%" }}
            transition={{ duration: 15, ease: "easeInOut" }}
          />
        </div>
      )}

      {summary && status === "completed" && (
        <motion.p
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          className="mt-1 text-[13px] text-apple-secondary/80 leading-relaxed line-clamp-2"
        >
          {summary}
        </motion.p>
      )}

      {status === "error" && summary && (
        <p className="mt-1 text-[13px] text-apple-red/80">{summary}</p>
      )}
    </motion.div>
  );
}
