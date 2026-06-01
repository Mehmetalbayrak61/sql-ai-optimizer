"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { Activity, AlertCircle, ArrowRight, Database, Loader2, Lock, Play, PlugZap, Sparkles } from "lucide-react";

import { AnalysisPanel } from "@/components/analysis-panel";
import { DbConnectionModal } from "@/components/db-connection-modal";
import { ExecutionPlanSummary } from "@/components/execution-plan-summary";
import { ExecutionPlanUpload } from "@/components/execution-plan-upload";
import { LanguageToggle } from "@/components/language-toggle";
import { QueryResults } from "@/components/query-results";
import { RecentAnalyses } from "@/components/recent-analyses";
import { SqlEditor } from "@/components/sql-editor";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { Textarea } from "@/components/ui/textarea";
import { analyzeQuery, deleteHistoryItem, executeQuery, getHistory, getHistoryItem } from "@/lib/api";
import { useLang, useT } from "@/lib/i18n";
import type {
  AnalyzeQueryResponse,
  ConnectionSettings,
  ExecuteQueryResponse,
  ExecutionPlanAnalysis,
  QueryHistoryListItem,
} from "@/lib/types";
import { cn } from "@/lib/utils";

const sampleSql = `SELECT *
FROM dbo.Orders o WITH (NOLOCK)
INNER JOIN dbo.Customers c ON c.CustomerId = o.CustomerId
WHERE YEAR(o.OrderDate) = 2025
  AND c.Email LIKE '%@example.com'
ORDER BY o.OrderDate DESC;`;

export default function Home() {
  const t = useT();
  const { lang } = useLang();

  const [sql, setSql] = useState(sampleSql);
  const [schemaContext, setSchemaContext] = useState(
    "Orders(OrderId PK, CustomerId, OrderDate, TotalAmount). Index: IX_Orders_OrderDate on OrderDate. Customers(CustomerId PK, Email).",
  );
  const [dialect, setDialect] = useState("sqlserver");

  // Analysis state
  const [result, setResult] = useState<AnalyzeQueryResponse | null>(null);
  const [executionPlan, setExecutionPlan] = useState<ExecutionPlanAnalysis | null>(null);
  const [executionPlanXml, setExecutionPlanXml] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  // History state
  const [historyItems, setHistoryItems] = useState<QueryHistoryListItem[]>([]);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [isHistoryLoading, setIsHistoryLoading] = useState(true);
  const [activeHistoryId, setActiveHistoryId] = useState<number | null>(null);

  // DB connection state
  const [connectionModalOpen, setConnectionModalOpen] = useState(false);
  const [activeConnection, setActiveConnection] = useState<ConnectionSettings | null>(null);
  const [queryResult, setQueryResult] = useState<ExecuteQueryResponse | null>(null);
  const [queryError, setQueryError] = useState<string | null>(null);
  const [isExecuting, setIsExecuting] = useState(false);

  const canAnalyze = useMemo(() => sql.trim().length > 0 && !isLoading, [sql, isLoading]);
  const canExecute = useMemo(() => sql.trim().length > 0 && !!activeConnection && !isExecuting, [sql, activeConnection, isExecuting]);

  useEffect(() => { void refreshHistory(); }, []);

  async function refreshHistory() {
    setIsHistoryLoading(true);
    setHistoryError(null);
    try {
      setHistoryItems(await getHistory());
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Geçmiş yüklenemedi.");
    } finally {
      setIsHistoryLoading(false);
    }
  }

  async function handleAnalyze(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canAnalyze) return;
    setIsLoading(true);
    setError(null);
    try {
      const analysis = await analyzeQuery({ sql, dialect, schema_context: schemaContext.trim() || undefined, execution_plan_xml: executionPlanXml || undefined, lang });
      setResult(analysis);
      setActiveHistoryId(analysis.history_id);
      if (analysis.execution_plan) setExecutionPlan(analysis.execution_plan);
      window.setTimeout(() => void refreshHistory(), 350);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sorgu analiz edilemedi.");
    } finally {
      setIsLoading(false);
    }
  }

  async function handleExecute() {
    if (!canExecute || !activeConnection) return;
    setIsExecuting(true);
    setQueryError(null);
    setQueryResult(null);
    try {
      const res = await executeQuery({ ...activeConnection, sql, max_rows: 500 });
      setQueryResult(res);
    } catch (err) {
      setQueryError(err instanceof Error ? err.message : "Sorgu çalıştırılamadı.");
    } finally {
      setIsExecuting(false);
    }
  }

  async function handleOpenHistory(id: number) {
    setError(null);
    try {
      const item = await getHistoryItem(id);
      setSql(item.sql_query);
      setResult(item.response);
      setExecutionPlan(item.response.execution_plan);
      setExecutionPlanXml(null);
      setActiveHistoryId(id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analiz yeniden açılamadı.");
    }
  }

  async function handleDeleteHistory(id: number) {
    try {
      await deleteHistoryItem(id);
      setHistoryItems((cur) => cur.filter((item) => item.id !== id));
      if (activeHistoryId === id) setActiveHistoryId(null);
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Geçmiş silinemedi.");
    }
  }

  return (
    <main className="min-h-screen">
      <div className="mx-auto flex min-h-screen w-full max-w-[1760px] flex-col px-4 py-4 sm:px-6 lg:px-8">
        <AppHeader activeConnection={activeConnection} onOpenModal={() => setConnectionModalOpen(true)} />

        <div className="grid flex-1 gap-4 py-4 lg:grid-cols-[280px_minmax(0,1fr)]">
          <aside className="min-w-0">
            <RecentAnalyses
              items={historyItems}
              activeId={activeHistoryId}
              isLoading={isHistoryLoading}
              onOpen={handleOpenHistory}
              onDelete={handleDeleteHistory}
            />
            {historyError ? (
              <p className="mt-3 rounded-md border border-red-500/30 bg-red-500/10 p-3 text-sm leading-6 text-red-100">{historyError}</p>
            ) : null}
          </aside>

          <form onSubmit={handleAnalyze} className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1.25fr)_minmax(420px,0.75fr)]">
            <section className="grid min-w-0 gap-4">
              <Card className="bg-card/80 shadow-glow">
                <CardHeader className="pb-4">
                  <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                    <div>
                      <CardTitle className="text-base">{t("sqlWorkspace")}</CardTitle>
                      <p className="mt-1 text-sm text-muted-foreground">{t("sqlWorkspaceDesc")}</p>
                    </div>
                    <div className="flex flex-col gap-2 sm:flex-row">
                      <Input
                        className="h-9 w-full sm:w-36"
                        value={dialect}
                        onChange={(e) => setDialect(e.target.value)}
                        aria-label={t("sqlDialectLabel")}
                      />
                      {activeConnection && (
                        <Button type="button" variant="outline" onClick={handleExecute} disabled={!canExecute} className="h-9">
                          {isExecuting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                          Çalıştır
                        </Button>
                      )}
                      <Button type="submit" disabled={!canAnalyze} className="h-9">
                        {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                        {t("analyzeBtn")}
                        {!isLoading ? <ArrowRight className="h-4 w-4" /> : null}
                      </Button>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <SqlEditor value={sql} onChange={setSql} />
                </CardContent>
              </Card>

              {(queryResult || isExecuting || queryError) && (
                <QueryResults result={queryResult} isLoading={isExecuting} error={queryError} />
              )}

              <Card className="bg-card/80">
                <CardHeader className="pb-3">
                  <CardTitle>{t("schemaContext")}</CardTitle>
                </CardHeader>
                <CardContent>
                  <Textarea
                    value={schemaContext}
                    onChange={(e) => setSchemaContext(e.target.value)}
                    className="min-h-28 resize-y"
                    placeholder={t("schemaPlaceholder")}
                  />
                </CardContent>
              </Card>

              <div className="grid gap-4 lg:grid-cols-[minmax(320px,0.42fr)_minmax(0,0.58fr)] xl:grid-cols-2">
                <ExecutionPlanUpload
                  plan={executionPlan}
                  onPlanAnalyzed={(plan, xml) => {
                    setExecutionPlan(plan);
                    setExecutionPlanXml(xml);
                    setResult((cur) => (cur ? { ...cur, execution_plan: plan } : cur));
                  }}
                  onPlanCleared={() => {
                    setExecutionPlan(null);
                    setExecutionPlanXml(null);
                    setResult((cur) => (cur ? { ...cur, execution_plan: null } : cur));
                  }}
                />
                <ExecutionPlanSummary plan={executionPlan ?? result?.execution_plan ?? null} />
              </div>
            </section>

            <aside className="min-w-0">
              {error ? (
                <div className="mb-4 rounded-md border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-100">
                  <div className="flex items-start gap-3">
                    <AlertCircle className="mt-0.5 h-4 w-4 flex-none" />
                    <div>
                      <div className="font-medium">{t("analysisFailed")}</div>
                      <p className="mt-1 leading-6 text-rose-100/80">{error}</p>
                    </div>
                  </div>
                </div>
              ) : null}
              <AnalysisPanel result={result} isLoading={isLoading} />
            </aside>
          </form>
        </div>
      </div>

      <DbConnectionModal
        isOpen={connectionModalOpen}
        onClose={() => setConnectionModalOpen(false)}
        onConnected={setActiveConnection}
        activeConnection={activeConnection}
      />
    </main>
  );
}

type AppHeaderProps = {
  activeConnection: ConnectionSettings | null;
  onOpenModal: () => void;
};

function AppHeader({ activeConnection, onOpenModal }: AppHeaderProps) {
  const t = useT();
  return (
    <header className="sticky top-0 z-20 border-b border-border/80 bg-background/80 backdrop-blur-xl">
      <div className="flex h-16 items-center justify-between gap-4">
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-md border border-sky-400/30 bg-sky-400/10">
            <Database className="h-5 w-5 text-sky-300" />
          </div>
          <div className="min-w-0">
            <h1 className="truncate text-sm font-semibold tracking-normal sm:text-base">{t("appTitle")}</h1>
            <p className="truncate text-xs text-muted-foreground">{t("appSubtitle")}</p>
          </div>
        </div>

        <div className="hidden items-center gap-6 lg:flex">
          <HeaderMetric icon={Activity} label={t("rulesFirst")} value={t("rulesCount")} />
          <HeaderMetric icon={Sparkles} label={t("aiModel")} value="gpt-4.1-mini" />
          <HeaderMetric icon={Lock} label={t("authReady")} value={t("authValue")} />
        </div>

        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onOpenModal}
            className={cn(
              "h-9 gap-2",
              activeConnection && "border-emerald-500/40 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/15",
            )}
          >
            <PlugZap className="h-4 w-4" />
            <span className="hidden sm:inline">
              {activeConnection ? activeConnection.database : "Bağlan"}
            </span>
            {activeConnection && (
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
            )}
          </Button>
          <LanguageToggle />
        </div>
      </div>
      <Separator />
    </header>
  );
}

function HeaderMetric({ icon: Icon, label, value }: { icon: typeof Activity; label: string; value: string }) {
  return (
    <div className="flex items-center gap-2 text-xs">
      <Icon className="h-4 w-4 text-muted-foreground" />
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium text-foreground">{value}</span>
    </div>
  );
}
