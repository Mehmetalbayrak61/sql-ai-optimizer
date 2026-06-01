"use client";

import { Gauge } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";

type PerformanceScoreProps = {
  score: number | null;
  isLoading?: boolean;
};

export function PerformanceScore({ score, isLoading }: PerformanceScoreProps) {
  const t = useT();
  const hasScore = score !== null && score !== undefined;
  const normalizedScore = score ?? 0;
  const tone =
    !hasScore || isLoading
      ? "text-muted-foreground"
      : normalizedScore >= 85
        ? "text-emerald-300"
        : normalizedScore >= 65
          ? "text-sky-300"
          : normalizedScore >= 40
            ? "text-amber-300"
            : "text-rose-300";

  return (
    <Card className="overflow-hidden bg-card/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle>{t("performanceScore")}</CardTitle>
          <Gauge className="h-4 w-4 text-muted-foreground" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex items-end gap-2">
          <div className={cn("text-5xl font-semibold tabular-nums tracking-normal", tone)}>
            {isLoading ? "--" : hasScore ? normalizedScore : "--"}
          </div>
          <div className="pb-2 text-sm text-muted-foreground">/ 100</div>
        </div>
        <div className="mt-5 h-2 overflow-hidden rounded-full bg-muted">
          <div
            className="h-full rounded-full bg-gradient-to-r from-sky-400 via-emerald-300 to-lime-300 transition-all duration-700"
            style={{ width: isLoading ? "18%" : hasScore ? `${normalizedScore}%` : "0%" }}
          />
        </div>
      </CardContent>
    </Card>
  );
}
