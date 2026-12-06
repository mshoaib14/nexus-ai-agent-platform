import Link from "next/link";

import { cn } from "@/lib/cn";
import { formatNumber } from "@/lib/format";

import { Card } from "./card";

interface StatCardProps {
  label: string;
  value: number;
  detail?: string;
  href?: string;
  highlight?: boolean;
}

export function StatCard({ label, value, detail, href, highlight = false }: StatCardProps) {
  const body = (
    <>
      <p className="text-sm text-ink-muted">{label}</p>
      <p className={cn("mt-2 text-2xl font-semibold tabular-nums", highlight ? "text-warning" : "text-ink")}>
        {formatNumber(value)}
      </p>
      {detail && <p className="mt-1 text-xs text-ink-subtle">{detail}</p>}
    </>
  );
  return (
    <Card className={cn(href && "transition-colors hover:border-line-strong")}>
      {href ? (
        <Link href={href} className="block p-5">
          {body}
        </Link>
      ) : (
        <div className="p-5">{body}</div>
      )}
    </Card>
  );
}
