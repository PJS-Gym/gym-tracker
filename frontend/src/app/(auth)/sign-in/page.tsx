import { auth } from "@clerk/nextjs/server";
import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";
import { SignInForm } from "@/features/auth/sign-in-form";
import { withoutClerk } from "@/lib/ui-preview";

export const metadata: Metadata = { title: "Logowanie" };

// After signing in the form returns to the `redirect_url` the proxy added, or to Start.
export default function SignInPage() {
  if (withoutClerk) return <p className="m-0 text-center text-fg-2">Tryb bez Clerka: logowanie jest wyłączone.</p>;
  return (
    <Suspense>
      <GuestsOnly />
    </Suspense>
  );
}

async function GuestsOnly() {
  if ((await auth()).userId) redirect("/");
  return <SignInForm />;
}
