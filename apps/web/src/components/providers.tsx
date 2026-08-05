"use client";

import { Toaster } from "sonner";

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <>
      {children}
      <Toaster
        position="top-right"
        toastOptions={{
          classNames: {
            toast: "bg-white border border-forest/10 text-charcoal",
            success: "border-lime",
            error: "border-red-500",
          },
        }}
      />
    </>
  );
}
