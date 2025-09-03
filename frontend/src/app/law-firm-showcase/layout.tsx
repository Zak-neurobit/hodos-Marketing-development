import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "HODOS AI Law Firm Showcase - Revenue Intelligence Platform",
  description:
    "Experience how 56 AI agents work together to maximize law firm revenue through predictive analytics, case value forecasting, and marketing optimization",
  keywords:
    "law firm AI, case value prediction, settlement forecasting, legal marketing automation, attorney revenue optimization",
  openGraph: {
    title: "HODOS AI Law Firm Showcase",
    description:
      "See how AI transforms law firm revenue with predictive analytics",
    type: "website",
  },
};

export default function LawFirmShowcaseLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}