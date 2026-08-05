"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { ArrowRight, Dumbbell, Heart, Sparkles, Utensils } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useIsAuthenticated } from "@/stores/auth-store";
import { getBrandName } from "@/lib/utils";
import { useEffect } from "react";

const features = [
  {
    icon: Sparkles,
    title: "AI Coach",
    description: "Personalized guidance powered by advanced AI with memory and citations.",
  },
  {
    icon: Utensils,
    title: "Smart Meals",
    description: "Log meals via voice, barcode, or photo recognition instantly.",
  },
  {
    icon: Dumbbell,
    title: "Fitness Plans",
    description: "Custom workouts and diet plans tailored to your goals.",
  },
  {
    icon: Heart,
    title: "Health Tracking",
    description: "Monitor calories, water, steps, and weight in one dashboard.",
  },
];

export default function LandingPage() {
  const router = useRouter();
  const isAuthenticated = useIsAuthenticated();
  const brand = getBrandName();

  useEffect(() => {
    if (isAuthenticated) {
      router.replace("/dashboard");
    }
  }, [isAuthenticated, router]);

  return (
    <div className="min-h-screen mesh-bg geo-pattern">
      <header className="flex items-center justify-between px-6 py-5 lg:px-12">
        <div className="flex items-center gap-2">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-forest text-lime font-display font-bold text-xl">
            V
          </div>
          <span className="font-display text-2xl font-bold text-forest">{brand}</span>
        </div>
        <div className="flex items-center gap-3">
          <Button variant="ghost" asChild>
            <Link href="/login">Sign in</Link>
          </Button>
          <Button variant="accent" asChild>
            <Link href="/register">Get Started</Link>
          </Button>
        </div>
      </header>

      <section className="relative overflow-hidden">
        <div className="hero-gradient absolute inset-0 mx-6 lg:mx-12 rounded-3xl" />
        <div className="relative px-6 py-24 lg:px-12 lg:py-32 lg:mx-12">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, ease: "easeOut" }}
            className="max-w-2xl"
          >
            <p className="text-lime font-semibold text-sm tracking-widest uppercase mb-4">
              AI-Powered Health Coaching
            </p>
            <h1 className="font-display text-3xl sm:text-5xl lg:text-7xl font-bold text-off-white leading-[1.1] mb-6">
              Train smarter.
              <br />
              <span className="text-lime">Live stronger.</span>
            </h1>
            <p className="text-off-white/80 text-base sm:text-lg lg:text-xl max-w-lg mb-8">
              {brand} is your all-in-one AI health coach — track meals, crush workouts,
              and hit your goals with personalized guidance.
            </p>
            <div className="flex flex-wrap gap-4">
              <Button variant="accent" size="lg" asChild>
                <Link href="/register">
                  Start Free
                  <ArrowRight className="h-5 w-5" />
                </Link>
              </Button>
              <Button
                variant="outline"
                size="lg"
                className="border-off-white/30 text-off-white hover:bg-off-white/10"
                asChild
              >
                <Link href="/login">Sign in</Link>
              </Button>
            </div>
          </motion.div>
        </div>
      </section>

      <section className="px-6 py-20 lg:px-12 lg:py-28">
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="text-center mb-14"
        >
          <h2 className="font-display text-2xl sm:text-3xl lg:text-4xl font-bold text-forest mb-4">
            Everything you need to thrive
          </h2>
          <p className="text-muted max-w-xl mx-auto text-sm sm:text-base">
            From meal logging to AI coaching, {brand} brings your entire health journey
            into one premium experience.
          </p>
        </motion.div>

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4 max-w-6xl mx-auto">
          {features.map((feature, i) => (
            <motion.div
              key={feature.title}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1, duration: 0.5 }}
              className="rounded-2xl border border-forest/10 bg-white p-6 hover:shadow-lg transition-shadow"
            >
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-lime/20 mb-4">
                <feature.icon className="h-6 w-6 text-forest" />
              </div>
              <h3 className="font-display text-lg font-bold text-forest mb-2">
                {feature.title}
              </h3>
              <p className="text-sm text-charcoal/60">{feature.description}</p>
            </motion.div>
          ))}
        </div>
      </section>

      <footer className="border-t border-forest/10 px-6 py-8 lg:px-12 text-center text-sm text-charcoal/50">
        &copy; {new Date().getFullYear()} {brand}. All rights reserved.
      </footer>
    </div>
  );
}
