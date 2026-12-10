import { execSync } from "node:child_process";
import { writeFileSync, unlinkSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { randomUUID } from "node:crypto";

/**
 * API route: POST /incidents/analyze
 *
 * Accepts a CSV file upload, runs the Python analysis engine,
 * and returns JSON results. The uploaded file and any intermediate
 * artifacts are deleted immediately after processing.
 *
 * Sensitive data (customer_email) is handled by the Python script
 * which never prints, logs, or exports it.
 */

export async function POST(request: Request) {
  try {
    const formData = await request.formData();
    const file = formData.get("file");

    if (!file || !(file instanceof File)) {
      return Response.json({ error: "A CSV file is required." }, { status: 400 });
    }

    if (!file.name.endsWith(".csv")) {
      return Response.json({ error: "Only CSV files are accepted." }, { status: 400 });
    }

    // Save uploaded file to a temp location
    const tmpDir = join(process.cwd(), ".tmp", "incidents");
    mkdirSync(tmpDir, { recursive: true });

    const inputPath = join(tmpDir, `${randomUUID()}.csv`);
    const buffer = Buffer.from(await file.arrayBuffer());
    writeFileSync(inputPath, buffer);

    // Locate the Python analyzer
    const analyzerScript = join(process.cwd(), "..", "..", "services", "incident-analysis", "analyze.py");

    // Run the analyzer in JSON mode
    const stdout = execSync(`python "${analyzerScript}" "${inputPath}" --json`, {
      encoding: "utf-8",
      timeout: 30_000,
      maxBuffer: 10 * 1024 * 1024,
    });

    // Clean up temp file
    try { unlinkSync(inputPath); } catch { /* ignore */ }

    // Parse the JSON output
    const report = JSON.parse(stdout.trim());
    return Response.json(report);

  } catch (error) {
    console.error("Incident analysis failed:", error);
    return Response.json(
      { error: error instanceof Error ? error.message : "Analysis failed. Please try again." },
      { status: 500 },
    );
  }
}