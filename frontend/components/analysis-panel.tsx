"use client";

import { AnalysisFlow } from "@/components/analysis-flow";
import { AnalysisSummary } from "@/components/analysis-summary";
import { GainSection } from "@/components/gain-section";
import { IssueCard } from "@/components/issue-card";
import { OptimizedSql } from "@/components/optimized-sql";
import { PerformanceScore } from "@/components/performance-score";
import { TriggeredRules } from "@/components/triggered-rules";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useT } from "@/lib/i18n";
import { severityRank } from "@/lib/issues";
import type { AnalyzeQueryResponse } from "@/lib/types";

type AnalysisPanelProps = {
  result: AnalyzeQueryResponse | null;
  isLoading: boolean;
};

export function AnalysisPanel({ result, isLoading }: AnalysisPanelProps) {
  const t = useT();
  const sortedIssues = [...(result?.issues ?? [])].sort(
    (left, right) => severityRank[right.severity] - severityRank[left.severity],
  );
  const issueCount = result?.issues.length ?? 0;

  return (
    <div className="grid gap-4 lg:gap-5">
      <AnalysisFlow result={result} isLoading={isLoading} />

      <Tabs defaultValue="overview">
        <TabsList>
          <TabsTrigger value="overview">{t("tabOverview")}</TabsTrigger>
          <TabsTrigger value="issues" badge={issueCount}>
            {t("tabIssues")}
          </TabsTrigger>
          <TabsTrigger value="sql">{t("tabSql")}</TabsTrigger>
        </TabsList>

        <TabsContent value="overview">
          <div className="grid gap-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <PerformanceScore score={result?.performance_score ?? null} isLoading={isLoading} />
              <GainSection gain={result?.estimated_gain_percent} impact={result?.estimated_impact} />
            </div>
            <AnalysisSummary summary={result?.summary} isLoading={isLoading} />
          </div>
        </TabsContent>

        <TabsContent value="issues">
          <div className="grid gap-4">
            <TriggeredRules issues={result?.issues ?? []} isLoading={isLoading} />
            <Card className="bg-card/80">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle>{t("detectedIssues")}</CardTitle>
                  <span className="text-xs text-muted-foreground">
                    {issueCount} {t("detected")}
                  </span>
                </div>
              </CardHeader>
              <CardContent className="grid max-h-[560px] gap-3 overflow-auto pr-2 sm:pr-3">
                {isLoading ? (
                  <LoadingIssues />
                ) : sortedIssues.length ? (
                  sortedIssues.map((issue, index) => (
                    <IssueCard key={`${issue.issue_type}-${index}`} issue={issue} />
                  ))
                ) : (
                  <div className="rounded-md border border-border bg-background/60 p-4 text-sm text-muted-foreground">
                    {t("noIssues")}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="sql">
          <OptimizedSql sql={result?.optimized_sql} />
        </TabsContent>
      </Tabs>
    </div>
  );
}

function LoadingIssues() {
  return (
    <>
      {[0, 1, 2].map((item) => (
        <div key={item} className="rounded-md border border-border bg-background/60 p-4 transition-opacity">
          <div className="h-3 w-32 animate-pulse rounded bg-muted" />
          <div className="mt-4 h-3 w-full animate-pulse rounded bg-muted" />
          <div className="mt-2 h-3 w-4/5 animate-pulse rounded bg-muted" />
        </div>
      ))}
    </>
  );
}
