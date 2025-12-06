// src/components/BlogPage.jsx
export default function BlogPage() {
  return (
    <main className="app-main">
      <section className="card">
        <h2>How ChainGuard Works</h2>
        <p className="hint">
          ChainGuard takes a batch of on-chain transactions in CSV format,
          computes feature vectors (f1..f166), and feeds them into a trained
          ML model that outputs:
        </p>
        <ul className="hint" style={{ marginTop: "0.5rem" }}>
          <li>• a 0–100 risk score per transaction</li>
          <li>• a risk band: Low / Medium / High</li>
          <li>• optional on-chain alert flags (e.g. suspicious tx hashes)</li>
        </ul>
      </section>

      <section className="card">
        <h2>Required CSV Format</h2>
        <p className="hint">Your CSV must include at least:</p>
        <ul className="hint" style={{ marginTop: "0.5rem" }}>
          <li>• <code>wallet</code> – wallet address</li>
          <li>• <code>txId</code> or <code>txid</code> – transaction identifier</li>
          <li>• <code>f1</code> .. <code>f166</code> – numerical ML features</li>
        </ul>
        <p className="hint" style={{ marginTop: "0.75rem" }}>
          Extra columns are preserved and returned in the scored CSV export.
        </p>
      </section>
    </main>
  );
}
