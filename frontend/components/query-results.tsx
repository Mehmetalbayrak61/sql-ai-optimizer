"use client";

import { AlertCircle, Clock, Loader2, TableIcon } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { ExecuteQueryResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

type QueryResultsProps = {
  result: ExecuteQueryResponse | null;
  isLoading: boolean;
  error: string | null;
};

export function QueryResults({ result, isLoading, error }: QueryResultsProps) {
  if (!isLoading && !result && !error) return null;

  return (
    <Card className="bg-card/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <TableIcon className="h-4 w-4 text-muted-foreground" />
            <CardTitle>Sorgu Sonuçları</CardTitle>
          </div>
          {result && (
            <div className="flex items-center gap-3 text-xs text-muted-foreground">
              <span className="flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" />
                {result.elapsed_ms.toFixed(1)} ms
              </span>
              <span>
                {result.row_count} satır{result.truncated ? ` (${result.row_count} gösteriliyor, tümü değil)` : ""}
              </span>
            </div>
          )}
        </div>
      </CardHeader>
      <CardContent>
        {isLoading && (
          <div className="flex items-center gap-2 py-6 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" />
            Sorgu çalıştırılıyor...
          </div>
        )}
        {error && !isLoading && (
          <div className="flex items-start gap-2 rounded-md border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-100">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
        {result && !isLoading && (
          <div className="overflow-auto rounded-md border border-border">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border bg-muted/40">
                  {result.columns.map((col) => (
                    <th
                      key={col}
                      className="whitespace-nowrap px-3 py-2 text-left text-xs font-medium text-muted-foreground"
                    >
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.rows.map((row, rowIdx) => (
                  <tr
                    key={rowIdx}
                    className={cn(
                      "border-b border-border/50 transition-colors hover:bg-muted/20",
                      rowIdx % 2 === 1 && "bg-background/30",
                    )}
                  >
                    {row.map((cell, cellIdx) => (
                      <td
                        key={cellIdx}
                        className="max-w-[280px] truncate whitespace-nowrap px-3 py-2 text-xs text-foreground/90"
                        title={cell === null ? "NULL" : String(cell)}
                      >
                        {cell === null ? (
                          <span className="text-muted-foreground/60 italic">NULL</span>
                        ) : (
                          String(cell)
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            {result.truncated && (
              <div className="border-t border-border bg-muted/20 px-3 py-2 text-center text-xs text-muted-foreground">
                Tablo {result.row_count} satırda kesildi. Tüm sonuçları görmek için sorguya TOP ekleyin.
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
