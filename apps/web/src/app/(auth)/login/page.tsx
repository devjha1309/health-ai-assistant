"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { authApi } from "@/lib/api/auth";
import { useAuthStore } from "@/stores/auth-store";
import { getBrandName } from "@/lib/utils";
import { toast } from "sonner";
import { ApiClientError } from "@/lib/api/client";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type LoginForm = z.infer<typeof loginSchema>;

const DEMO_EMAIL = "demo@vitacoach.app";
const DEMO_PASSWORD = "VitaCoachDemo123!";

export default function LoginPage() {
  const router = useRouter();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [loading, setLoading] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const brand = getBrandName();

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: DEMO_EMAIL,
      password: DEMO_PASSWORD,
    },
  });

  const onSubmit = async (data: LoginForm) => {
    setLoading(true);
    setFormError(null);
    try {
      const tokens = await authApi.login(data);
      const user = await authApi.me(tokens.access_token);
      let isPremium = user.is_premium;
      try {
        const { subscriptionsApi } = await import("@/lib/api/subscriptions");
        const status = await subscriptionsApi.getStatus(tokens.access_token);
        isPremium = status.is_premium;
      } catch {
        // Premium badge is optional; login should still succeed.
      }
      setAuth({ ...user, is_premium: isPremium }, tokens.access_token, tokens.refresh_token);
      toast.success("Welcome back!");
      router.replace("/dashboard");
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : error instanceof TypeError
            ? "Cannot reach the API. Check that the backend is running."
            : "Login failed. Please try again.";
      setFormError(message);
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="w-full shadow-md">
      <CardHeader className="text-center space-y-2">
        <div
          className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-forest text-lime font-display font-bold text-xl"
          aria-hidden="true"
        >
          V
        </div>
        <CardTitle className="text-2xl">Welcome back</CardTitle>
        <CardDescription className="text-muted">
          Sign in to your {brand} account
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="mb-5 rounded-xl border border-forest/15 bg-lime/15 px-4 py-3 text-left text-sm text-charcoal">
          <p className="font-semibold text-forest">Demo account</p>
          <p className="mt-1 break-all text-muted">
            {DEMO_EMAIL}
            <br />
            {DEMO_PASSWORD}
          </p>
          <button
            type="button"
            className="mt-2 min-h-11 font-semibold text-forest underline underline-offset-2"
            onClick={() => {
              setValue("email", DEMO_EMAIL, { shouldValidate: true });
              setValue("password", DEMO_PASSWORD, { shouldValidate: true });
              setFormError(null);
            }}
          >
            Fill demo credentials
          </button>
        </div>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
          {formError && (
            <div
              className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800"
              role="alert"
            >
              {formError}
            </div>
          )}
          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              placeholder="you@example.com"
              autoComplete="email"
              aria-invalid={errors.email ? true : undefined}
              aria-describedby={errors.email ? "email-error" : undefined}
              {...register("email")}
            />
            {errors.email && (
              <p id="email-error" className="text-xs text-red-700" role="alert">
                {errors.email.message}
              </p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              placeholder="••••••••"
              autoComplete="current-password"
              aria-invalid={errors.password ? true : undefined}
              aria-describedby={errors.password ? "password-error" : undefined}
              {...register("password")}
            />
            {errors.password && (
              <p id="password-error" className="text-xs text-red-700" role="alert">
                {errors.password.message}
              </p>
            )}
          </div>
          <Button type="submit" className="w-full" disabled={loading} aria-busy={loading}>
            {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
            Sign in
          </Button>
        </form>
      </CardContent>
      <CardFooter className="justify-center border-t border-forest/10 pt-4">
        <p className="text-sm text-muted">
          Don&apos;t have an account?{" "}
          <Link href="/register" className="font-semibold text-forest hover:underline">
            Sign up
          </Link>
        </p>
      </CardFooter>
    </Card>
  );
}
