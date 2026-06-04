import { CROPS, CROP_WEIGHTS } from "@/lib/crops";

export default function AboutPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <h1 className="mb-2 text-2xl font-bold text-primary">Methodology</h1>
      <p className="mb-8 text-sm text-gray-500">How AgriSignal quantifies agricultural market risk</p>

      <section className="mb-10 rounded-xl border border-border bg-card p-6 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-primary">About AgriSignal</h2>
        <p className="leading-relaxed text-gray-700">
          AgriSignal applies quantitative finance research methods to East African agricultural
          markets, treating weather as a leading indicator for commodity supply shocks and price
          movements. By combining hyperlocal forecast data with statistical baselines and econometric
          price models, the platform delivers actionable intelligence for Kenya&apos;s export crop
          sector - tea, coffee, cut flowers, avocado, French beans, and macadamia.
        </p>
      </section>

      <section className="mb-10 rounded-xl border border-border bg-card p-6 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-primary">Risk Model Architecture</h2>
        <ol className="list-decimal space-y-3 pl-5 text-gray-700">
          <li>
            <strong>Historical Baseline</strong> - 30-day archive from Open-Meteo computes mean and
            standard deviation for rainfall, temperature, and wind at each county coordinate.
          </li>
          <li>
            <strong>Z-Score Normalization</strong> - Each forecast day&apos;s drought, temperature,
            wind, and flood factors are expressed as Z-scores relative to the baseline, clamped to
            [-3, +3] and mapped to 0-100.
          </li>
          <li>
            <strong>Weighted Composite SRI</strong> - Crop-specific factor weights produce a Supply
            Risk Index (0-100) time series over 7 forecast days.
          </li>
          <li>
            <strong>Logistics Risk (LRI)</strong> - Hourly precipitation intensity and wind
            disruption scores combine into a transport/handling risk index.
          </li>
          <li>
            <strong>Price Signal (OLS)</strong> - Weekly regression fits lagged SRI against
            7-day-forward commodity price changes; R2 drives confidence.
          </li>
          <li>
            <strong>Cold-Start Proxy</strong> - When regression coefficients are unavailable, a
            linear SRI-to-price proxy is used at 40% confidence.
          </li>
        </ol>
      </section>

      <section className="mb-10 rounded-xl border border-border bg-card p-6 shadow-sm">
        <h2 className="mb-4 text-lg font-semibold text-primary">Factor Weights by Crop</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-border bg-background">
                <th className="px-4 py-3 font-semibold text-primary">Crop</th>
                <th className="px-4 py-3 font-semibold">Drought</th>
                <th className="px-4 py-3 font-semibold">Temperature</th>
                <th className="px-4 py-3 font-semibold">Wind</th>
                <th className="px-4 py-3 font-semibold">Flood</th>
              </tr>
            </thead>
            <tbody>
              {CROPS.map((crop) => {
                const w = CROP_WEIGHTS[crop] || {};
                return (
                  <tr key={crop} className="border-b border-border">
                    <td className="px-4 py-3 font-medium">{crop}</td>
                    <td className="px-4 py-3">{(w.drought * 100).toFixed(0)}%</td>
                    <td className="px-4 py-3">{(w.temp * 100).toFixed(0)}%</td>
                    <td className="px-4 py-3">{(w.wind * 100).toFixed(0)}%</td>
                    <td className="px-4 py-3">{(w.flood * 100).toFixed(0)}%</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mb-10 rounded-xl border border-border bg-card p-6 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-primary">Data Sources</h2>
        <ul className="list-disc space-y-2 pl-5 text-gray-700">
          <li>
            <strong>WeatherAI API</strong> - Real-time conditions, 7-day forecasts, hourly data,
            AI summaries, and tree canopy analysis (server-side only).
          </li>
          <li>
            <strong>Open-Meteo Historical Archive</strong> - 30-day baseline statistics for
            Z-score normalization.
          </li>
          <li>
            <strong>Commodity Prices</strong> - Historical USD price series stored in Supabase
            (seeded with synthetic data for regression cold-start).
          </li>
        </ul>
      </section>

      <section className="rounded-xl border border-border bg-card p-6 shadow-sm">
        <h2 className="mb-6 text-lg font-semibold text-primary">Data Flow</h2>
        <div className="space-y-4 font-mono text-xs sm:text-sm">
          <FlowRow from="Open-Meteo 30d Archive" to="Z-score Baseline" />
          <FlowRow from="WeatherAI Forecast" to="Factor Scoring" />
          <FlowRow from="Z-score Baseline" to="Factor Scoring" />
          <FlowRow from="Factor Scoring" to="SRI / LRI Composite" />
          <FlowRow from="SRI + Price History" to="OLS Regression" />
          <FlowRow from="OLS Regression" to="Price Signal + Confidence" />
          <FlowRow from="All outputs" to="Frontend Visualizations" />
        </div>
      </section>
    </div>
  );
}

function FlowRow({ from, to }: { from: string; to: string }) {
  return (
    <div className="flex flex-col items-center gap-1 sm:flex-row sm:gap-4">
      <div className="rounded-lg border border-primary/30 bg-primary/5 px-4 py-2 text-center text-primary">
        {from}
      </div>
      <span className="text-accent">-&gt;</span>
      <div className="rounded-lg border border-secondary/30 bg-secondary/5 px-4 py-2 text-center text-secondary">
        {to}
      </div>
    </div>
  );
}
