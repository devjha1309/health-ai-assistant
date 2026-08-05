"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import {
  Barcode,
  Camera,
  Loader2,
  Mic,
  MicOff,
  Plus,
  ScanLine,
  Trash2,
  UtensilsCrossed,
} from "lucide-react";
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { PageLoading } from "@/components/shared/loading-state";
import { ErrorState } from "@/components/shared/error-state";
import { mealsApi } from "@/lib/api/meals";
import { useAuthStore } from "@/stores/auth-store";
import type { Meal, MealCreateRequest } from "@/types";
import { toast } from "sonner";
import { format } from "date-fns";

const mealSchema = z.object({
  name: z.string().min(1, "Name is required"),
  meal_type: z.enum(["breakfast", "lunch", "dinner", "snack"]),
  calories: z.coerce.number().min(0),
  protein_g: z.coerce.number().min(0).optional(),
  carbs_g: z.coerce.number().min(0).optional(),
  fat_g: z.coerce.number().min(0).optional(),
  notes: z.string().optional(),
});

type MealForm = z.infer<typeof mealSchema>;

export default function MealsPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [meals, setMeals] = useState<Meal[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [barcode, setBarcode] = useState("");
  const [barcodeLoading, setBarcodeLoading] = useState(false);
  const [description, setDescription] = useState("");
  const [recognizeLoading, setRecognizeLoading] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [voiceLoading, setVoiceLoading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const {
    register,
    handleSubmit,
    setValue,
    reset,
    formState: { errors },
  } = useForm<MealForm>({
    resolver: zodResolver(mealSchema),
    defaultValues: { meal_type: "lunch", calories: 0 },
  });

  const fetchMeals = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const data = await mealsApi.list(accessToken);
      setMeals(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load meals");
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    fetchMeals();
  }, [fetchMeals]);

  const onSubmit = async (data: MealForm) => {
    if (!accessToken) return;
    setSubmitting(true);
    try {
      await mealsApi.create(accessToken, data as MealCreateRequest);
      toast.success("Meal logged!");
      reset({ meal_type: "lunch", calories: 0 });
      fetchMeals();
    } catch {
      toast.error("Failed to log meal");
    } finally {
      setSubmitting(false);
    }
  };

  const handleBarcodeLookup = async () => {
    if (!accessToken || !barcode.trim()) return;
    setBarcodeLoading(true);
    try {
      const result = await mealsApi.lookupBarcode(accessToken, barcode.trim());
      setValue("name", result.name);
      setValue("calories", result.calories);
      setValue("protein_g", result.protein_g);
      setValue("carbs_g", result.carbs_g);
      setValue("fat_g", result.fat_g);
      toast.success(`Found: ${result.name}`);
    } catch {
      toast.error("Barcode not found");
    } finally {
      setBarcodeLoading(false);
    }
  };

  const handleRecognize = async () => {
    if (!accessToken || !description.trim()) return;
    setRecognizeLoading(true);
    try {
      const result = await mealsApi.recognizeFromDescription(
        accessToken,
        description.trim(),
      );
      setValue("name", result.name);
      setValue("calories", result.calories);
      setValue("protein_g", result.protein_g);
      setValue("carbs_g", result.carbs_g);
      setValue("fat_g", result.fat_g);
      toast.success(`Recognized: ${result.name} (${Math.round(result.confidence * 100)}% confidence)`);
    } catch (err) {
      const message =
        err instanceof Error && err.message ? err.message : "Recognition failed";
      toast.error(message);
    } finally {
      setRecognizeLoading(false);
    }
  };

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !accessToken) return;
    setRecognizeLoading(true);
    try {
      const result = await mealsApi.recognizeFromImage(accessToken, file);
      setValue("name", result.name);
      setValue("calories", result.calories);
      setValue("protein_g", result.protein_g);
      setValue("carbs_g", result.carbs_g);
      setValue("fat_g", result.fat_g);
      toast.success(`Recognized: ${result.name}`);
    } catch (err) {
      const message =
        err instanceof Error && err.message
          ? err.message
          : "Image recognition failed";
      toast.error(message);
    } finally {
      setRecognizeLoading(false);
      e.target.value = "";
    }
  };

  const startVoiceRecording = async () => {
    if (!accessToken) return;
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      toast.error("Speech recognition is not supported in this browser");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.continuous = false;
    setIsListening(true);

    recognition.onresult = async (event: SpeechRecognitionEvent) => {
      const transcript = Array.from(event.results)
        .map((result) => result[0]?.transcript ?? "")
        .join(" ")
        .trim();
      setIsListening(false);
      if (!transcript) {
        toast.error("No speech detected");
        return;
      }
      setVoiceLoading(true);
      try {
        const result = await mealsApi.voiceLog(accessToken, transcript);
        setValue("name", result.name);
        setValue("meal_type", result.meal_type);
        setValue("calories", result.calories);
        if (result.protein_g) setValue("protein_g", result.protein_g);
        if (result.carbs_g) setValue("carbs_g", result.carbs_g);
        if (result.fat_g) setValue("fat_g", result.fat_g);
        toast.success("Voice meal parsed!");
      } catch {
        toast.error("Voice parsing failed");
      } finally {
        setVoiceLoading(false);
      }
    };

    recognition.onerror = () => {
      setIsListening(false);
      toast.error("Voice recognition failed");
    };

    recognition.onend = () => setIsListening(false);
    recognition.start();
  };

  const stopVoiceRecording = () => {
    setIsListening(false);
  };

  const handleDelete = async (id: string) => {
    if (!accessToken) return;
    try {
      await mealsApi.delete(accessToken, id);
      toast.success("Meal deleted");
      fetchMeals();
    } catch {
      toast.error("Failed to delete meal");
    }
  };

  if (loading) return <PageLoading />;
  if (error) return <ErrorState message={error} onRetry={fetchMeals} />;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="page-title">Meals</h1>
        <p className="page-subtitle">
          Log meals manually, by barcode, voice, or AI recognition
        </p>
      </div>

      <Tabs defaultValue="manual" className="space-y-6">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="manual">Manual</TabsTrigger>
          <TabsTrigger value="barcode">Barcode</TabsTrigger>
          <TabsTrigger value="voice">Voice</TabsTrigger>
          <TabsTrigger value="recognize">AI Recognize</TabsTrigger>
        </TabsList>

        <TabsContent value="manual">
          <Card>
            <CardHeader>
              <CardTitle>Log a Meal</CardTitle>
              <CardDescription>Enter meal details manually</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor="name">Meal name</Label>
                    <Input id="name" placeholder="Grilled chicken salad" {...register("name")} />
                    {errors.name && <p className="text-xs text-red-500">{errors.name.message}</p>}
                  </div>
                  <div className="space-y-2">
                    <Label>Meal type</Label>
                    <Select
                      defaultValue="lunch"
                      onValueChange={(v: string) =>
                        setValue("meal_type", v as MealForm["meal_type"])
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="breakfast">Breakfast</SelectItem>
                        <SelectItem value="lunch">Lunch</SelectItem>
                        <SelectItem value="dinner">Dinner</SelectItem>
                        <SelectItem value="snack">Snack</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <div className="grid gap-4 sm:grid-cols-4">
                  <div className="space-y-2">
                    <Label htmlFor="calories">Calories</Label>
                    <Input id="calories" type="number" {...register("calories")} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="protein_g">Protein (g)</Label>
                    <Input id="protein_g" type="number" {...register("protein_g")} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="carbs_g">Carbs (g)</Label>
                    <Input id="carbs_g" type="number" {...register("carbs_g")} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="fat_g">Fat (g)</Label>
                    <Input id="fat_g" type="number" {...register("fat_g")} />
                  </div>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="notes">Notes</Label>
                  <Textarea id="notes" placeholder="Optional notes..." {...register("notes")} />
                </div>
                <Button type="submit" disabled={submitting}>
                  {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
                  Log Meal
                </Button>
              </form>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="barcode">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Barcode className="h-5 w-5" />
                Barcode Scanner
              </CardTitle>
              <CardDescription>
                Scan a barcode or enter it manually to look up nutrition info
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="rounded-2xl border-2 border-dashed border-forest/20 bg-forest/5 p-8 text-center">
                <ScanLine className="h-12 w-12 text-forest/30 mx-auto mb-3" />
                <p className="text-sm text-charcoal/60 mb-4">
                  Point your camera at a barcode or enter the code below
                </p>
                <input
                  type="file"
                  accept="image/*"
                  capture="environment"
                  className="hidden"
                  id="barcode-camera"
                  onChange={() => toast.info("Camera capture sent for processing")}
                />
                <Button variant="outline" asChild>
                  <label htmlFor="barcode-camera" className="cursor-pointer">
                    <Camera className="h-4 w-4" />
                    Open Camera
                  </label>
                </Button>
              </div>
              <div className="flex gap-2">
                <Input
                  placeholder="Enter barcode number"
                  value={barcode}
                  onChange={(e) => setBarcode(e.target.value)}
                />
                <Button onClick={handleBarcodeLookup} disabled={barcodeLoading}>
                  {barcodeLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Lookup"}
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="voice">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Mic className="h-5 w-5" />
                Voice Meal Logging
              </CardTitle>
              <CardDescription>
                Describe your meal and we&apos;ll parse the nutrition info
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col items-center py-8">
              <button
                onClick={isListening ? stopVoiceRecording : startVoiceRecording}
                disabled={voiceLoading}
                className={`flex h-24 w-24 items-center justify-center rounded-full transition-all ${
                  isListening
                    ? "bg-red-500 text-white animate-pulse"
                    : "bg-forest text-lime hover:scale-105"
                }`}
              >
                {voiceLoading ? (
                  <Loader2 className="h-8 w-8 animate-spin" />
                ) : isListening ? (
                  <MicOff className="h-8 w-8" />
                ) : (
                  <Mic className="h-8 w-8" />
                )}
              </button>
              <p className="text-sm text-charcoal/60 mt-4">
                {isListening
                  ? "Listening... tap to stop"
                  : voiceLoading
                    ? "Processing your meal..."
                    : "Tap to start recording"}
              </p>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="recognize">
          <Card>
            <CardHeader>
              <CardTitle>AI Meal Recognition</CardTitle>
              <CardDescription>
                Describe your meal or upload a photo for AI-powered recognition
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label>Describe your meal</Label>
                <Textarea
                  placeholder="Two eggs, toast with avocado, and a black coffee..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
                <Button onClick={handleRecognize} disabled={recognizeLoading}>
                  {recognizeLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Recognize"}
                </Button>
              </div>
              <div className="relative">
                <div className="absolute inset-0 flex items-center">
                  <span className="w-full border-t border-forest/10" />
                </div>
                <div className="relative flex justify-center text-xs">
                  <span className="bg-white px-3 text-charcoal/50">or upload a photo</span>
                </div>
              </div>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={handleImageUpload}
              />
              <Button
                variant="outline"
                className="w-full"
                onClick={() => fileInputRef.current?.click()}
                disabled={recognizeLoading}
              >
                <Camera className="h-4 w-4" />
                Upload Meal Photo
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      <div>
        <h2 className="font-display text-lg font-bold text-forest mb-4">Today&apos;s Meals</h2>
        {meals.length === 0 ? (
          <div className="text-center py-12 text-charcoal/50">
            <UtensilsCrossed className="h-10 w-10 mx-auto mb-3 opacity-30" />
            <p>No meals logged yet today</p>
          </div>
        ) : (
          <div className="space-y-3">
            {meals.map((meal) => (
              <Card key={meal.id}>
                <CardContent className="flex items-center justify-between py-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-semibold text-forest">{meal.name}</p>
                      <Badge variant="secondary">{meal.meal_type}</Badge>
                    </div>
                    <p className="text-sm text-charcoal/50 mt-0.5">
                      {meal.calories} cal · P {meal.protein_g}g · C {meal.carbs_g}g · F {meal.fat_g}g
                    </p>
                    <p className="text-xs text-charcoal/40 mt-0.5">
                      {format(new Date(meal.logged_at), "h:mm a")}
                    </p>
                  </div>
                  <Button variant="ghost" size="icon" onClick={() => handleDelete(meal.id)}>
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
