"use client";

import { useCallback, useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Droplets,
  Footprints,
  Loader2,
  Plus,
  Scale,
} from "lucide-react";
import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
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
import { trackingApi } from "@/lib/api/tracking";
import { useAuthStore } from "@/stores/auth-store";
import type { TrackingSummary } from "@/types";
import { toast } from "sonner";
import { format } from "date-fns";

export default function TrackingPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [summary, setSummary] = useState<TrackingSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [waterAmount, setWaterAmount] = useState("250");
  const [stepsCount, setStepsCount] = useState("");
  const [weight, setWeight] = useState("");
  const [submitting, setSubmitting] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const data = await trackingApi.getSummary(accessToken);
      setSummary(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load tracking data");
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const logWater = async () => {
    if (!accessToken) return;
    setSubmitting("water");
    try {
      await trackingApi.logWater(accessToken, parseInt(waterAmount, 10));
      toast.success("Water logged!");
      fetchData();
    } catch {
      toast.error("Failed to log water");
    } finally {
      setSubmitting(null);
    }
  };

  const logSteps = async () => {
    if (!accessToken || !stepsCount) return;
    setSubmitting("steps");
    try {
      await trackingApi.logSteps(accessToken, parseInt(stepsCount, 10));
      toast.success("Steps logged!");
      setStepsCount("");
      fetchData();
    } catch {
      toast.error("Failed to log steps");
    } finally {
      setSubmitting(null);
    }
  };

  const logWeight = async () => {
    if (!accessToken || !weight) return;
    setSubmitting("weight");
    try {
      await trackingApi.logWeight(accessToken, parseFloat(weight));
      toast.success("Weight logged!");
      setWeight("");
      fetchData();
    } catch {
      toast.error("Failed to log weight");
    } finally {
      setSubmitting(null);
    }
  };

  if (loading) return <PageLoading />;
  if (error) return <ErrorState message={error} onRetry={fetchData} />;
  if (!summary) return <ErrorState onRetry={fetchData} />;

  const waterProgress = Math.min(
    100,
    (summary.water.today_ml / summary.water.goal_ml) * 100,
  );
  const stepsProgress = Math.min(
    100,
    (summary.steps.today_count / summary.steps.goal) * 100,
  );

  return (
    <div className="space-y-8">
      <div>
        <h1 className="page-title">Tracking</h1>
        <p className="page-subtitle">
          Monitor water, steps, and weight
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base flex items-center gap-2">
                  <Droplets className="h-5 w-5 text-blue-500" />
                  Water
                </CardTitle>
                <span className="text-sm font-semibold text-forest">
                  {(summary.water.today_ml / 1000).toFixed(1)}L /{" "}
                  {(summary.water.goal_ml / 1000).toFixed(1)}L
                </span>
              </div>
              <Progress value={waterProgress} className="mt-2" />
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex gap-2">
                {["250", "500", "750"].map((amt) => (
                  <Button
                    key={amt}
                    variant="outline"
                    size="sm"
                    onClick={() => setWaterAmount(amt)}
                    className={waterAmount === amt ? "border-forest bg-forest/5" : ""}
                  >
                    {amt}ml
                  </Button>
                ))}
              </div>
              <div className="flex gap-2">
                <Input
                  type="number"
                  value={waterAmount}
                  onChange={(e) => setWaterAmount(e.target.value)}
                  placeholder="ml"
                />
                <Button onClick={logWater} disabled={submitting === "water"}>
                  {submitting === "water" ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Plus className="h-4 w-4" />
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base flex items-center gap-2">
                  <Footprints className="h-5 w-5 text-forest" />
                  Steps
                </CardTitle>
                <span className="text-sm font-semibold text-forest">
                  {summary.steps.today_count.toLocaleString()} /{" "}
                  {summary.steps.goal.toLocaleString()}
                </span>
              </div>
              <Progress value={stepsProgress} className="mt-2" />
            </CardHeader>
            <CardContent>
              <div className="flex gap-2">
                <Input
                  type="number"
                  value={stepsCount}
                  onChange={(e) => setStepsCount(e.target.value)}
                  placeholder="Add steps"
                />
                <Button onClick={logSteps} disabled={submitting === "steps"}>
                  {submitting === "steps" ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Plus className="h-4 w-4" />
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Scale className="h-5 w-5 text-forest" />
                Weight
              </CardTitle>
              <CardDescription>
                Current: {summary.weight.current_kg} kg
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex gap-2">
                <Input
                  type="number"
                  step="0.1"
                  value={weight}
                  onChange={(e) => setWeight(e.target.value)}
                  placeholder="kg"
                />
                <Button onClick={logWeight} disabled={submitting === "weight"}>
                  {submitting === "weight" ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Plus className="h-4 w-4" />
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      {summary.weight.trend.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Weight Trend</CardTitle>
            <CardDescription>Your weight over time</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={summary.weight.trend}>
                <XAxis
                  dataKey="date"
                  tickFormatter={(d) => format(new Date(d), "MMM d")}
                  tick={{ fontSize: 12, fill: "#1a1f1c80" }}
                />
                <YAxis
                  domain={["dataMin - 1", "dataMax + 1"]}
                  tick={{ fontSize: 12, fill: "#1a1f1c80" }}
                />
                <Tooltip
                  contentStyle={{
                    borderRadius: "12px",
                    border: "1px solid #0B3D2E20",
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="value"
                  stroke="#0B3D2E"
                  strokeWidth={2}
                  dot={{ fill: "#C8F135", stroke: "#0B3D2E", strokeWidth: 2 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
