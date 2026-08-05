"use client";

import { useCallback, useEffect, useState } from "react";
import { ChefHat, Loader2, RefreshCw, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PageLoading } from "@/components/shared/loading-state";
import { ErrorState } from "@/components/shared/error-state";
import { dietApi } from "@/lib/api/diet";
import { useAuthStore } from "@/stores/auth-store";
import type { DietPlan } from "@/types";
import { toast } from "sonner";

export default function DietPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [plan, setPlan] = useState<DietPlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchPlan = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const data = await dietApi.getCurrentPlan(accessToken);
      setPlan(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load diet plan");
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    fetchPlan();
  }, [fetchPlan]);

  const handleGenerate = async () => {
    if (!accessToken) return;
    setGenerating(true);
    try {
      const newPlan = await dietApi.generatePlan(accessToken);
      setPlan(newPlan);
      toast.success("New diet plan generated!");
    } catch {
      toast.error("Failed to generate diet plan");
    } finally {
      setGenerating(false);
    }
  };

  if (loading) return <PageLoading />;
  if (error) return <ErrorState message={error} onRetry={fetchPlan} />;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-title">Diet Plans</h1>
          <p className="page-subtitle">
            Personalized meal plans powered by AI
          </p>
        </div>
        <Button variant="accent" onClick={handleGenerate} disabled={generating}>
          {generating ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <RefreshCw className="h-4 w-4" />
          )}
          {plan ? "Regenerate Plan" : "Generate Plan"}
        </Button>
      </div>

      {!plan ? (
        <Card>
          <CardContent className="flex flex-col items-center py-16">
            <ChefHat className="h-12 w-12 text-forest/30 mb-4" />
            <h3 className="font-display text-lg font-bold text-forest mb-2">
              No diet plan yet
            </h3>
            <p className="text-sm text-charcoal/60 text-center max-w-md mb-6">
              Generate a personalized diet plan based on your goals, preferences, and
              activity level.
            </p>
            <Button variant="accent" onClick={handleGenerate} disabled={generating}>
              {generating ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              Generate My Plan
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>{plan.name}</CardTitle>
                  <CardDescription>{plan.description}</CardDescription>
                </div>
                <Badge variant="accent">{plan.daily_calories} cal/day</Badge>
              </div>
            </CardHeader>
          </Card>

          <div className="grid gap-4 sm:grid-cols-2">
            {plan.meals.map((meal, i) => (
              <Card key={i}>
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base">{meal.name}</CardTitle>
                    <Badge variant="secondary">{meal.meal_type}</Badge>
                  </div>
                  <CardDescription>{meal.calories} calories</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="mb-3">
                    <p className="text-xs font-semibold text-forest mb-1">Ingredients</p>
                    <ul className="text-sm text-charcoal/60 space-y-0.5">
                      {meal.ingredients.map((ing, j) => (
                        <li key={j}>• {ing}</li>
                      ))}
                    </ul>
                  </div>
                  {meal.instructions && (
                    <div>
                      <p className="text-xs font-semibold text-forest mb-1">Instructions</p>
                      <p className="text-sm text-charcoal/60">{meal.instructions}</p>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
