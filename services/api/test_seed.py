"""Check the installed seed command without modifying the live database."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class SeedCommandTest(unittest.TestCase):
    def test_seed_command_initializes_and_preserves_existing_records(self):
        source = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory(prefix="trackflow-seed-test-") as directory:
            workspace = Path(directory)
            project = workspace / "services" / "api"
            project.mkdir(parents=True)
            workspace_metadata = source.parents[1] / "pyproject.toml"
            if workspace_metadata.is_file():
                shutil.copy2(workspace_metadata, workspace / "pyproject.toml")
            for filename in (
                "pyproject.toml",
                "requirements.txt",
                "main.py",
                "models.py",
                "database.py",
                "seed.py",
                "auth_security.py",
            ):
                shutil.copy2(source / filename, project / filename)
            (project / "routes").mkdir()
            for route_file in (source / "routes").glob("*.py"):
                shutil.copy2(route_file, project / "routes" / route_file.name)
            shared_package = workspace / "shared"
            shared_package.mkdir()
            for filename in ("__init__.py", "incident_validation.py"):
                source_file = source.parents[1] / "shared" / filename
                if source_file.exists():
                    shutil.copy2(source_file, shared_package / filename)

            environment = {
                **os.environ,
                "UV_PROJECT_ENVIRONMENT": str(workspace / ".venv"),
                "UV_PYTHON": sys.executable,
            }

            def run_seed():
                return subprocess.run(
                    ["uv", "run", "seed"],
                    cwd=project,
                    env=environment,
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )

            first_run = run_seed()
            database = project / "data" / "suppliers.json"
            records = json.loads(database.read_text())["_default"]
            self.assertEqual(len(records), 15)
            self.assertIn("Seeded database with 15 suppliers", first_run.stdout)
            self.assertEqual(records["1"]["name"], "UPS Ground")

            records["1"]["notes"] = "Fictional test update that must be preserved."
            database.write_text(json.dumps({"_default": records}))
            before = database.read_bytes()

            second_run = run_seed()
            self.assertIn("Skipping seed.", second_run.stdout)
            self.assertEqual(database.read_bytes(), before)

            for working_directory in (workspace, workspace / "services", project):
                with self.subTest(working_directory=working_directory.relative_to(workspace)):
                    project_run = subprocess.run(
                        ["uv", "run", "seed"],
                        cwd=working_directory,
                        env=environment,
                        capture_output=True,
                        text=True,
                        timeout=120,
                    )
                    self.assertEqual(project_run.returncode, 0, project_run.stderr)
                    self.assertIn("Skipping seed.", project_run.stdout)
                    self.assertEqual(database.read_bytes(), before)

            api_check = subprocess.run(
                ["uv", "run", "python", "-c", "from main import app; assert app.title"],
                cwd=project,
                env=environment,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(api_check.returncode, 0, api_check.stderr)


if __name__ == "__main__":
    unittest.main()
