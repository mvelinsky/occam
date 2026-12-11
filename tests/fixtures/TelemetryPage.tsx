export function TelemetryPage() {
  return (
    <main>
      <header
        data-occam="page-header"
        title="AI telemetry"
        subtitle="Every model call the platform makes, what it cost, and the work it was made for"
      />

      <div data-occam="hint">
        Every run in the window. Filters apply to every figure below.
      </div>

      <section className="kpi-grid">
        <div className="card">
          <h4>Spend</h4>
          <strong>$1.03</strong>
          <span data-occam="kpi">Every call priced</span>
        </div>
        <div className="card">
          <h4>Runs</h4>
          <strong>3,721</strong>
          <span data-occam="kpi">None failed</span>
        </div>
        <div className="card">
          <h4>Model calls</h4>
          <strong>5,579</strong>
          <span data-occam="kpi">0% rejected by the endpoint</span>
        </div>
        <div className="card">
          <h4>Tokens</h4>
          <strong>2.8M</strong>
          <span data-occam="kpi">0% of input served from cache</span>
        </div>
      </section>

      <section className="charts">
        <div>
          <h3 data-occam="title">By day</h3>
          <p data-occam="subtitle">Runs by the day they started, in UTC</p>
        </div>

        <div>
          <h3 data-occam="title">By operation</h3>
          <p data-occam="subtitle">Select one to filter the page by it</p>
        </div>

        <div>
          <h3 data-occam="title">By model</h3>
          <p data-occam="subtitle">The model the endpoint routed each call to</p>
        </div>
      </section>
    </main>
  );
}
