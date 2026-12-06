import Link from "next/link";

export function Logo({ href = "/dashboard" }: { href?: string }) {
  return (
    <Link href={href} className="flex items-center gap-2 font-semibold tracking-tight text-ink">
      <span
        className="flex size-7 items-center justify-center rounded-md bg-accent text-sm text-white"
        aria-hidden="true"
      >
        N
      </span>
      Nexus
    </Link>
  );
}
