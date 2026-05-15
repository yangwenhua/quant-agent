"use client";

import { useEffect, useState, useRef, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { motion } from "framer-motion";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import AgentCard from "@/components/AgentCard";
import { ProgressEvent, startAnalysis, createProgressStream, getResult } from "@/lib/api";

const PHASES = [
  { phase: "data_collection", name: "数据引擎", role: "采集市场数据" },
  { phase: "industry_analysis", name: "行业分析师", role: "行业趋势与政策分析" },
  { phase: "company_research", name: "公司研究员", role: "基本面与竞品调研" },
  { phase: "financial_analysis", name: "财务分析师", role: "财务指标与健康度评估" },
  { phase: "risk_assessment", name: "风险评估师", role: "多维风险识别与评级" },
  { phase: "report_generation", name: "投资顾问", role: "整合报告与投资建议" },
];

type PhaseStatus = "pending" | "running" | "completed" | "error";

interface AgentState {
  status: PhaseStatus;
  summary?: string;
}

const SESSION_KEY = "quant_agent_task";

export default function AnalyzePage() {
  const params = useParams();
  const router = useRouter();
  const stockCode = decodeURIComponent(params.id as string);

  const [agentStates, setAgentStates] = useState<Record<string, AgentState>>(
    Object.fromEntries(PHASES.map((p) => [p.phase, { status: "pending" }]))
  );
  const [allDone, setAllDone] = useState(false);
  const [error, setError] = useState("");
  const [reportContent, setReportContent] = useState("");
  const [reportLoading, setReportLoading] = useState(false);
  const [reconnecting, setReconnecting] = useState(false);
  const startedRef = useRef(false);
  const taskIdRef = useRef("");

  // Check for existing session on mount
  useEffect(() => {
    try {
      const saved = sessionStorage.getItem(SESSION_KEY);
      if (saved) {
        const session = JSON.parse(saved);
        if (session.stockCode === stockCode) {
          taskIdRef.current = session.taskId;
          setReconnecting(true);
        }
      }
    } catch {}
  }, [stockCode]);

  // Reconnect to existing session or start new analysis
  useEffect(() => {
    if (startedRef.current) return;
    if (reconnecting) {
      // Try to restore — poll for result
      startedRef.current = true;
      pollForResult(taskIdRef.current);
      return;
    }

    startedRef.current = true;

    const run = async () => {
      try {
        const { task_id } = await startAnalysis(stockCode);
        taskIdRef.current = task_id;
        // Save session so refreshes can reconnect
        try {
          sessionStorage.setItem(SESSION_KEY, JSON.stringify({ taskId: task_id, stockCode }));
        } catch {}
      } catch {
        setError("无法启动分析，请检查服务是否运行。");
        return;
      }

      createProgressStream(
        taskIdRef.current,
        (event: ProgressEvent) => {
          setAgentStates((prev) => ({
            ...prev,
            [event.phase]: {
              status: event.status as PhaseStatus,
              summary: event.summary || event.error || "",
            },
          }));
        },
        () => {
          setAllDone(true);
          sessionStorage.removeItem(SESSION_KEY);
        }
      );
    };

    run();
  }, [stockCode, reconnecting]);

  const pollForResult = useCallback((taskId: string) => {
    let attempts = 0;
    const maxAttempts = 120; // 2 minutes
    const poll = () => {
      getResult(taskId)
        .then((data) => {
          if (data.report_content) {
            setReportContent(data.report_content);
            setAllDone(true);
            setReconnecting(false);
            // Backfill agent states to show completed
            setAgentStates((prev) => {
              const next = { ...prev };
              for (const key of Object.keys(next)) {
                if (next[key].status === "pending") {
                  next[key] = { status: "completed", summary: "后台完成" };
                }
              }
              return next;
            });
            sessionStorage.removeItem(SESSION_KEY);
          } else if (data.status === "error") {
            setError(data.error || "分析失败");
            setReconnecting(false);
            sessionStorage.removeItem(SESSION_KEY);
          } else if (attempts < maxAttempts) {
            attempts++;
            setTimeout(poll, 2000);
          } else {
            setError("分析超时，请重试。");
            setReconnecting(false);
            sessionStorage.removeItem(SESSION_KEY);
          }
        })
        .catch(() => {
          // Task not found or still running
          if (attempts < maxAttempts) {
            attempts++;
            setTimeout(poll, 2000);
          } else {
            setError("分析超时，请重试。");
            setReconnecting(false);
            sessionStorage.removeItem(SESSION_KEY);
          }
        });
    };
    poll();
  }, []);

  // Fetch report when analysis completes
  useEffect(() => {
    if (!allDone || !taskIdRef.current || reportContent) return;
    setReportLoading(true);
    getResult(taskIdRef.current)
      .then((data) => {
        setReportContent(data.report_content || "");
        setReportLoading(false);
      })
      .catch(() => setReportLoading(false));
  }, [allDone, reportContent]);

  const doneCount = Object.values(agentStates).filter((s) => s.status === "completed").length;

  return (
    <main className="flex min-h-screen flex-col items-center justify-start px-6 py-10">
      <div className={reportContent ? "w-full max-w-[860px]" : "w-full max-w-[560px]"}>
        {/* Header */}
        <button
          onClick={() => router.push("/")}
          className="mb-8 flex items-center gap-1.5 text-[13px] text-apple-blue hover:opacity-70 transition-opacity"
        >
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 19.5L8.25 12l7.5-7.5" />
          </svg>
          返回
        </button>

        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h2 className="text-[24px] font-bold tracking-tight text-apple-text">
            {stockCode}
          </h2>
          <p className="text-[14px] text-apple-secondary mt-1">
            {reconnecting
              ? "正在恢复分析..."
              : allDone
                ? "分析完成"
                : "正在执行多智能体协同分析..."}
          </p>
        </motion.div>

        {/* Progress bar */}
        {!allDone && (
          <div className="mb-8">
            <div className="flex items-center justify-between text-[12px] text-apple-secondary mb-2">
              <span>{reconnecting ? "恢复中" : "分析进度"}</span>
              <span>{doneCount} / {PHASES.length}</span>
            </div>
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-black/[0.04]">
              <motion.div
                className="h-full rounded-full bg-apple-blue"
                initial={false}
                animate={{ width: `${Math.max(doneCount / PHASES.length * 100, reconnecting ? 30 : 0)}%` }}
                transition={{ duration: 0.5 }}
              />
            </div>
          </div>
        )}

        {/* Agent cards */}
        <div className="flex flex-col gap-3">
          {PHASES.map((p, i) => (
            <AgentCard
              key={p.phase}
              phase={p.phase}
              agentName={p.name}
              agentRole={p.role}
              status={agentStates[p.phase]?.status || "pending"}
              summary={agentStates[p.phase].summary && agentStates[p.phase].status === "completed"
                ? agentStates[p.phase].summary
                : undefined}
              index={i}
            />
          ))}
        </div>

        {/* Reconnecting hint */}
        {reconnecting && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="mt-8 flex items-center justify-center gap-3 text-[13px] text-apple-secondary"
          >
            <div className="h-4 w-4 animate-spin rounded-full border-2 border-apple-blue border-t-transparent" />
            分析正在后台进行中，请稍候...
          </motion.div>
        )}

        {/* Error */}
        {error && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="mt-6 p-4 rounded-xl bg-apple-red/[0.06] border border-apple-red/20 text-[14px] text-apple-red"
          >
            {error}
          </motion.div>
        )}

        {/* Report */}
        {allDone && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
            className="mt-10"
          >
            {reportLoading ? (
              <div className="flex items-center justify-center py-20">
                <div className="h-5 w-5 animate-spin rounded-full border-2 border-apple-blue border-t-transparent" />
                <span className="ml-3 text-[14px] text-apple-secondary">加载报告中...</span>
              </div>
            ) : reportContent ? (
              <>
                <div className="mb-6 flex items-center justify-between">
                  <h3 className="text-[17px] font-semibold text-apple-text">投资分析报告</h3>
                  <button
                    onClick={() => {
                      sessionStorage.removeItem(SESSION_KEY);
                      router.push("/");
                    }}
                    className="rounded-full bg-apple-blue px-5 py-2 text-[13px] font-medium text-white shadow-[0_2px_8px_rgba(0,113,227,0.3)] hover:shadow-[0_4px_12px_rgba(0,113,227,0.4)] active:scale-[0.98] transition-all"
                  >
                    分析新的股票
                  </button>
                </div>
                <article className="prose prose-slate max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {reportContent}
                  </ReactMarkdown>
                </article>
              </>
            ) : (
              <div className="text-center py-16">
                <p className="text-[14px] text-apple-secondary">报告内容获取失败，请重试。</p>
              </div>
            )}
          </motion.div>
        )}
      </div>
    </main>
  );
}
