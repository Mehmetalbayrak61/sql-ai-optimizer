"use client";

import { AlertTriangle, CheckCircle2, Info, ShieldAlert, Zap } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { useT } from "@/lib/i18n";
import { formatIssueType } from "@/lib/issues";
import type { QueryIssue, SeverityLevel } from "@/lib/types";
import { cn } from "@/lib/utils";

type IssueCardProps = {
  issue: QueryIssue;
};

export function IssueCard({ issue }: IssueCardProps) {
  const t = useT();

  const severityMeta: Record<
    SeverityLevel,
    {
      icon: typeof Info;
      badge: "outline" | "blue" | "yellow" | "orange" | "red";
      border: string;
      accent: string;
      iconColor: string;
      label: string;
    }
  > = {
    info: {
      icon: Info,
      badge: "outline",
      border: "border-slate-500/30",
      accent: "bg-slate-400",
      iconColor: "text-slate-300",
      label: t("severityInfo"),
    },
    low: {
      icon: CheckCircle2,
      badge: "blue",
      border: "border-sky-500/30",
      accent: "bg-sky-400",
      iconColor: "text-sky-300",
      label: t("severityLow"),
    },
    medium: {
      icon: Zap,
      badge: "yellow",
      border: "border-yellow-500/35",
      accent: "bg-yellow-300",
      iconColor: "text-yellow-200",
      label: t("severityMedium"),
    },
    high: {
      icon: AlertTriangle,
      badge: "orange",
      border: "border-orange-500/40",
      accent: "bg-orange-400",
      iconColor: "text-orange-300",
      label: t("severityHigh"),
    },
    critical: {
      icon: ShieldAlert,
      badge: "red",
      border: "border-red-500/50",
      accent: "bg-red-400",
      iconColor: "text-red-300",
      label: t("severityCritical"),
    },
  };

  const meta = severityMeta[issue.severity];
  const Icon = meta.icon;

  return (
    <div
      className={cn(
        "group relative overflow-hidden rounded-md border bg-background/55 p-4 transition-all duration-200 hover:-translate-y-0.5 hover:bg-background/75",
        meta.border,
      )}
    >
      <div className={cn("absolute inset-y-0 left-0 w-1 opacity-80", meta.accent)} />
      <div className="flex items-start gap-3 pl-2">
        <div className="mt-0.5 rounded-md border border-border bg-card p-1.5">
          <Icon className={cn("h-4 w-4", meta.iconColor)} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant={meta.badge}>{meta.label}</Badge>
            <span className="text-xs font-medium text-muted-foreground">{formatIssueType(issue.issue_type)}</span>
            <span className="text-xs text-muted-foreground">
              {Math.round(issue.confidence_score * 100)}% {t("confidence")}
            </span>
          </div>
          <p className="mt-3 text-sm leading-6 text-foreground">{issue.message}</p>
          {issue.recommendation ? (
            <p className="mt-2 text-sm leading-6 text-muted-foreground">{issue.recommendation}</p>
          ) : null}
        </div>
      </div>
    </div>
  );
}
