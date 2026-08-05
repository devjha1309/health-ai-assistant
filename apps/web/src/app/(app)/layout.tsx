"use client";

import { AuthGuard } from "@/components/auth/auth-guard";
import { SkipToContent } from "@/components/a11y/skip-to-content";
import { AgentModal } from "@/components/chat/agent-modal";
import { Header } from "@/components/layout/header";
import { MobileNav, Sidebar } from "@/components/layout/sidebar";

export default function AppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthGuard>
      <div className="min-h-screen mesh-bg geo-pattern">
        <SkipToContent />
        <Sidebar />
        <div className="lg:pl-64">
          <Header />
          <main
            id="main-content"
            tabIndex={-1}
            className="px-4 py-6 lg:px-8 pb-24 lg:pb-8 outline-none"
          >
            {children}
          </main>
        </div>
        <MobileNav />
        <AgentModal />
      </div>
    </AuthGuard>
  );
}
