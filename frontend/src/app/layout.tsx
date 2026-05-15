import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "QuantAgent — 智能量化投资分析",
  description: "多智能体协同量化投资分析系统",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
