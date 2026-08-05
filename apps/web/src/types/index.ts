export interface User {
  id: string;
  email: string;
  full_name: string;
  avatar_url?: string | null;
  is_premium: boolean;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
}

export interface DashboardSummary {
  calories: { consumed: number; goal: number; remaining: number };
  water: { consumed_ml: number; goal_ml: number };
  steps: { count: number; goal: number };
  weight: { current_kg: number; change_kg: number; trend: "up" | "down" | "stable" };
  today_summary: string;
  streak_days: number;
}

export interface ChartDataPoint {
  date: string;
  value: number;
  label?: string;
}

export interface Meal {
  id: string;
  name: string;
  meal_type: "breakfast" | "lunch" | "dinner" | "snack";
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  logged_at: string;
  notes?: string;
}

export interface MealCreateRequest {
  name: string;
  meal_type: Meal["meal_type"];
  calories: number;
  protein_g?: number;
  carbs_g?: number;
  fat_g?: number;
  notes?: string;
}

export interface BarcodeLookupResult {
  name: string;
  brand?: string;
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  serving_size?: string;
}

export interface MealRecognitionResult {
  name: string;
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  confidence: number;
  items?: string[];
}

export interface WaterLog {
  id: string;
  amount_ml: number;
  logged_at: string;
}

export interface StepLog {
  id: string;
  count: number;
  logged_at: string;
}

export interface WeightLog {
  id: string;
  weight_kg: number;
  logged_at: string;
}

export interface TrackingSummary {
  water: { today_ml: number; goal_ml: number; logs: WaterLog[] };
  steps: { today_count: number; goal: number; logs: StepLog[] };
  weight: { current_kg: number; logs: WeightLog[]; trend: ChartDataPoint[] };
}

export interface Workout {
  id: string;
  name: string;
  type: string;
  duration_minutes: number;
  calories_burned: number;
  completed_at: string;
  notes?: string;
}

export interface WorkoutRecommendation {
  id: string;
  name: string;
  type: string;
  duration_minutes: number;
  difficulty: "easy" | "moderate" | "hard";
  description: string;
}

export interface DietPlan {
  id: string;
  name: string;
  description: string;
  daily_calories: number;
  meals: DietMeal[];
  created_at: string;
}

export interface DietMeal {
  name: string;
  meal_type: Meal["meal_type"];
  calories: number;
  ingredients: string[];
  instructions?: string;
}

export interface Goal {
  id: string;
  title: string;
  description?: string;
  category: "weight" | "nutrition" | "fitness" | "hydration" | "steps" | "custom";
  target_value: number;
  current_value: number;
  unit: string;
  deadline?: string;
  status: "active" | "completed" | "paused";
}

export interface HealthReport {
  id: string;
  period: "daily" | "weekly";
  generated_at: string;
  summary: string;
  highlights: string[];
  metrics: Record<string, number>;
  recommendations: string[];
}

export interface SubscriptionPlan {
  id: string;
  name: string;
  price_monthly: number;
  price_yearly: number;
  features: string[];
  is_popular?: boolean;
}

export interface SubscriptionStatus {
  plan_id: string | null;
  plan_name: string;
  status: "active" | "inactive" | "trial" | "cancelled";
  current_period_end?: string;
  is_premium: boolean;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
  imagePreviewUrl?: string;
  created_at: string;
}

export interface ChatSource {
  id: string;
  title: string;
  url?: string;
  snippet?: string;
}

export interface ChatSession {
  id: string;
  title: string;
  messages: ChatMessage[];
  memory_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface ApiError {
  detail: string | { msg: string; type: string }[];
}
