"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore, useIsAuthenticated } from "@/stores/auth-store";
import { refreshAccessToken } from "@/lib/api/client";

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const isAuthenticated = useIsAuthenticated();
  const isHydrated = useAuthStore((s) => s.isHydrated);
  const accessToken = useAuthStore((s) => s.accessToken);
  const refreshToken = useAuthStore((s) => s.refreshToken);

  useEffect(() => {
    if (!isHydrated) return;

    let cancelled = false;

    async function ensureSession() {
      if (accessToken) return;
      if (!refreshToken) {
        router.replace("/login");
        return;
      }
      const token = await refreshAccessToken();
      if (!cancelled && !token) {
        router.replace("/login");
      }
    }

    void ensureSession();
    return () => {
      cancelled = true;
    };
  }, [isHydrated, accessToken, refreshToken, router]);

  useEffect(() => {
    if (isHydrated && !isAuthenticated && !refreshToken) {
      router.replace("/login");
    }
  }, [isHydrated, isAuthenticated, refreshToken, router]);

  if (!isHydrated) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-off-white">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-forest border-t-lime" />
      </div>
    );
  }

  if (!isAuthenticated && !refreshToken) return null;
  if (!isAuthenticated && refreshToken) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-off-white">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-forest border-t-lime" />
      </div>
    );
  }

  return <>{children}</>;
}
