"""Tests for the structured incident manager API and seed import."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from packages.shared.incidents import IncidentInput
from routes import incident_management as routes
from scripts.seed_incidents import seed_csv


class SharedIncidentValidationTest(unittest.TestCase):
    def test_blank_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            IncidentInput.model_validate({"title": "", "description": "", "origin": "branch", "reporter": "", "branch": "central", "category": "lost_parcel"})

    def test_valid_input_strips_whitespace(self):
        result = IncidentInput.model_validate({
            "title": "  Conveyor stopped ", "description": "  Sorting line has stopped. ",
            "origin": "branch", "reporter": "Sam Lee", "branch": "la_warehouse", "category": "warehouse_incident",
        })
        self.assertEqual(result.title, "Conveyor stopped")
        self.assertEqual(result.origin, "branch")


class IncidentRoutesTest(unittest.TestCase):
    def test_create_and_query_incident(self):
        user = {"id": "7"}
        saved = {}

        def create(data):
            saved.update(data)
            return {**data, "id": "51"}

        payload = IncidentInput.model_validate({
            "title": "Sorter stopped", "description": "The sorting belt stopped in zone B.",
            "origin": "branch", "reporter": "Sam Lee", "branch": "zaragoza_warehouse", "category": "warehouse_incident",
        })
        with patch.object(routes, "create_incident", create):
            created = routes.register_incident(payload, user)
        self.assertEqual(created.id, "51")
        self.assertEqual(created.status, "open")
        self.assertEqual(saved["reported_by_user_id"], "7")

        with patch.object(routes, "list_incidents", lambda: [created.model_dump(mode="json")]):
            result = routes.query_incidents(search="zone B", branch="zaragoza_warehouse", status_filter=None, limit=100, offset=0)
        self.assertEqual(result.total, 1)
        self.assertEqual(result.items[0].id, "51")

    def test_summary_aggregates_lifecycle_and_origin(self):
        row = {
            "id": "1", "title": "Delayed shipment", "description": "Parcel missed its delivery window",
            "origin": "customer", "reporter": "Customer report", "branch": "la_office",
            "category": "carrier_issue", "customer_email": None, "tracking_number": "REF-1",
            "status": "open", "created_at": "2026-01-01T10:00:00+00:00", "updated_at": "2026-01-01T10:00:00+00:00",
            "source": "historical_csv", "historical_id": "old-1",
        }
        with patch.object(routes, "list_incidents", lambda: [row]):
            result = routes.incident_summary()
        self.assertEqual(result.total, 1)
        self.assertEqual(result.open, 1)
        self.assertEqual(result.by_origin["customer"], 1)
        self.assertEqual(result.by_branch["la_office"], 1)

    def test_missing_incident_has_friendly_404(self):
        with patch.object(routes, "get_incident", lambda _id: None):
            with self.assertRaises(HTTPException) as error:
                routes.read_incident("not-found")
        self.assertEqual(error.exception.status_code, 404)
        self.assertIn("couldn\u2019t find", error.exception.detail)


class IncidentSeedTest(unittest.TestCase):
    def test_csv_seed_marks_customer_origin_and_is_idempotent(self):
        csv_text = "incident_id,date,country,customer_type,tracking_number,carrier,category,description,status,customer_email,satisfaction_score\nold-1,2026-01-02,US,CONSUMER,TRACK123,UPS,DELAYED_DELIVERY,Parcel arrived late,OPEN,customer@example.test,\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "incidents.csv"
            source.write_text(csv_text, encoding="utf-8")
            captured = []
            def insert(records):
                captured.extend(records)
                return len(records)
            with patch("scripts.seed_incidents.seed_incidents", insert):
                count = seed_csv(source)
        self.assertEqual(count, 1)
        self.assertEqual(captured[0]["origin"], "customer")
        self.assertEqual(captured[0]["source"], "historical_csv")
        self.assertEqual(captured[0]["status"], "open")
        self.assertEqual(captured[0]["branch"], "la_office")  # US → la_office
        self.assertEqual(captured[0]["category"], "carrier_issue")  # DELAYED_DELIVERY → carrier_issue


if __name__ == "__main__":
    unittest.main()
