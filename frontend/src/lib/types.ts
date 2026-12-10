// TypeScript shapes of the data our backend returns.

export type Role = "admin" | "resident";

export interface Membership {
  user_id: string;
  building_id: string;
  role: Role;
  flat_number: string | null;
  full_name: string | null;
  email: string | null;
}

export interface Me {
  user: { id: string; email: string | null };
  membership: Membership | null;
  building: { id: string; name: string; address: string | null } | null;
}

export interface Complaint {
  id: number;
  flat_number: string;
  category: string;
  description: string;
  location_type: "inside_flat" | "common_area";
  priority: "low" | "medium" | "high" | "urgent";
  status: "open" | "assigned" | "in_progress" | "resolved";
  assigned_technician_id: string | null;
  technician_name?: string | null;
  created_at: string;
}

export interface Due {
  id: string;
  flat_number: string;
  month: string;
  amount: number;
  paid_amount: number;
  balance: number;
  status: "unpaid" | "partial" | "paid";
}

export interface Technician {
  id: string;
  name: string;
  trade: string;
  phone: string | null;
  active: boolean;
}

export interface DocumentRow {
  id: string;
  title: string;
  doc_type: string;
  meeting_date: string | null;
  status: "processing" | "ready" | "failed";
  chunk_count: number;
  error: string | null;
  created_at: string;
}

// ----- chat -----
export interface Step {
  tool: string;
  icon: string;
  label: string;
  ok: boolean;
}
export interface Source {
  citation: string;
  content: string;
  similarity: number;
}
export interface Approval {
  kind: "dues_reminders" | "technician_reminders" | "notice";
  title: string;
  reminder_ids: string[];
  items: { flat_number: string | null; message: string }[];
}
export interface ChatResult {
  agent: string | null;
  answer: string;
  steps: Step[];
  sources: Source[];
  approvals: Approval[];
}
