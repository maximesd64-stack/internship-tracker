// Mirrors the Pydantic models of the API (backend/src/tracker/models.py).

export const STATUSES = ["wishlist", "applied", "interview", "offer", "rejected"] as const;
export type Status = (typeof STATUSES)[number];

export const STATUS_LABELS: Record<Status, string> = {
  wishlist: "À postuler",
  applied: "Envoyée",
  interview: "Entretien",
  offer: "Offre",
  rejected: "Refus",
};

export interface Application {
  id: number;
  company: string;
  position: string;
  url: string | null;
  status: Status;
  location: string | null;
  applied_on: string | null;
  offer_text: string;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface ApplicationInput {
  company: string;
  position: string;
  url?: string | null;
  status?: Status;
  location?: string | null;
  offer_text?: string;
  notes?: string;
}

export interface Stats {
  total: number;
  by_status: Record<Status, number>;
  applied: number;
  response_rate: number;
  interview_rate: number;
  offers: number;
}

export interface MatchResult {
  score: number;
  matched: string[];
  missing: string[];
  extra: string[];
  text_similarity: number;
  suggestions: string[];
}

export interface AdviceResponse {
  advice: string;
  match: MatchResult;
}
