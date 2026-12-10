/**
 * Shared types for transversal project apps.
 */

export type Id = string;

export interface BaseEntity {
  id: Id;
  createdAt?: string;
  updatedAt?: string;
}

// TrackFlow Incident Analysis
export type {
  IncidentRecord,
  AnalysisReport,
} from "./incident";

export {
  VALID_CATEGORIES,
  VALID_STATUSES,
  VALID_COUNTRIES,
  CARRIERS_BY_COUNTRY,
  SATISFACTION_LABELS,
} from "./incident";
