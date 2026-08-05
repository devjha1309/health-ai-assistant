"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Crown, Loader2, Sparkles } from "lucide-react";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PageLoading } from "@/components/shared/loading-state";
import { ErrorState } from "@/components/shared/error-state";
import { subscriptionsApi } from "@/lib/api/subscriptions";
import { useAuthStore } from "@/stores/auth-store";
import type { SubscriptionPlan, SubscriptionStatus } from "@/types";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

export default function SubscriptionPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const setUser = useAuthStore((s) => s.setUser);
  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [status, setStatus] = useState<SubscriptionStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [subscribing, setSubscribing] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [billing, setBilling] = useState<"monthly" | "yearly">("monthly");

  const syncPremiumFlag = useCallback(
    (isPremium: boolean) => {
      const current = useAuthStore.getState().user;
      if (current) {
        setUser({ ...current, is_premium: isPremium });
      }
    },
    [setUser],
  );

  const fetchData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const [plansData, statusData] = await Promise.all([
        subscriptionsApi.getPlans(accessToken).catch(() => []),
        subscriptionsApi.getStatus(accessToken),
      ]);
      setPlans(plansData);
      setStatus(statusData);
      syncPremiumFlag(statusData.is_premium);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load subscription info");
    } finally {
      setLoading(false);
    }
  }, [accessToken, syncPremiumFlag]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleSubscribe = async (planId: string) => {
    if (!accessToken) return;
    setSubscribing(planId);
    try {
      const nextStatus = await subscriptionsApi.subscribe(accessToken, planId, billing);
      setStatus(nextStatus);
      syncPremiumFlag(nextStatus.is_premium);
      toast.success(
        nextStatus.is_premium
          ? "Premium activated!"
          : `${nextStatus.plan_name} plan activated`,
      );
    } catch {
      toast.error("Failed to start subscription");
    } finally {
      setSubscribing(null);
    }
  };

  const handleCancel = async () => {
    if (!accessToken) return;
    try {
      await subscriptionsApi.cancel(accessToken);
      toast.success("Subscription cancelled");
      fetchData();
    } catch {
      toast.error("Failed to cancel subscription");
    }
  };

  if (loading) return <PageLoading />;
  if (error) return <ErrorState message={error} onRetry={fetchData} />;

  return (
    <div className="space-y-8">
      <div className="text-center max-w-2xl mx-auto">
        <div className="flex items-center justify-center gap-2 mb-4">
          <Crown className="h-6 w-6 text-lime" />
          <h1 className="font-display text-xl sm:text-2xl lg:text-3xl font-bold text-forest">
            Upgrade to Premium
          </h1>
        </div>
        <p className="page-subtitle">
          Unlock advanced AI coaching, personalized diet plans, and detailed health analytics.
        </p>
      </div>

      {status?.is_premium && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-2xl bg-forest px-6 py-4 text-off-white flex items-center justify-between max-w-2xl mx-auto"
        >
          <div>
            <p className="font-display text-lg font-bold flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-lime" />
              {status.plan_name} — Active
            </p>
            {status.current_period_end && (
              <p className="text-off-white/70 text-sm">
                Renews on {new Date(status.current_period_end).toLocaleDateString()}
              </p>
            )}
          </div>
          <Button
            variant="outline"
            className="border-off-white/30 text-off-white hover:bg-off-white/10"
            onClick={handleCancel}
          >
            Cancel
          </Button>
        </motion.div>
      )}

      <div className="flex justify-center gap-2">
        <Button
          variant={billing === "monthly" ? "default" : "outline"}
          size="sm"
          onClick={() => setBilling("monthly")}
        >
          Monthly
        </Button>
        <Button
          variant={billing === "yearly" ? "default" : "outline"}
          size="sm"
          onClick={() => setBilling("yearly")}
        >
          Yearly
          <Badge variant="accent" className="ml-1">Save 20%</Badge>
        </Button>
      </div>

      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 max-w-5xl mx-auto">
        {plans.map((plan, i) => (
          <motion.div
            key={plan.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.1 }}
          >
            <Card
              className={cn(
                "relative h-full flex flex-col",
                plan.is_popular && "border-lime ring-2 ring-lime/30",
              )}
            >
              {plan.is_popular && (
                <Badge variant="accent" className="absolute -top-3 left-1/2 -translate-x-1/2">
                  Most Popular
                </Badge>
              )}
              <CardHeader>
                <CardTitle>{plan.name}</CardTitle>
                <CardDescription>
                  <span className="font-display text-2xl sm:text-3xl font-bold text-forest">
                    ${billing === "monthly" ? plan.price_monthly : plan.price_yearly}
                  </span>
                  <span className="text-charcoal/50">
                    /{billing === "monthly" ? "mo" : "yr"}
                  </span>
                </CardDescription>
              </CardHeader>
              <CardContent className="flex-1">
                <ul className="space-y-2">
                  {plan.features.map((feature, j) => (
                    <li key={j} className="flex items-start gap-2 text-sm text-charcoal/70">
                      <Check className="h-4 w-4 text-lime shrink-0 mt-0.5" />
                      {feature}
                    </li>
                  ))}
                </ul>
              </CardContent>
              <CardFooter>
                <Button
                  variant={plan.is_popular ? "accent" : "default"}
                  className="w-full"
                  onClick={() => handleSubscribe(plan.id)}
                  disabled={subscribing === plan.id || status?.plan_id === plan.id}
                >
                  {subscribing === plan.id ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : status?.plan_id === plan.id ? (
                    "Current Plan"
                  ) : (
                    "Subscribe"
                  )}
                </Button>
              </CardFooter>
            </Card>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
