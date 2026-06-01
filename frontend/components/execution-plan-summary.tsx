"use client";

import { Activity, DatabaseZap } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useT } from "@/lib/i18n";
import { formatIssueType } from "@/lib/issues";
import type { ExecutionPlanAnalysis, SeverityLevel } from "@/lib/types";
import { cn } from "@/lib/utils";

type ExecutionPlanSummaryProps = {
  plan: ExecutionPlanAnalysis | null;
};

const metricTone: Record<SeverityLevel, string> = {
  critical: "border-red-500/40 bg-red-500/10 text-red-100",
  high: "border-orange-500/40 bg-orange-500/10 text-orange-100",
  medium: "border-yellow-500/35 bg-yellow-500/10 text-yellow-100",
  low: "border-sky-500/35 bg-sky-500/10 text-sky-100",
  info: "border-border bg-background/55 text-foreground",
};

export function ExecutionPlanSummary({ plan }: ExecutionPlanSummaryProps) {
  const t = useT();

  if (!plan) return null;

  return (
    <Card className="bg-card/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle>{t("planSummary")}</CardTitle>
          <DatabaseZap className="h-4 w-4 text-muted-foreground" />
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <div className="rounded-md border border-sky-500/25 bg-sky-500/10 p-3">
            <div className="text-xs text-muted-foreground">{t("planScore")}</div>
            <div className="mt-1 text-2xl font-semibold text-sky-200">{plan.plan_score}</div>
          </div>
          {plan.metrics.map((metric) => (
            <div key={metric.label} className={cn("rounded-md border p-3", metricTone[metric.severity])}>
              <div className="truncate text-xs text-muted-foreground">{metric.label}</div>
              <div className="mt-1 truncate text-lg font-semibold">{metric.value}</div>
            </div>
          ))}
        </div>

        <p className="text-sm leading-6 text-muted-foreground">{plan.summary}</p>

        {plan.issues.length ? (
          <div className="grid gap-2">
            <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
              <Activity className="h-3.5 w-3.5" />
              {t("detectedPlanOperators")}
            </div>
            <div className="flex flex-wrap gap-2">
              {plan.issues.map((issue) => (
                <span
                  key={issue.issue_type}
                  className="rounded-md border border-border bg-background/60 px-2 py-1 text-xs text-muted-foreground"
                >
                  {formatIssueType(issue.issue_type)}
                </span>
              ))}
            </div>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
