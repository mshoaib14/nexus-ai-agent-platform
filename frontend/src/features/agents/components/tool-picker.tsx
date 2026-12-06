import { Badge } from "@/components/ui/badge";

import type { Tool } from "../types";

interface ToolPickerProps {
  tools: Tool[];
  selected: string[];
  onChange: (selected: string[]) => void;
  error?: string;
}

export function ToolPicker({ tools, selected, onChange, error }: ToolPickerProps) {
  function toggle(name: string, checked: boolean) {
    onChange(checked ? [...selected, name].sort() : selected.filter((item) => item !== name));
  }

  return (
    <fieldset className="space-y-2">
      <legend className="text-sm font-medium text-ink">Allowed tools</legend>
      <p className="text-sm text-ink-subtle">The agent can only call the tools you tick here.</p>
      <div className="divide-y divide-line rounded-md border border-line">
        {tools.map((tool) => (
          <label key={tool.name} className="flex cursor-pointer items-start gap-3 px-3 py-3 hover:bg-canvas">
            <input
              type="checkbox"
              className="mt-0.5 size-4 accent-accent"
              checked={selected.includes(tool.name)}
              onChange={(event) => toggle(tool.name, event.target.checked)}
            />
            <span className="min-w-0">
              <span className="flex flex-wrap items-center gap-2 text-sm font-medium text-ink">
                {tool.title}
                {tool.requires_approval && <Badge tone="warning">Needs approval</Badge>}
              </span>
              <span className="mt-0.5 block text-sm text-ink-muted">{tool.description}</span>
            </span>
          </label>
        ))}
      </div>
      {error && <p className="text-sm text-danger">{error}</p>}
    </fieldset>
  );
}
