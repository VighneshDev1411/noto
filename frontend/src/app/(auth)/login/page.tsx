import { AuthForm } from "@/components/auth/auth-form";
import { AuthShell } from "@/components/auth/auth-shell";
import { SignInPanel } from "@/components/auth/auth-panels";

export default function LoginPage() {
  return (
    <AuthShell panel={<SignInPanel />}>
      <AuthForm initialMode="login" />
    </AuthShell>
  );
}
