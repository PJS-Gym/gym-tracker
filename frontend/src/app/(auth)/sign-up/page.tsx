import { auth } from "@clerk/nextjs/server";
import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";
import { OnboardingSignUp } from "@/features/onboarding/onboarding-sign-up";
import { withoutClerk } from "@/lib/ui-preview";

export const metadata: Metadata = { title: "Załóż konto" };

export default function SignUpPage() {
  if (withoutClerk) return <p className="m-0 text-center text-fg-2">Tryb bez Clerka: logowanie jest wyłączone.</p>;
  return (
    <Suspense>
      <GuestsOnly />
    </Suspense>
  );
}

async function GuestsOnly() {
  if ((await auth()).userId) redirect("/");
  return <OnboardingSignUp />;
}
