import { AuthForm } from "@/components/auth/auth-form";

export default function LoginPage() {
  return (
    <section className="flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-16">
      <div className="w-full max-w-sm">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold tracking-tight text-slate-100">Welcome back</h1>
          <p className="mt-1 text-sm text-slate-500">
            Sign in to your dashboard or continue as a guest.
          </p>
        </div>
        <AuthForm />
      </div>
    </section>
  );
}
