import { cn } from "@/lib/cn";

export function JsonBlock({
  value,
  label,
  className,
}: {
  value: unknown;
  label: string;
  className?: string;
}) {
  return (
    <div className={className}>
      <p className="mb-1 text-xs font-medium text-ink-subtle">{label}</p>
      <pre
        className={cn(
          "max-h-64 overflow-auto whitespace-pre-wrap rounded-md border border-line bg-canvas px-3 py-2 font-mono text-xs leading-5 text-ink [overflow-wrap:anywhere]",
        )}
      >
        {JSON.stringify(value, null, 2)}
      </pre>
    </div>
  );
}
