"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, usePathname } from "next/navigation";
import {
  Activity,
  Bell,
  ChefHat,
  Crown,
  Dumbbell,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageCircle,
  Settings,
  Sparkles,
  Target,
  UtensilsCrossed,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { useAuthStore } from "@/stores/auth-store";
import { useChatStore } from "@/stores/chat-store";
import { authApi } from "@/lib/api/auth";
import { notificationsApi, type AppNotification } from "@/lib/api/notifications";
import { cn, getBrandName } from "@/lib/utils";
import { toast } from "sonner";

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

interface HeaderProps {
  title?: string;
}

export function Header({ title }: HeaderProps) {
  const router = useRouter();
  const pathname = usePathname();
  const user = useAuthStore((s) => s.user);
  const accessToken = useAuthStore((s) => s.accessToken);
  const logout = useAuthStore((s) => s.logout);
  const setModalOpen = useChatStore((s) => s.setModalOpen);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const brand = getBrandName();
  const unreadCount = notifications.filter((item) => !item.is_read).length;

  const loadNotifications = useCallback(async () => {
    if (!accessToken) return;
    try {
      const items = await notificationsApi.list(accessToken);
      setNotifications(items);
    } catch {
      // Non-blocking: keep header usable if notifications fail.
    }
  }, [accessToken]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const handleLogout = async () => {
    try {
      if (accessToken) {
        await authApi.logout(accessToken);
      }
    } catch {
      // proceed with local logout even if API fails
    }
    logout();
    toast.success("Signed out successfully");
    router.push("/login");
  };

  const handleOpenNotification = async (item: AppNotification) => {
    if (!accessToken) return;
    if (!item.is_read) {
      try {
        await notificationsApi.markRead(accessToken, item.id);
        setNotifications((prev) =>
          prev.map((n) => (n.id === item.id ? { ...n, is_read: true } : n)),
        );
      } catch {
        // ignore mark-read failures
      }
    }
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center gap-4 border-b border-forest/10 bg-off-white/80 backdrop-blur-md px-4 lg:px-8">
      <Sheet open={sheetOpen} onOpenChange={setSheetOpen}>
        <SheetTrigger asChild>
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            aria-label="Open navigation menu"
          >
            <Menu className="h-5 w-5" aria-hidden="true" />
          </Button>
        </SheetTrigger>
        <SheetContent side="left" className="w-72 p-0" aria-label="Navigation menu">
          <div className="flex h-16 items-center gap-2 px-6 border-b border-forest/10">
            <div
              className="flex h-9 w-9 items-center justify-center rounded-xl bg-forest text-lime font-display font-bold text-lg"
              aria-hidden="true"
            >
              V
            </div>
            <span className="font-display text-xl font-bold text-forest">{brand}</span>
          </div>
          <nav className="p-3 space-y-1" aria-label="App">
            {navItems.map((item) => {
              const isActive = pathname === item.href;
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setSheetOpen(false)}
                  aria-current={isActive ? "page" : undefined}
                  className={cn(
                    "flex min-h-11 items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-forest text-lime"
                      : "text-charcoal/80 hover:bg-forest/5",
                  )}
                >
                  <Icon className="h-5 w-5" aria-hidden="true" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </SheetContent>
      </Sheet>

      <div className="flex-1">
        {title && (
          <h1 className="font-display text-xl font-bold text-forest">{title}</h1>
        )}
      </div>

      <Button
        variant="accent"
        size="sm"
        className="hidden sm:flex"
        onClick={() => setModalOpen(true)}
      >
        <Sparkles className="h-4 w-4" aria-hidden="true" />
        Ask Coach
      </Button>

      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="ghost" size="icon" aria-label="Notifications" className="relative">
            <Bell className="h-5 w-5 text-muted" aria-hidden="true" />
            {unreadCount > 0 && (
              <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-lime" aria-hidden="true" />
            )}
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-80">
          {notifications.length === 0 ? (
            <div className="px-3 py-4 text-sm text-muted">No notifications yet</div>
          ) : (
            notifications.slice(0, 8).map((item) => (
              <DropdownMenuItem
                key={item.id}
                className="flex flex-col items-start gap-1 whitespace-normal"
                onClick={() => handleOpenNotification(item)}
              >
                <span className={cn("text-sm font-medium", !item.is_read && "text-forest")}>
                  {item.title}
                </span>
                {item.body && <span className="text-xs text-muted">{item.body}</span>}
              </DropdownMenuItem>
            ))
          )}
        </DropdownMenuContent>
      </DropdownMenu>

      {user && (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <button
              type="button"
              className="rounded-full focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--focus-ring)] focus-visible:ring-offset-2"
              aria-label={`Account menu for ${user.full_name}`}
            >
              <Avatar className="h-9 w-9">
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
            </button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-48">
            <DropdownMenuItem asChild>
              <Link href="/settings">Settings</Link>
            </DropdownMenuItem>
            <DropdownMenuItem asChild>
              <Link href="/subscription">Subscription</Link>
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={handleLogout} className="text-red-700">
              <LogOut className="h-4 w-4 mr-2" aria-hidden="true" />
              Sign out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      )}
    </header>
  );
}
