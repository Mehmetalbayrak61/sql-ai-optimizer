"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { Check, Clipboard, Code2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useT } from "@/lib/i18n";

const MonacoEditor = dynamic(() => import("@monaco-editor/react"), {
  ssr: false,
  loading: () => (
    <div className="flex h-[260px] items-center justify-center rounded-md border border-border bg-[#090d14] text-sm text-muted-foreground">
      Loading highlighted SQL...
    </div>
  ),
});

type OptimizedSqlProps = {
  sql: string | null | undefined;
};

export function OptimizedSql({ sql }: OptimizedSqlProps) {
  const t = useT();
  const [copied, setCopied] = useState(false);
  const normalizedSql = sql?.trim() || t("optimizedSqlPlaceholder");
  const hasSql = Boolean(sql?.trim());

  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(() => setCopied(false), 1800);
    return () => window.clearTimeout(timer);
  }, [copied]);

  async function handleCopy() {
    if (!hasSql) return;
    try {
      await navigator.clipboard.writeText(normalizedSql);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <Card className="bg-card/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-2">
            <Code2 className="h-4 w-4 text-muted-foreground" />
            <CardTitle>{t("optimizedSql")}</CardTitle>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={handleCopy} disabled={!hasSql} className="h-8">
            {copied ? <Check className="h-4 w-4 text-emerald-300" /> : <Clipboard className="h-4 w-4" />}
            <span className="hidden sm:inline">{copied ? t("copied") : t("copy")}</span>
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div className="h-[280px] overflow-hidden rounded-md border border-border bg-[#090d14] sm:h-[340px]">
          <MonacoEditor
            height="100%"
            language="sql"
            theme="vs-dark"
            value={normalizedSql}
            options={{
              readOnly: true,
              minimap: { enabled: false },
              fontSize: 13,
              lineHeight: 22,
              wordWrap: "on",
              scrollBeyondLastLine: false,
              automaticLayout: true,
              padding: { top: 16, bottom: 16 },
              renderLineHighlight: "none",
              domReadOnly: true,
            }}
          />
        </div>
      </CardContent>
    </Card>
  );
}
