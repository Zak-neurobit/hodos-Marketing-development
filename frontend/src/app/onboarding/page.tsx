"use client";

import BusinessSetupWizard from "@/components/onboarding/BusinessSetupWizard";
import { useRouter } from "next/navigation";

export default function OnboardingPage() {
  const router = useRouter();

  const handleComplete = (data: any) => {
    console.log("Setup completed:", data);
    // In a real app, save this data to your backend
    router.push("/dashboard");
  };

  const handleSkip = () => {
    router.push("/dashboard");
  };

  return <BusinessSetupWizard onComplete={handleComplete} onSkip={handleSkip} />;
}