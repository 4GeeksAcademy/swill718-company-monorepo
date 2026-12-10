/**
 * Shared types for TrackFlow Incident Report Analysis.
 */

export interface IncidentRecord {
  incident_id: string;
  date: string;
  country: string;
  customer_type: string;
  tracking_number: string;
  carrier: string;
  category: string;
  description: string;
  status: string;
  /** SENSITIVE — never log, display, or export */
  customer_email: string;
  satisfaction_score: string;
}

export interface AnalysisReport {
  totalRecords: number;
  validRecords: number;
  invalidRecords: number;
  invalidBreakdown: Record<string, number>;
  categoryBreakdown: Record<string, number>;
  statusBreakdown: Record<string, number>;
  countryBreakdown: Record<string, number>;
  satisfaction: {
    scoredIncidents: number;
    totalClosed: number;
    averageScore: number;
    distribution: Record<number, number>;
  };
  errors?: string[];
}

export const VALID_CATEGORIES = [
  "LOST_PARCEL",
  "DELAYED_DELIVERY",
  "WRONG_ADDRESS",
  "RETURN_REQUEST",
  "DAMAGE",
] as const;

export const VALID_STATUSES = ["OPEN", "CLOSED", "DISCARDED"] as const;

export const VALID_COUNTRIES = ["US", "ES"] as const;

export const CARRIERS_BY_COUNTRY: Record<string, string[]> = {
  US: ["UPS", "FEDEX", "DHL_US"],
  ES: ["MRW", "SEUR", "DHL_ES", "LOCAL_ES"],
};

export const SATISFACTION_LABELS: Record<number, string> = {
  1: "Very dissatisfied",
  2: "Dissatisfied",
  3: "Neutral",
  4: "Satisfied",
  5: "Very satisfied",
};