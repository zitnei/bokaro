import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset",
  {
    variants: {
      tone: {
        default: "bg-white/5 text-white/80 ring-white/10",
        cyan: "bg-cyan-500/10 text-cyan-300 ring-cyan-400/30",
        red: "bg-accent-red/10 text-accent-red ring-accent-red/40",
        blue: "bg-accent-blue/10 text-blue-300 ring-blue-400/30",
        success: "bg-emerald-500/10 text-emerald-300 ring-emerald-400/30",
        warn: "bg-amber-500/10 text-amber-300 ring-amber-400/30",
      },
    },
    defaultVariants: { tone: "default" },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, tone, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ tone }), className)} {...props} />;
}
