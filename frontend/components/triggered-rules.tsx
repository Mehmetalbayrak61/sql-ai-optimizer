"use client";

import { GitBranch } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useT } from "@/lib/i18n";
import { formatIssueType, ruleIssueTypes } from "@/lib/issues";
import type { QueryIssue } from "@/lib/types";

type TriggeredRulesProps = {
  issues: QueryIssue[];
  isLoading: boolean;
};

export function TriggeredRules({ issues, isLoading }: TriggeredRulesProps) {
  const t = useT();
  const ruleIssues = issues.filter((issue) => ruleIssueTypes.has(issue.issue_type));

  return (
    <Card className="bg-card/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle>{t("triggeredRules")}</CardTitle>
          <GitBranch className="h-4 w-4 text-muted-foreground" />
        </div>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="flex flex-wrap gap-2">
            {[0, 1, 2, 3].map((item) => (
              <div key={item} className="h-7 w-24 animate-pulse rounded-md bg-muted" />
            ))}
          </div>
        ) : ruleIssues.length ? (
          <div className="flex flex-wrap gap-2">
            {ruleIssues.map((issue) => (
              <Badge key={issue.issue_type} variant="outline" className="bg-background/60 py-1">
                {formatIssueType(issue.issue_type)}
              </Badge>
            ))}
          </div>
        ) : (
          <p className="text-sm leading-6 text-muted-foreground">{t("noRulesFired")}</p>
        )}
      </CardContent>
    </Card>
  );
}
