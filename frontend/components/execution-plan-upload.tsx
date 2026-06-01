"use client";

import { ChangeEvent, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, FileUp, Loader2, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { analyzeExecutionPlan } from "@/lib/api";
import { useT } from "@/lib/i18n";
import type { ExecutionPlanAnalysis } from "@/lib/types";

const MAX_CLIENT_SQLPLAN_BYTES = 5 * 1024 * 1024;

type ExecutionPlanUploadProps = {
  plan: ExecutionPlanAnalysis | null;
  onPlanAnalyzed: (plan: ExecutionPlanAnalysis, xml: string, fileName: string) => void;
  onPlanCleared: () => void;
};

export function ExecutionPlanUpload({ plan, onPlanAnalyzed, onPlanCleared }: ExecutionPlanUploadProps) {
  const t = useT();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    setError(null);

    if (!file.name.toLowerCase().endsWith(".sqlplan")) {
      setError(t("errorSqlplanExtension"));
      return;
    }

    if (file.size > MAX_CLIENT_SQLPLAN_BYTES) {
      setError(t("errorSqlplanSize"));
      return;
    }

    setIsLoading(true);
    try {
      const [analysis, xml] = await Promise.all([analyzeExecutionPlan(file), file.text()]);
      setFileName(file.name);
      onPlanAnalyzed(analysis, xml, file.name);
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : t("errorSqlplanAnalyze"));
    } finally {
      setIsLoading(false);
    }
  }

  function handleClear() {
    setFileName(null);
    setError(null);
    onPlanCleared();
  }

  return (
    <Card className="bg-card/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between gap-3">
          <CardTitle>{t("executionPlan")}</CardTitle>
          {plan ? (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={handleClear}
              className="h-8 px-2 text-muted-foreground"
            >
              <X className="h-4 w-4" />
              <span className="hidden sm:inline">{t("removePlan")}</span>
            </Button>
          ) : null}
        </div>
      </CardHeader>
      <CardContent>
        <input ref={inputRef} type="file" accept=".sqlplan" className="hidden" onChange={handleFileChange} />
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          disabled={isLoading}
          className="flex w-full items-center justify-center gap-3 rounded-md border border-dashed border-border bg-background/55 px-4 py-6 text-left transition-all duration-200 hover:border-sky-500/50 hover:bg-background/75 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isLoading ? (
            <Loader2 className="h-5 w-5 animate-spin text-sky-300" />
          ) : plan ? (
            <CheckCircle2 className="h-5 w-5 text-emerald-300" />
          ) : (
            <FileUp className="h-5 w-5 text-sky-300" />
          )}
          <span className="min-w-0">
            <span className="block truncate text-sm font-medium">
              {isLoading ? t("analyzingSqlplan") : fileName || t("uploadSqlplan")}
            </span>
            <span className="mt-1 block text-xs text-muted-foreground">{t("sqlplanDesc")}</span>
          </span>
        </button>
        {error ? (
          <div className="mt-3 flex items-start gap-2 rounded-md border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-100">
            <AlertCircle className="mt-0.5 h-4 w-4 flex-none" />
            <span className="leading-6">{error}</span>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
