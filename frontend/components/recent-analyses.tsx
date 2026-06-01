"use client";

import { Clock3, Loader2, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useT } from "@/lib/i18n";
import type { QueryHistoryListItem } from "@/lib/types";
import { cn } from "@/lib/utils";

type RecentAnalysesProps = {
  items: QueryHistoryListItem[];
  activeId: number | null;
  isLoading: boolean;
  onOpen: (id: number) => void;
  onDelete: (id: number) => void;
};

export function RecentAnalyses({ items, activeId, isLoading, onOpen, onDelete }: RecentAnalysesProps) {
  const t = useT();

  return (
    <Card className="bg-card/80 lg:sticky lg:top-20">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle>{t("recentAnalyses")}</CardTitle>
          <Clock3 className="h-4 w-4 text-muted-foreground" />
        </div>
      </CardHeader>
      <CardContent className="space-y-2">
        {isLoading ? (
          <LoadingHistory />
        ) : items.length ? (
          items.map((item) => (
            <div
              key={item.id}
              role="button"
              tabIndex={0}
              onClick={() => onOpen(item.id)}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  onOpen(item.id);
                }
              }}
              className={cn(
                "group w-full cursor-pointer rounded-md border bg-background/55 p-3 text-left transition-all duration-200 hover:border-sky-500/35 hover:bg-background/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                activeId === item.id ? "border-sky-500/45 bg-sky-500/10" : "border-border",
              )}
            >
              <div className="flex items-start gap-2">
                <div className="min-w-0 flex-1">
                  <div className="line-clamp-2 font-mono text-xs leading-5 text-foreground">{item.sql_query}</div>
                  <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                    <span>{item.performance_score}/100</span>
                    <span>
                      {item.issue_count} {t("issuesSuffix")}
                    </span>
                    <span>{formatDate(item.created_at)}</span>
                  </div>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className="h-7 w-7 shrink-0 text-muted-foreground opacity-100 sm:opacity-0 sm:group-hover:opacity-100"
                  onClick={(event) => {
                    event.stopPropagation();
                    onDelete(item.id);
                  }}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>
          ))
        ) : (
          <div className="rounded-md border border-dashed border-border bg-background/40 p-4 text-sm leading-6 text-muted-foreground">
            {t("noAnalysesYet")}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function LoadingHistory() {
  return (
    <div className="grid gap-2">
      {[0, 1, 2].map((item) => (
        <div key={item} className="rounded-md border border-border bg-background/55 p-3">
          <div className="h-3 w-full animate-pulse rounded bg-muted" />
          <div className="mt-2 h-3 w-3/4 animate-pulse rounded bg-muted" />
          <div className="mt-3 flex items-center gap-2">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-muted-foreground" />
            <div className="h-3 w-20 animate-pulse rounded bg-muted" />
          </div>
        </div>
      ))}
    </div>
  );
}

function formatDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "recently";
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}
