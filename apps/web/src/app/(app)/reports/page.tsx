"use client";

import { useCallback, useEffect, useState } from "react";
import { FileText, Loader2, RefreshCw, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { PageLoading } from "@/components/shared/loading-state";
import { ErrorState } from "@/components/shared/error-state";
import { reportsApi } from "@/lib/api/reports";
import { useAuthStore } from "@/stores/auth-store";
import type { HealthReport } from "@/types";
import { toast } from "sonner";
import { format } from "date-fns";

function ReportCard({ report }: { report: HealthReport }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-base capitalize">
            {report.period} Report
          </CardTitle>
          <Badge variant="secondary">
            {format(new Date(report.generated_at), "MMM d, yyyy")}
          </Badge>
        </div>
        <CardDescription>{report.summary}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {report.highlights.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-forest mb-2">Highlights</p>
            <ul className="space-y-1">
              {report.highlights.map((h, i) => (
                <li key={i} className="text-sm text-charcoal/70 flex items-start gap-2">
                  <Sparkles className="h-3.5 w-3.5 text-lime mt-0.5 shrink-0" />
                  {h}
                </li>
              ))}
            </ul>
          </div>
        )}

        {Object.keys(report.metrics).length > 0 && (
          <div>
            <p className="text-xs font-semibold text-forest mb-2">Metrics</p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {Object.entries(report.metrics).map(([key, value]) => (
                <div
                  key={key}
                  className="rounded-xl bg-forest/5 px-3 py-2 text-center"
                >
                  <p className="text-lg font-bold text-forest">{value}</p>
                  <p className="text-xs text-charcoal/50 capitalize">
                    {key.replace(/_/g, " ")}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        {report.recommendations.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-forest mb-2">Recommendations</p>
            <ul className="space-y-1">
              {report.recommendations.map((r, i) => (
                <li key={i} className="text-sm text-charcoal/70">
                  • {r}
                </li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export default function ReportsPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [reports, setReports] = useState<HealthReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [period, setPeriod] = useState<"daily" | "weekly">("daily");

  const fetchReports = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const data = await reportsApi.list(accessToken, period);
      setReports(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reports");
    } finally {
      setLoading(false);
    }
  }, [accessToken, period]);

  useEffect(() => {
    fetchReports();
  }, [fetchReports]);

  const handleGenerate = async () => {
    if (!accessToken) return;
    setGenerating(true);
    try {
      const report = await reportsApi.generate(accessToken, period);
      setReports((prev) => [report, ...prev]);
      toast.success(`${period} report generated!`);
    } catch {
      toast.error("Failed to generate report");
    } finally {
      setGenerating(false);
    }
  };

  if (loading) return <PageLoading />;
  if (error) return <ErrorState message={error} onRetry={fetchReports} />;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-title">Health Reports</h1>
          <p className="page-subtitle">
            AI-generated daily and weekly health summaries
          </p>
        </div>
        <Button variant="accent" onClick={handleGenerate} disabled={generating}>
          {generating ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <RefreshCw className="h-4 w-4" />
          )}
          Generate Report
        </Button>
      </div>

      <Tabs
        value={period}
        onValueChange={(v: string) => setPeriod(v as "daily" | "weekly")}
      >
        <TabsList>
          <TabsTrigger value="daily">Daily</TabsTrigger>
          <TabsTrigger value="weekly">Weekly</TabsTrigger>
        </TabsList>

        <TabsContent value={period} className="mt-6">
          {reports.length === 0 ? (
            <Card>
              <CardContent className="flex flex-col items-center py-16">
                <FileText className="h-12 w-12 text-forest/30 mb-4" />
                <h3 className="font-display text-lg font-bold text-forest mb-2">
                  No {period} reports yet
                </h3>
                <p className="text-sm text-charcoal/60 text-center max-w-md mb-6">
                  Generate your first {period} health report to see insights and
                  recommendations.
                </p>
                <Button variant="accent" onClick={handleGenerate} disabled={generating}>
                  {generating ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Sparkles className="h-4 w-4" />
                  )}
                  Generate {period === "daily" ? "Daily" : "Weekly"} Report
                </Button>
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-4">
              {reports.map((report) => (
                <ReportCard key={report.id} report={report} />
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
