"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  Droplets,
  Flame,
  Footprints,
  MessageCircle,
  Scale,
  UtensilsCrossed,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { PageLoading } from "@/components/shared/loading-state";
import { ErrorState } from "@/components/shared/error-state";
import { dashboardApi } from "@/lib/api/dashboard";
import { useAuthStore } from "@/stores/auth-store";
import { useChatStore } from "@/stores/chat-store";
import type { ChartDataPoint, DashboardSummary } from "@/types";
import { format } from "date-fns";

function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  progress,
  delay,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon: React.ElementType;
  progress?: number;
  delay: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.4 }}
    >
      <Card>
        <CardHeader className="flex flex-row items-center justify-between pb-2">
          <CardDescription>{title}</CardDescription>
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-lime/20">
            <Icon className="h-4 w-4 text-forest" />
          </div>
        </CardHeader>
        <CardContent>
          <p className="font-display text-2xl font-bold text-forest">{value}</p>
          <p className="text-xs text-charcoal/50 mt-1">{subtitle}</p>
          {progress !== undefined && (
            <Progress value={progress} className="mt-3" />
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}

export default function DashboardPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const user = useAuthStore((s) => s.user);
  const setModalOpen = useChatStore((s) => s.setModalOpen);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [calorieTrend, setCalorieTrend] = useState<ChartDataPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const [summaryData, trendData] = await Promise.all([
        dashboardApi.getSummary(accessToken),
        dashboardApi.getCalorieTrend(accessToken),
      ]);
      setSummary(summaryData);
      setCalorieTrend(trendData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  if (loading) return <PageLoading />;
  if (error) return <ErrorState message={error} onRetry={fetchData} />;
  if (!summary) return <ErrorState onRetry={fetchData} />;

  const calorieProgress = Math.min(
    100,
    (summary.calories.consumed / summary.calories.goal) * 100,
  );
  const waterProgress = Math.min(
    100,
    (summary.water.consumed_ml / summary.water.goal_ml) * 100,
  );
  const stepsProgress = Math.min(
    100,
    (summary.steps.count / summary.steps.goal) * 100,
  );

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-display text-xl sm:text-2xl lg:text-3xl font-bold text-forest">
          Good {new Date().getHours() < 12 ? "morning" : new Date().getHours() < 18 ? "afternoon" : "evening"},{" "}
          {user?.full_name?.split(" ")[0] ?? "there"}
        </h1>
        <p className="page-subtitle">{summary.today_summary}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Calories"
          value={`${summary.calories.consumed}`}
          subtitle={`${summary.calories.remaining} remaining of ${summary.calories.goal}`}
          icon={Flame}
          progress={calorieProgress}
          delay={0}
        />
        <StatCard
          title="Water"
          value={`${(summary.water.consumed_ml / 1000).toFixed(1)}L`}
          subtitle={`Goal: ${(summary.water.goal_ml / 1000).toFixed(1)}L`}
          icon={Droplets}
          progress={waterProgress}
          delay={0.1}
        />
        <StatCard
          title="Steps"
          value={summary.steps.count.toLocaleString()}
          subtitle={`Goal: ${summary.steps.goal.toLocaleString()}`}
          icon={Footprints}
          progress={stepsProgress}
          delay={0.2}
        />
        <StatCard
          title="Weight"
          value={`${summary.weight.current_kg} kg`}
          subtitle={`${summary.weight.change_kg > 0 ? "+" : ""}${summary.weight.change_kg} kg this week`}
          icon={Scale}
          delay={0.3}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Calorie Trend</CardTitle>
            <CardDescription>Last 7 days</CardDescription>
          </CardHeader>
          <CardContent>
            {calorieTrend.length > 0 ? (
              <ResponsiveContainer width="100%" height={280}>
                <AreaChart data={calorieTrend}>
                  <defs>
                    <linearGradient id="calorieGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#C8F135" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="#C8F135" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#0B3D2E10" />
                  <XAxis
                    dataKey="date"
                    tickFormatter={(d) => format(new Date(d), "MMM d")}
                    tick={{ fontSize: 12, fill: "#1a1f1c80" }}
                  />
                  <YAxis tick={{ fontSize: 12, fill: "#1a1f1c80" }} />
                  <Tooltip
                    contentStyle={{
                      borderRadius: "12px",
                      border: "1px solid #0B3D2E20",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="value"
                    stroke="#0B3D2E"
                    fill="url(#calorieGrad)"
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-sm text-charcoal/50 py-12 text-center">
                No calorie data yet. Start logging meals!
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
            <CardDescription>Jump right in</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Button
              variant="outline"
              className="w-full justify-between"
              onClick={() => setModalOpen(true)}
            >
              <span className="flex items-center gap-2">
                <MessageCircle className="h-4 w-4" />
                Ask Coach
              </span>
              <ArrowRight className="h-4 w-4" />
            </Button>
            <Button variant="outline" className="w-full justify-between" asChild>
              <Link href="/meals">
                <span className="flex items-center gap-2">
                  <UtensilsCrossed className="h-4 w-4" />
                  Log Meal
                </span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button variant="outline" className="w-full justify-between" asChild>
              <Link href="/tracking">
                <span className="flex items-center gap-2">
                  <Activity className="h-4 w-4" />
                  Track Activity
                </span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button variant="outline" className="w-full justify-between" asChild>
              <Link href="/workouts">
                <span className="flex items-center gap-2">
                  <Activity className="h-4 w-4" />
                  Log Workout
                </span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>

      {summary.streak_days > 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="rounded-2xl bg-forest px-6 py-4 text-off-white flex items-center justify-between"
        >
          <div>
            <p className="font-display text-lg font-bold">
              {summary.streak_days}-day streak!
            </p>
            <p className="text-off-white/70 text-sm">Keep up the great work</p>
          </div>
          <Flame className="h-8 w-8 text-lime" />
        </motion.div>
      )}
    </div>
  );
}
