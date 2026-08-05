"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";
import {
  BarChart3,
  ChefHat,
  Crown,
  Dumbbell,
  FileText,
  LayoutDashboard,
  MessageCircle,
  Settings,
  Target,
  UtensilsCrossed,
  Activity,
} from "lucide-react";
import { cn, getBrandName } from "@/lib/utils";
import { useAuthStore } from "@/stores/auth-store";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/chat", label: "Coach Chat", icon: MessageCircle },
  { href: "/meals", label: "Meals", icon: UtensilsCrossed },
  { href: "/workouts", label: "Workouts", icon: Dumbbell },
  { href: "/diet", label: "Diet Plans", icon: ChefHat },
  { href: "/tracking", label: "Tracking", icon: Activity },
  { href: "/goals", label: "Goals", icon: Target },
  { href: "/reports", label: "Reports", icon: FileText },
  { href: "/subscription", label: "Premium", icon: Crown },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();
  const user = useAuthStore((s) => s.user);
  const brand = getBrandName();

  return (
    <aside
      className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-forest/10 bg-white/80 backdrop-blur-md"
      aria-label="Primary"
    >
      <div className="flex h-16 items-center gap-2 px-6 border-b border-forest/10">
        <div
          className="flex h-9 w-9 items-center justify-center rounded-xl bg-forest text-lime font-display font-bold text-lg"
          aria-hidden="true"
        >
          V
        </div>
        <span className="font-display text-xl font-bold text-forest">{brand}</span>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" aria-label="App">
        {navItems.map((item) => {
          const isActive = pathname === item.href || pathname.startsWith(`${item.href}/`);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={isActive ? "page" : undefined}
              className="block relative min-h-11"
            >
              {isActive && (
                <motion.div
                  layoutId="sidebar-active"
                  className="absolute inset-0 rounded-xl bg-forest"
                  transition={{ type: "spring", bounce: 0.2, duration: 0.5 }}
                  aria-hidden="true"
                />
              )}
              <span
                className={cn(
                  "relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors",
                  isActive ? "text-lime" : "text-charcoal/80 hover:text-forest hover:bg-forest/5",
                )}
              >
                <Icon className="h-5 w-5" aria-hidden="true" />
                {item.label}
              </span>
            </Link>
          );
        })}
      </nav>

      {user && (
        <div className="border-t border-forest/10 p-4">
          <div className="flex items-center gap-3">
            <Avatar>
              <AvatarImage src={user.avatar_url ?? undefined} alt="" />
              <AvatarFallback aria-hidden="true">
                {user.full_name
                  .split(" ")
                  .map((n) => n[0])
                  .join("")
                  .slice(0, 2)
                  .toUpperCase()}
              </AvatarFallback>
            </Avatar>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-forest truncate">{user.full_name}</p>
              <p className="text-xs text-muted truncate">{user.email}</p>
            </div>
            {user.is_premium && <Badge variant="accent">Pro</Badge>}
          </div>
        </div>
      )}
    </aside>
  );
}

export function MobileNav() {
  const pathname = usePathname();

  const mobileItems = [
    { href: "/dashboard", label: "Home", icon: LayoutDashboard },
    { href: "/meals", label: "Meals", icon: UtensilsCrossed },
    { href: "/chat", label: "Coach", icon: MessageCircle },
    { href: "/tracking", label: "Track", icon: BarChart3 },
    { href: "/settings", label: "More", icon: Settings },
  ];

  return (
    <nav
      className="lg:hidden fixed bottom-0 inset-x-0 z-40 border-t border-forest/10 bg-white/90 backdrop-blur-md"
      aria-label="Primary mobile"
    >
      <div className="flex items-center justify-around py-2">
        {mobileItems.map((item) => {
          const isActive = pathname === item.href;
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={isActive ? "page" : undefined}
              className={cn(
                "flex min-h-11 min-w-11 flex-col items-center justify-center gap-0.5 px-3 py-1.5 text-xs font-medium transition-colors",
                isActive ? "text-forest" : "text-muted",
              )}
            >
              <Icon
                className={cn("h-5 w-5", isActive && "text-forest")}
                aria-hidden="true"
              />
              {item.label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
