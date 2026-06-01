"use client";

import { useEffect, useRef, useState } from "react";
import { Bot, CheckCircle2, Circle, GitBranch, Loader2, Sparkles } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useT } from "@/lib/i18n";
import type { AnalyzeQueryResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

type AnalysisFlowProps = {
  result: AnalyzeQueryResponse | null;
  isLoading: boolean;
};

type StepState = "idle" | "running" | "done";

const STEP_RULE_DELAY_MS = 700;
const STEP_AI_DELAY_MS = 1_400;

export function AnalysisFlow({ result, isLoading }: AnalysisFlowProps) {
  const t = useT();
  const [ruleState, setRuleState] = useState<StepState>("idle");
  const [aiState, setAiState] = useState<StepState>("idle");
  const [optimizeState, setOptimizeState] = useState<StepState>("idle");
  const timers = useRef<ReturnType<typeof setTimeout>[]>([]);

  function clearTimers() {
    timers.current.forEach(clearTimeout);
    timers.current = [];
  }

  useEffect(() => {
    if (isLoading) {
      clearTimers();
      setRuleState("running");
      setAiState("idle");
      setOptimizeState("idle");

      timers.current.push(
        setTimeout(() => {
          setRuleState("done");
          setAiState("running");
        }, STEP_RULE_DELAY_MS),
      );

      timers.current.push(
        setTimeout(() => {
          setAiState("running");
          setOptimizeState("idle");
        }, STEP_AI_DELAY_MS),
      );
    } else if (result) {
      clearTimers();
      setRuleState("done");
      setAiState("done");
      setOptimizeState("done");
    } else {
      clearTimers();
      setRuleState("idle");
      setAiState("idle");
      setOptimizeState("idle");
    }

    return clearTimers;
  }, [isLoading, result]);

  const steps = [
    {
      label: t("ruleEngine"),
      description: t("ruleEngineDesc"),
      icon: GitBranch,
      state: ruleState,
      count: result
        ? result.issues.filter((i) =>
            ["select_star","year_function_in_where","nolock_hint","cursor_usage","cross_join",
             "like_leading_wildcard","distinct_misuse","order_by_without_top","scalar_function_predicate",
             "non_sargable_predicate"].includes(i.issue_type),
          ).length || null
        : null,
    },
    {
      label: t("aiAnalysis"),
      description: t("aiAnalysisDesc"),
      icon: Bot,
      state: aiState,
      count: null,
    },
    {
      label: t("optimization"),
      description: t("optimizationDesc"),
      icon: Sparkles,
      state: optimizeState,
      count: null,
    },
  ];

  return (
    <Card className="bg-card/80">
      <CardHeader className="pb-3">
        <CardTitle>{t("analysisFlow")}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid gap-3 sm:grid-cols-3">
          {steps.map((step, index) => {
            const Icon = step.icon;
            const isDone = step.state === "done";
            const isRunning = step.state === "running";
            const isIdle = step.state === "idle";

            return (
              <div key={step.label} className="relative">
                {index < steps.length - 1 ? (
                  <div
                    className={cn(
                      "absolute left-[calc(50%+1.25rem)] top-5 hidden h-px w-[calc(100%-2.5rem)] transition-colors duration-500 sm:block",
                      isDone ? "bg-sky-500/50" : "bg-border",
                    )}
                  />
                ) : null}
                <div
                  className={cn(
                    "relative flex items-center gap-3 rounded-md border bg-background/55 p-3 transition-all duration-300",
                    isDone && "border-sky-500/30 bg-sky-500/5",
                    isRunning && "border-sky-400/40 bg-sky-500/10 shadow-[0_0_12px_rgba(56,189,248,0.08)]",
                    isIdle && "border-border",
                  )}
                >
                  <div
                    className={cn(
                      "flex h-9 w-9 shrink-0 items-center justify-center rounded-md border transition-all duration-300",
                      isDone && "border-sky-500/40 bg-sky-500/15 text-sky-200",
                      isRunning && "border-sky-400/50 bg-sky-500/20 text-sky-200",
                      isIdle && "border-border text-muted-foreground",
                    )}
                  >
                    {isRunning ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : isDone ? (
                      <CheckCircle2 className="h-4 w-4" />
                    ) : (
                      <Circle className="h-4 w-4 opacity-40" />
                    )}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-1.5">
                      <span className={cn("truncate text-sm font-medium", isIdle && "text-muted-foreground")}>
                        {step.label}
                      </span>
                      {isDone && typeof step.count === "number" && step.count > 0 ? (
                        <span className="shrink-0 rounded-full bg-sky-500/20 px-1.5 py-0.5 text-[10px] font-semibold leading-none text-sky-300">
                          {step.count}
                        </span>
                      ) : null}
                    </div>
                    <div className="mt-0.5 truncate text-xs text-muted-foreground">{step.description}</div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}
