"use client";

import { TrendingUp } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useT } from "@/lib/i18n";

type GainSectionProps = {
  gain: number | null | undefined;
  impact: string | null | undefined;
};

export function GainSection({ gain, impact }: GainSectionProps) {
  const t = useT();

  return (
    <Card className="bg-card/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle>{t("estimatedGain")}</CardTitle>
          <TrendingUp className="h-4 w-4 text-muted-foreground" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="text-3xl font-semibold tracking-normal text-emerald-300">
          {typeof gain === "number" ? `+${gain.toFixed(gain % 1 === 0 ? 0 : 1)}%` : "--"}
        </div>
        <p className="mt-3 text-sm leading-6 text-muted-foreground">
          {impact || t("gainPlaceholder")}
        </p>
      </CardContent>
    </Card>
  );
}
