import { IncidentManager } from "./incident-manager";

export const metadata = {
  title: "Incident Manager | TrackFlow Backoffice",
  description: "TrackFlow Operations — log, search, and track incidents.",
};

export default function IncidentsPage() {
  return <IncidentManager />;
}
