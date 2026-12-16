"""Contract tests for incident analysis and metrics-only CSV export."""

import csv
import asyncio
import io
import unittest

from fastapi import HTTPException, UploadFile

from routes.incidents import analyze_incidents, export_incident_analysis


VALID_ROW = "US,UPS,12345678,LOST_PARCEL,Missing parcel,person@example.test,CLOSED,5\n"
CSV_HEADER = (
    "country,carrier,tracking_number,category,description,customer_email,"
    "status,satisfaction_score\n"
)


class IncidentRoutesTest(unittest.TestCase):
    @staticmethod
    def upload(contents: str, filename: str = "incidents.csv") -> UploadFile:
        return UploadFile(filename=filename, file=io.BytesIO(contents.encode("utf-8")))

    def test_analyze_returns_aggregate_report_without_source_data(self):
        report = asyncio.run(analyze_incidents(self.upload(CSV_HEADER + VALID_ROW)))

        self.assertEqual(report["totalRecords"], 1)
        self.assertEqual(report["validRecords"], 1)
        self.assertNotIn("person@example.test", str(report))

    def test_export_is_metrics_only_csv(self):
        response = asyncio.run(export_incident_analysis(self.upload(CSV_HEADER + VALID_ROW)))

        async def response_text():
            chunks = [chunk async for chunk in response.body_iterator]
            return "".join(chunk.decode("utf-8") if isinstance(chunk, bytes) else chunk for chunk in chunks)

        body = asyncio.run(response_text())

        self.assertTrue(response.media_type.startswith("text/csv"))
        self.assertIn("incident_analysis.csv", response.headers["content-disposition"])
        self.assertNotIn("person@example.test", body)
        rows = list(csv.reader(io.StringIO(body)))
        self.assertEqual(rows[0], ["metric", "value"])
        self.assertIn(["total_records", "1"], rows)

    def test_rejects_missing_incident_columns(self):
        with self.assertRaises(HTTPException) as raised:
            asyncio.run(analyze_incidents(self.upload("country,carrier\nUS,UPS\n")))
        self.assertEqual(raised.exception.status_code, 400)

    def test_rejects_non_csv_uploads(self):
        with self.assertRaises(HTTPException) as raised:
            asyncio.run(analyze_incidents(self.upload(CSV_HEADER, "incidents.txt")))
        self.assertEqual(raised.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()