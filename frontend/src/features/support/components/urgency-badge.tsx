import { Badge, type Tone } from "@/components/ui/badge";
import { humanize } from "@/lib/format";

import type { Urgency } from "../types";

const TONES: Record<Urgency, Tone> = {
  critical: "danger",
  high: "warning",
  normal: "accent",
  low: "neutral",
};

export function UrgencyBadge({ urgency }: { urgency: Urgency }) {
  return <Badge tone={TONES[urgency]}>{humanize(urgency)}</Badge>;
}
