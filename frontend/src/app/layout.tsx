import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "HODOS AI - Law Firm Revenue Intelligence Platform",
  description:
    "56 AI Agents working 24/7 to maximize your law firm's revenue through intelligent marketing automation and case value predictions",
  keywords:
    "law firm marketing, AI agents, legal marketing, case predictions, settlement forecasting, attorney marketing",
  authors: [{ name: "HODOS AI" }],
  openGraph: {
    title: "HODOS AI - Law Firm Revenue Intelligence",
    description:
      "56 AI Agents maximizing law firm revenue through intelligent automation",
    type: "website",
    locale: "en_US",
    siteName: "HODOS AI",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>{children}</body>
    </html>
  );
}
