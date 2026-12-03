import React from 'react';
import { cn } from '@/lib/utils';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'teal' | 'navy' | 'green' | 'amber' | 'red' | 'outline';
}

const variantClasses: Record<NonNullable<BadgeProps['variant']>, string> = {
  default: 'bg-slate-100 text-slate-700 border-slate-200',
  teal: 'bg-teal-50 text-teal-800 border-teal-200',
  navy: 'bg-navy-50 text-navy-800 border-navy-200',
  green: 'bg-status-greenBg text-emerald-800 border-emerald-200',
  amber: 'bg-status-amberBg text-amber-800 border-amber-200',
  red: 'bg-status-redBg text-red-800 border-red-200',
  outline: 'bg-white text-slate-700 border-slate-300',
};

export function Badge({ className, variant = 'default', children, ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold',
        variantClasses[variant],
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
}
