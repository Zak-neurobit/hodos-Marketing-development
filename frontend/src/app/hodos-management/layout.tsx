import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "HODOS Management Center - Ultimate Law Firm Revenue Intelligence Platform",
  description:
    "Complete control center for 70+ AI agents, advanced marketing channels, legal software integrations, and revenue optimization for law firms",
  keywords:
    "law firm management, AI agents, legal marketing automation, revenue intelligence, case predictions, settlement forecasting, compliance monitoring",
  authors: [{ name: "HODOS AI" }],
  openGraph: {
    title: "HODOS Management Center - Ultimate Law Firm Intelligence",
    description:
      "70+ AI Agents working together to maximize law firm revenue and operational efficiency",
    type: "website",
    locale: "en_US",
    siteName: "HODOS AI",
  },
};

export default function HODOSManagementLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      {children}
    </div>
  );
}