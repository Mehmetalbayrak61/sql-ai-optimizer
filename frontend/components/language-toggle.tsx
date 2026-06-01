"use client";

import { useLang } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export function LanguageToggle() {
  const { lang, setLang } = useLang();

  return (
    <div className="flex items-center gap-0.5 rounded-md border border-border bg-card/60 p-0.5 text-xs font-medium">
      <button
        type="button"
        onClick={() => setLang("tr")}
        className={cn(
          "rounded px-2 py-1 transition-colors duration-150",
          lang === "tr" ? "bg-background text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground",
        )}
      >
        TR
      </button>
      <button
        type="button"
        onClick={() => setLang("en")}
        className={cn(
          "rounded px-2 py-1 transition-colors duration-150",
          lang === "en" ? "bg-background text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground",
        )}
      >
        EN
      </button>
    </div>
  );
}
