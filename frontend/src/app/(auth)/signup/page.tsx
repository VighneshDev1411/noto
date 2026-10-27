import type { Metadata } from "next";
import { AuthForm } from "@/components/auth/auth-form";
import { AuthShell } from "@/components/auth/auth-shell";
import { SignUpPanel } from "@/components/auth/auth-panels";

export const metadata: Metadata = {
  title: "Create your account — Noto",
};

export default function SignupPage() {
  return (
    <AuthShell panel={<SignUpPanel />}>
      <AuthForm initialMode="signup" />
    </AuthShell>
  );
}
