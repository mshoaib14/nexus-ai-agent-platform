export interface Agent {
  id: string;
  name: string;
  description: string | null;
  instructions: string;
  allowed_tools: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Tool {
  name: string;
  title: string;
  description: string;
  requires_approval: boolean;
  parameters: Record<string, unknown>;
}
