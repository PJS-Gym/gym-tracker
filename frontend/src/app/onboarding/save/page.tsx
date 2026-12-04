import type { Metadata } from "next";
import { FinishOnboarding } from "@/features/onboarding/finish-onboarding";

export const metadata: Metadata = {
  title: "Zapisujemy profil",
};

// Clerk opens this after every sign-up (AFTER_SIGN_UP in features/auth/sign-up-form.tsx).
export default function FinishOnboardingPage() {
  return <FinishOnboarding />;
}
