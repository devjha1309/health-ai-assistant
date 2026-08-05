"use client";

import { useCallback, useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2, Plus, Target, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { PageLoading } from "@/components/shared/loading-state";
import { ErrorState } from "@/components/shared/error-state";
import { goalsApi } from "@/lib/api/goals";
import { useAuthStore } from "@/stores/auth-store";
import type { Goal } from "@/types";
import { toast } from "sonner";

const goalSchema = z.object({
  title: z.string().min(1, "Title is required"),
  description: z.string().optional(),
  category: z.enum(["weight", "nutrition", "fitness", "hydration", "steps", "custom"]),
  target_value: z.coerce.number().min(1),
  unit: z.string().min(1, "Unit is required"),
  deadline: z.string().optional(),
});

type GoalForm = z.infer<typeof goalSchema>;

export default function GoalsPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [showForm, setShowForm] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    reset,
    formState: { errors },
  } = useForm<GoalForm>({
    resolver: zodResolver(goalSchema),
    defaultValues: { category: "fitness", unit: "kg" },
  });

  const fetchGoals = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const data = await goalsApi.list(accessToken);
      setGoals(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load goals");
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    fetchGoals();
  }, [fetchGoals]);

  const onSubmit = async (data: GoalForm) => {
    if (!accessToken) return;
    setSubmitting(true);
    try {
      await goalsApi.create(accessToken, data);
      toast.success("Goal created!");
      reset({ category: "fitness", unit: "kg" });
      setShowForm(false);
      fetchGoals();
    } catch {
      toast.error("Failed to create goal");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!accessToken) return;
    try {
      await goalsApi.delete(accessToken, id);
      toast.success("Goal deleted");
      fetchGoals();
    } catch {
      toast.error("Failed to delete goal");
    }
  };

  if (loading) return <PageLoading />;
  if (error) return <ErrorState message={error} onRetry={fetchGoals} />;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-title">Goals</h1>
          <p className="page-subtitle">
            Set and track your health objectives
          </p>
        </div>
        <Button variant="accent" onClick={() => setShowForm(!showForm)}>
          <Plus className="h-4 w-4" />
          New Goal
        </Button>
      </div>

      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle>Create a Goal</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="title">Title</Label>
                  <Input id="title" placeholder="Lose 5kg" {...register("title")} />
                  {errors.title && <p className="text-xs text-red-500">{errors.title.message}</p>}
                </div>
                <div className="space-y-2">
                  <Label>Category</Label>
                  <Select
                    defaultValue="fitness"
                    onValueChange={(v: string) =>
                      setValue("category", v as GoalForm["category"])
                    }
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="weight">Weight</SelectItem>
                      <SelectItem value="nutrition">Nutrition</SelectItem>
                      <SelectItem value="fitness">Fitness</SelectItem>
                      <SelectItem value="hydration">Hydration</SelectItem>
                      <SelectItem value="steps">Steps</SelectItem>
                      <SelectItem value="custom">Custom</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="space-y-2">
                  <Label htmlFor="target_value">Target</Label>
                  <Input id="target_value" type="number" {...register("target_value")} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="unit">Unit</Label>
                  <Input id="unit" placeholder="kg, days, cal..." {...register("unit")} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="deadline">Deadline</Label>
                  <Input id="deadline" type="date" {...register("deadline")} />
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="description">Description</Label>
                <Textarea id="description" {...register("description")} />
              </div>
              <div className="flex gap-2">
                <Button type="submit" disabled={submitting}>
                  {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  Create Goal
                </Button>
                <Button type="button" variant="ghost" onClick={() => setShowForm(false)}>
                  Cancel
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {goals.length === 0 ? (
        <div className="text-center py-16 text-charcoal/50">
          <Target className="h-12 w-12 mx-auto mb-3 opacity-30" />
          <p>No goals yet. Create your first goal!</p>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {goals.map((goal) => {
            const progress = Math.min(
              100,
              (goal.current_value / goal.target_value) * 100,
            );
            return (
              <Card key={goal.id}>
                <CardContent className="pt-6">
                  <div className="flex items-start justify-between mb-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="font-semibold text-forest">{goal.title}</h3>
                        <Badge variant="secondary">{goal.category}</Badge>
                      </div>
                      {goal.description && (
                        <p className="text-sm text-charcoal/50 mt-1">{goal.description}</p>
                      )}
                    </div>
                    <Button variant="ghost" size="icon" onClick={() => handleDelete(goal.id)}>
                      <Trash2 className="h-4 w-4 text-red-400" />
                    </Button>
                  </div>
                  <div className="flex items-center justify-between text-sm mb-2">
                    <span className="text-charcoal/60">
                      {goal.current_value} / {goal.target_value} {goal.unit}
                    </span>
                    <span className="font-semibold text-forest">{Math.round(progress)}%</span>
                  </div>
                  <Progress value={progress} />
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
