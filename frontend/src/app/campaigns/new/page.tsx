"use client";

import CampaignWizard from "@/components/campaigns/CampaignWizard";
import { useRouter } from "next/navigation";

export default function NewCampaignPage() {
  const router = useRouter();

  const handleComplete = (data: any) => {
    console.log("Campaign created:", data);
    // In a real app, save this campaign to your backend
    router.push("/dashboard");
  };

  const handleCancel = () => {
    router.push("/dashboard");
  };

  return <CampaignWizard onComplete={handleComplete} onCancel={handleCancel} />;
}