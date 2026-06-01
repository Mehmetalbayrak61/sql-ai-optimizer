"use client";

import { useState } from "react";
import { ChevronDown, Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";

type AnalysisSummaryProps = {
  summary: string | null | undefined;
  isLoading: boolean;
};

export function AnalysisSummary({ summary, isLoading }: AnalysisSummaryProps) {
  const t = useT();
  const [isExpanded, setIsExpanded] = useState(false);
  const displaySummary = summary || t("summaryPlaceholder");
  const canCollapse = displaySummary.length > 220;

  return (
    <Card className="bg-card/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between gap-3">
          <CardTitle>{t("analysisSummary")}</CardTitle>
          {canCollapse ? (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => setIsExpanded((current) => !current)}
              className="h-8 px-2 text-xs text-muted-foreground"
            >
              {isExpanded ? t("collapse") : t("expand")}
              <ChevronDown className={cn("h-4 w-4 transition-transform", isExpanded ? "rotate-180" : "")} />
            </Button>
          ) : null}
        </div>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" />
            {t("summaryLoading")}
          </div>
        ) : (
          <div
            className={cn(
              "relative overflow-hidden transition-all duration-300",
              canCollapse && !isExpanded ? "max-h-28" : "max-h-[520px]",
            )}
          >
            <p className="whitespace-pre-wrap text-sm leading-7 text-muted-foreground">{displaySummary}</p>
            {canCollapse && !isExpanded ? (
              <div className="pointer-events-none absolute inset-x-0 bottom-0 h-12 bg-gradient-to-t from-card to-transparent" />
            ) : null}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
