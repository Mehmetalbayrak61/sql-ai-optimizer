"use client";

import * as React from "react";
import { cn } from "@/lib/utils";

type TabsContextValue = { active: string; setActive: (value: string) => void };
const TabsContext = React.createContext<TabsContextValue | null>(null);

function useTabs() {
  const ctx = React.useContext(TabsContext);
  if (!ctx) throw new Error("Tabs compound components must be used inside <Tabs>");
  return ctx;
}

type TabsProps = { defaultValue: string; className?: string; children: React.ReactNode };
function Tabs({ defaultValue, className, children }: TabsProps) {
  const [active, setActive] = React.useState(defaultValue);
  return (
    <TabsContext.Provider value={{ active, setActive }}>
      <div className={cn("flex flex-col gap-0", className)}>{children}</div>
    </TabsContext.Provider>
  );
}

function TabsList({ className, children }: { className?: string; children: React.ReactNode }) {
  return (
    <div className={cn("flex items-center gap-1 rounded-lg border border-border bg-card/60 p-1", className)}>
      {children}
    </div>
  );
}

type TabsTriggerProps = { value: string; children: React.ReactNode; badge?: number };
function TabsTrigger({ value, children, badge }: TabsTriggerProps) {
  const { active, setActive } = useTabs();
  const isActive = active === value;
  return (
    <button
      type="button"
      onClick={() => setActive(value)}
      className={cn(
        "relative flex flex-1 items-center justify-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-all duration-200",
        isActive
          ? "bg-background text-foreground shadow-sm"
          : "text-muted-foreground hover:text-foreground",
      )}
    >
      {children}
      {typeof badge === "number" && badge > 0 ? (
        <span
          className={cn(
            "inline-flex h-4 min-w-4 items-center justify-center rounded-full px-1 text-[10px] font-semibold leading-none tabular-nums",
            isActive ? "bg-sky-500/20 text-sky-300" : "bg-muted text-muted-foreground",
          )}
        >
          {badge}
        </span>
      ) : null}
    </button>
  );
}

function TabsContent({ value, className, children }: { value: string; className?: string; children: React.ReactNode }) {
  const { active } = useTabs();
  if (active !== value) return null;
  return <div className={cn("mt-4", className)}>{children}</div>;
}

export { Tabs, TabsList, TabsTrigger, TabsContent };
