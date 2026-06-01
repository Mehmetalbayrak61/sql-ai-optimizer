import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium transition-colors",
  {
    variants: {
      variant: {
        default: "border-transparent bg-primary text-primary-foreground",
        secondary: "border-transparent bg-secondary text-secondary-foreground",
        outline: "border-border text-foreground",
        success: "border-emerald-500/30 bg-emerald-500/10 text-emerald-200",
        blue: "border-sky-500/30 bg-sky-500/10 text-sky-200",
        yellow: "border-yellow-500/30 bg-yellow-500/10 text-yellow-200",
        orange: "border-orange-500/30 bg-orange-500/10 text-orange-200",
        red: "border-red-500/35 bg-red-500/10 text-red-200",
        warning: "border-amber-500/30 bg-amber-500/10 text-amber-200",
        danger: "border-rose-500/30 bg-rose-500/10 text-rose-200",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
