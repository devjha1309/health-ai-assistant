import { SkipToContent } from "@/components/a11y/skip-to-content";

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen mesh-bg geo-pattern flex items-center justify-center p-4 sm:p-6">
      <SkipToContent />
      <main
        id="main-content"
        tabIndex={-1}
        className="outline-none w-full max-w-md mx-auto"
      >
        {children}
      </main>
    </div>
  );
}
