"use client";

import { useCallback, useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Clock, Dumbbell, Flame, Loader2, Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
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
import { workoutsApi } from "@/lib/api/workouts";
import { useAuthStore } from "@/stores/auth-store";
import type { Workout, WorkoutRecommendation } from "@/types";
import { toast } from "sonner";
import { format } from "date-fns";

const workoutSchema = z.object({
  name: z.string().min(1, "Name is required"),
  type: z.string().min(1, "Type is required"),
  duration_minutes: z.coerce.number().min(1),
  calories_burned: z.coerce.number().min(0),
  notes: z.string().optional(),
});

type WorkoutForm = z.infer<typeof workoutSchema>;

export default function WorkoutsPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [workouts, setWorkouts] = useState<Workout[]>([]);
  const [recommendations, setRecommendations] = useState<WorkoutRecommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    setValue,
    formState: { errors },
  } = useForm<WorkoutForm>({
    resolver: zodResolver(workoutSchema),
    defaultValues: { duration_minutes: 30, calories_burned: 0 },
  });

  const fetchData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const workoutData = await workoutsApi.list(accessToken);
      setWorkouts(workoutData);
      try {
        const recData = await workoutsApi.recommendations(accessToken);
        setRecommendations(recData);
      } catch {
        setRecommendations([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load workouts");
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const onSubmit = async (data: WorkoutForm) => {
    if (!accessToken) return;
    setSubmitting(true);
    try {
      await workoutsApi.log(accessToken, data);
      toast.success("Workout logged!");
      reset({ duration_minutes: 30, calories_burned: 0 });
      fetchData();
    } catch {
      toast.error("Failed to log workout");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!accessToken) return;
    try {
      await workoutsApi.delete(accessToken, id);
      toast.success("Workout deleted");
      fetchData();
    } catch {
      toast.error("Failed to delete workout");
    }
  };

  const applyRecommendation = (rec: WorkoutRecommendation) => {
    setValue("name", rec.name);
    setValue("type", rec.type);
    setValue("duration_minutes", rec.duration_minutes);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  if (loading) return <PageLoading />;
  if (error) return <ErrorState message={error} onRetry={fetchData} />;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="page-title">Workouts</h1>
        <p className="page-subtitle">
          Log workouts and get AI-powered recommendations
        </p>
      </div>

      {recommendations.length > 0 && (
        <div>
          <h2 className="font-display text-lg font-bold text-forest mb-4">
            Recommended for You
          </h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {recommendations.map((rec) => (
              <Card
                key={rec.id}
                className="cursor-pointer hover:shadow-md transition-shadow"
                onClick={() => applyRecommendation(rec)}
              >
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base">{rec.name}</CardTitle>
                    <Badge variant="accent">{rec.difficulty}</Badge>
                  </div>
                  <CardDescription>{rec.type}</CardDescription>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-charcoal/60 mb-3">{rec.description}</p>
                  <div className="flex items-center gap-4 text-xs text-charcoal/50">
                    <span className="flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5" />
                      {rec.duration_minutes} min
                    </span>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Log a Workout</CardTitle>
          <CardDescription>Record your exercise session</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="name">Workout name</Label>
                <Input id="name" placeholder="Morning run" {...register("name")} />
                {errors.name && <p className="text-xs text-red-500">{errors.name.message}</p>}
              </div>
              <div className="space-y-2">
                <Label htmlFor="type">Type</Label>
                <Input id="type" placeholder="Cardio, Strength, Yoga..." {...register("type")} />
                {errors.type && <p className="text-xs text-red-500">{errors.type.message}</p>}
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="duration_minutes">Duration (minutes)</Label>
                <Input id="duration_minutes" type="number" {...register("duration_minutes")} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="calories_burned">Calories burned</Label>
                <Input id="calories_burned" type="number" {...register("calories_burned")} />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="notes">Notes</Label>
              <Textarea id="notes" placeholder="How did it feel?" {...register("notes")} />
            </div>
            <Button type="submit" disabled={submitting}>
              {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
              Log Workout
            </Button>
          </form>
        </CardContent>
      </Card>

      <div>
        <h2 className="font-display text-lg font-bold text-forest mb-4">Recent Workouts</h2>
        {workouts.length === 0 ? (
          <div className="text-center py-12 text-charcoal/50">
            <Dumbbell className="h-10 w-10 mx-auto mb-3 opacity-30" />
            <p>No workouts logged yet</p>
          </div>
        ) : (
          <div className="space-y-3">
            {workouts.map((workout) => (
              <Card key={workout.id}>
                <CardContent className="flex items-center justify-between py-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-semibold text-forest">{workout.name}</p>
                      <Badge variant="secondary">{workout.type}</Badge>
                    </div>
                    <div className="flex items-center gap-4 text-sm text-charcoal/50 mt-1">
                      <span className="flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5" />
                        {workout.duration_minutes} min
                      </span>
                      <span className="flex items-center gap-1">
                        <Flame className="h-3.5 w-3.5" />
                        {workout.calories_burned} cal
                      </span>
                      <span>{format(new Date(workout.completed_at), "MMM d, h:mm a")}</span>
                    </div>
                  </div>
                  <Button variant="ghost" size="icon" onClick={() => handleDelete(workout.id)}>
                    <Trash2 className="h-4 w-4 text-red-400" />
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
