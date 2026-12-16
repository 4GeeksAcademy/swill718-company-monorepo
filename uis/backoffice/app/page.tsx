import Link from "next/link";

export default function BackofficeHome() {
  return (
    <main className="workspace">
      <div className="page-heading">
        <div>
          <div className="eyebrow">TRACKFLOW — OPERATIONS</div>
          <h1>Backoffice</h1>
          <p>Internal tools for TrackFlow teams.</p>
        </div>
      </div>
      <section className="directory" aria-labelledby="tools-heading">
        <div className="directory-heading">
          <div>
            <h2 id="tools-heading">Operations tools</h2>
            <p>Analyze incident reports and export aggregate metrics.</p>
          </div>
          <Link className="button primary" href="/incidents">Incident analysis</Link>
        </div>
      </section>
    </main>
  );
}
