import { useState, useMemo } from "react";
import Dashboard from "./components/Dashboard.jsx";
import "./App.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

function App() {
  const [view, setView] = useState("landing"); // 'landing' | 'blog' | 'dashboard'

  const [file, setFile] = useState(null);
  const [rows, setRows] = useState([]);
  const [loadingPredict, setLoadingPredict] = useState(false);
  const [error, setError] = useState("");
  const [histogramUrl, setHistogramUrl] = useState(null);
  const [threshold, setThreshold] = useState(70);

  // ---- shared handlers ----

  const handleFileChange = (e) => {
    setFile(e.target.files?.[0] ?? null);
    setRows([]);
    setHistogramUrl(null);
    setError("");
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please choose a CSV file.");
      return;
    }

    console.log("Uploading file:", file.name);
    setLoadingPredict(true);
    setError("");
    setRows([]);
    setHistogramUrl(null);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const url = `${API_BASE}/predict`;
      console.log("POST", url);

      const res = await fetch(url, {
        method: "POST",
        body: formData,
      });

      console.log("Response status:", res.status);

      const text = await res.text();
      console.log("Raw response text length:", text.length);

      let data;
      try {
        data = JSON.parse(text);
      } catch (parseErr) {
        console.error("Failed to parse JSON:", parseErr);
        setError("Frontend could not parse JSON from /predict");
        return;
      }

      if (!Array.isArray(data)) {
        if (data.error) setError(data.error);
        else if (data.detail) setError(data.detail);
        else setError("API returned unexpected object, see console.");
        return;
      }

      setRows(data);
      console.log("Rows length:", data.length);

      // when analysis succeeds, go to dashboard
      setView("dashboard");
    } catch (err) {
      console.error("Upload error:", err);
      setError(err.message || "Failed to call /predict");
    } finally {
      setLoadingPredict(false);
    }
  };

  const handleHistogram = async () => {
    if (!file) {
      setError("Please choose a CSV file.");
      return;
    }

    setError("");
    setHistogramUrl(null);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const res = await fetch(
        `${API_BASE}/histogram?threshold=${encodeURIComponent(threshold)}`,
        { method: "POST", body: formData }
      );

      if (!res.ok) {
        const text = await res.text();
        throw new Error(`Histogram error: ${res.status} ${text}`);
      }

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      setHistogramUrl(url);
    } catch (err) {
      console.error(err);
      setError(err.message || "Failed to fetch histogram");
    }
  };

  const downloadCSV = () => {
    if (!rows || rows.length === 0) return;

    const header = Object.keys(rows[0]).join(",");
    const csvRows = rows.map((row) =>
      Object.values(row)
        .map((v) => (v === null ? "" : v))
        .join(",")
    );

    const csvContent = [header, ...csvRows].join("\n");
    const blob = new Blob([csvContent], { type: "text/csv" });
    const url = URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = url;
    a.download = "chainGuard_risk_report.csv";
    a.click();

    URL.revokeObjectURL(url);
  };

  const summary = useMemo(() => {
    if (!rows.length) return null;

    let low = 0;
    let medium = 0;
    let high = 0;
    let alerts = 0;

    for (const r of rows) {
      const band = r.risk_band;
      if (band === "Low") low++;
      else if (band === "Medium") medium++;
      else if (band === "High") high++;

      if (r.alert_tx_hash) alerts++;
    }

    return { low, medium, high, alerts, total: rows.length };
  }, [rows]);

  const hasResults = rows.length > 0;

  return (
    <div className="app-shell">
      <TopBar currentView={view} onNavigate={setView} hasResults={hasResults} />

      {view === "landing" && (
        <LandingPage
          onGetStarted={() => setView("dashboard")}
          summary={summary}
        />
      )}

      {view === "blog" && <BlogPage />}

      {view === "dashboard" && (
        <Dashboard
          onBack={() => setView("landing")}
          summary={summary}
          rows={rows}
          file={file}
          threshold={threshold}
          histogramUrl={histogramUrl}
          loadingPredict={loadingPredict}
          error={error}
          onFileChange={handleFileChange}
          onUpload={handleUpload}
          onHistogram={handleHistogram}
          onThresholdChange={setThreshold}
          onDownloadCSV={downloadCSV}
        />
      )}
    </div>
  );
}

/* ---------- Layout components ---------- */

function TopBar({ currentView, onNavigate, hasResults }) {
  return (
    <header className="topbar">
      {/* Left: logo */}
      <div className="topbar-left">
        <div className="logo-circle">CG</div>
        <div className="logo-text">
          <span className="logo-title">ChainGuard</span>
          <span className="logo-sub">DeFi Transaction Radar</span>
        </div>
      </div>

      {/* Center: nav */}
      <div className="topbar-center">
        <nav className="topbar-nav">
          <button
            className={`nav-link ${currentView === "landing" ? "active" : ""}`}
            onClick={() => onNavigate("landing")}
          >
            Home
          </button>

          <button
            className={`nav-link ${currentView === "blog" ? "active" : ""}`}
            onClick={() => onNavigate("blog")}
          >
            Blog
          </button>

          <button
            className={`nav-link ${
              currentView === "dashboard" ? "active" : ""
            }`}
            onClick={() => {
              if (!hasResults) {
                alert(
                  "Please upload and analyze a CSV file from the homepage before opening the dashboard."
                );
                return;
              }
              onNavigate("dashboard");
            }}
          >
            Dashboard
          </button>
        </nav>
      </div>
    </header>
  );
}

/* ---------- Landing Page ---------- */

function LandingPage({ onGetStarted, summary }) {
  return (
    <main className="min-h-screen bg-linear-to-b from-slate-950 via-slate-950 to-black text-white">
      {/* HERO SECTION */}
      <section className="relative overflow-hidden pt-28 pb-20">
        {/* soft glows in background */}
        <div className="pointer-events-none absolute inset-0 overflow-hidden">
          <div className="absolute -left-32 top-0 h-80 w-80 rounded-full bg-sky-500/10 blur-3xl" />
          <div className="absolute -right-32 bottom-0 h-80 w-80 rounded-full bg-cyan-500/10 blur-3xl" />
        </div>

        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          {/* badge */}
          <div className="inline-flex items-center gap-2 rounded-full border border-sky-500/40 bg-sky-500/10 px-4 py-2 text-sm text-sky-300">
            <span>🚀 AI-Powered Blockchain Security</span>
          </div>

          {/* title + copy */}
          <div className="mt-8 max-w-3xl mx-auto">
            <h1 className="text-3xl md:text-5xl lg:text-6xl font-bold leading-tight ">
              Detect DeFi{" "}
              <span className="bg-linear-to-r from-sky-400 via-blue-500 to-cyan-400 bg-clip-text text-transparent">
                Transaction Anomalies
              </span>{" "}
              in Real-Time
            </h1>

            <p className="mt-6 text-lg md:text-xl text-slate-300 max-w-2xl">
              ChainGuard uses advanced machine learning to identify fraudulent
              and anomalous blockchain transactions, protecting your DeFi
              ecosystem with military-grade security.
            </p>
          </div>

          {/* CTA buttons */}
          <div className="mt-10 flex flex-col sm:flex-row justify-center items-center gap-4">
            <button
              onClick={onGetStarted}
              className="inline-flex items-center justify-center rounded-full bg-linear-to-r from-sky-500 to-cyan-500 px-8 py-3 text-lg font-semibold text-white shadow-lg shadow-sky-500/30 hover:opacity-90 transition"
            >
              Launch Dashboard
              <span className="ml-2 text-xl">↗</span>
            </button>

            <button className="inline-flex items-center justify-center rounded-full border border-slate-700 bg-slate-900/60 px-8 py-3 text-lg font-semibold text-slate-100 hover:bg-slate-800 transition">
              Watch Demo
            </button>
          </div>

          {/* marketing stats strip */}
          <div className="mt-16 max-w-5xl mx-auto grid grid-cols-1 sm:grid-cols-3 gap-10 pt-10 text-center">
            <div className="text-center sm:text-left">
              <div className="text-3xl md:text-4xl font-bold text-sky-400">
                2.5M+
              </div>
              <div className="mt-2 text-sm text-slate-400">
                Transactions Monitored
              </div>
            </div>
            <div className="text-center">
              <div className="text-3xl md:text-4xl font-bold text-sky-400">
                99.7%
              </div>
              <div className="mt-2 text-sm text-slate-400">
                Detection Accuracy
              </div>
            </div>
            <div className="text-center sm:text-right">
              <div className="text-3xl md:text-4xl font-bold text-sky-400">
                &lt;100ms
              </div>
              <div className="mt-2 text-sm text-slate-400">
                Response Time
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* FEATURES GRID */}
      <section className="py-16 border-t border-slate-900/60 bg-slate-950/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-14">
            <h2 className="text-3xl md:text-4xl font-bold">
              Powerful Features for{" "}
              <span className="bg-linear-to-r from-sky-400 to-cyan-400 bg-clip-text text-transparent">
                DeFi Security
              </span>
            </h2>
            <p className="mt-4 text-slate-400 max-w-2xl mx-auto">
              Comprehensive tools to monitor, analyze, and protect your
              blockchain transactions.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              {
                title: "Advanced ML Models",
                desc: "State-of-the-art machine learning algorithms for detecting fraudulent patterns.",
                color: "from-pink-500 to-purple-500",
              },
              {
                title: "Real-Time Detection",
                desc: "Sub-100ms response time for instant transaction analysis.",
                color: "from-yellow-400 to-orange-500",
              },
              {
                title: "Enterprise Security",
                desc: "Military-grade encryption and compliance with DeFi standards.",
                color: "from-emerald-400 to-green-500",
              },
              {
                title: "Live Monitoring",
                desc: "Real-time dashboard with comprehensive transaction insights.",
                color: "from-sky-400 to-cyan-400",
              },
              {
                title: "Risk Scoring",
                desc: "99.7% accuracy risk classification system.",
                color: "from-red-500 to-rose-500",
              },
              {
                title: "Privacy First",
                desc: "Pseudonymous transaction analysis protecting user identity.",
                color: "from-indigo-500 to-purple-500",
              },
            ].map((f) => (
              <div
                key={f.title}
                className="group rounded-3xl border border-slate-800 bg-slate-900/70 p-7 shadow-[0_0_40px_rgba(15,23,42,0.7)] hover:border-sky-500/60 transition"
              >
                <div
                  className={`mb-4 inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br ${f.color}`}
                >
                  <span className="text-xl text-white">◆</span>
                </div>
                <h3 className="text-lg font-semibold mb-2">{f.title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed">
                  {f.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="border-t border-slate-900 bg-black py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-sky-500">
              <span className="text-lg font-bold text-white">CG</span>
            </div>
            <span className="font-semibold text-slate-100">ChainGuard</span>
          </div>

          <div className="flex flex-wrap gap-8 text-sm text-slate-400">
            <div>
              <p className="font-semibold text-slate-200 mb-2">Product</p>
              <p>Features</p>
              <p>Pricing</p>
            </div>
            <div>
              <p className="font-semibold text-slate-200 mb-2">Company</p>
              <p>About</p>
              <p>Blog</p>
            </div>
            <div>
              <p className="font-semibold text-slate-200 mb-2">Legal</p>
              <p>Privacy</p>
              <p>Terms</p>
            </div>
            <div>
              <p className="font-semibold text-slate-200 mb-2">Social</p>
              <p>Twitter</p>
              <p>Discord</p>
            </div>
          </div>
        </div>

        <p className="mt-8 text-center text-xs text-slate-500">
          © 2025 ChainGuard. All rights reserved.
        </p>
      </footer>
    </main>
  );
}

/* ---------- Blog Page (docs-style) ---------- */

function BlogPage() {
  return (
    <main className="min-h-screen bg-slate-950 text-slate-50 py-20">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <h1 className="text-3xl md:text-4xl font-bold mb-4">
          How ChainGuard Scores Your Transactions
        </h1>
        <p className="text-slate-300 mb-8">
          This page gives a high-level overview of how the risk model works and
          what CSV format is expected when you upload data to the dashboard.
        </p>

        <section className="mb-10">
          <h2 className="text-2xl font-semibold mb-3">Model overview</h2>
          <ul className="list-disc list-inside text-slate-300 space-y-2">
            <li>
              Each row in your CSV represents a single on-chain transaction or
              wallet-level feature vector.
            </li>
            <li>
              The model outputs a continuous risk score from <strong>0–100</strong>,
              where higher values indicate more anomalous behavior.
            </li>
            <li>
              Scores are bucketed into bands: <strong>Low</strong>,{" "}
              <strong>Medium</strong>, and <strong>High</strong> risk.
            </li>
            <li>
              Transactions above your chosen threshold are surfaced as{" "}
              <strong>alerts</strong> in the dashboard.
            </li>
          </ul>
        </section>

        <section className="mb-10">
          <h2 className="text-2xl font-semibold mb-3">Required CSV format</h2>
          <p className="text-slate-300 mb-3">
            Your file must be a valid <code>.csv</code> with a header row. At
            minimum we expect:
          </p>
          <ul className="list-disc list-inside text-slate-300 space-y-2">
            <li>
              <code>tx_hash</code> – unique transaction identifier (string)
            </li>
            <li>
              <code>wallet_address</code> – address or account ID (string)
            </li>
            <li>
              <code>timestamp</code> – ISO-8601 or UNIX timestamp
            </li>
            <li>
              <code>amount</code> – numeric value of the transfer
            </li>
            <li>
              One or more feature columns, e.g.{" "}
              <code>feature_1, feature_2, ...</code>, which match the features
              the model was trained on.
            </li>
          </ul>
          <p className="text-slate-400 mt-3">
            Extra columns are ignored safely. Missing required columns will
            cause the API to return an error.
          </p>
        </section>

        <section className="mb-10">
          <h2 className="text-2xl font-semibold mb-3">Alert threshold</h2>
          <p className="text-slate-300">
            On the dashboard you can adjust the alert threshold (default{" "}
            <strong>70</strong>). Only transactions with a risk score above
            this value are counted as high-risk alerts and highlighted in the
            histogram and table.
          </p>
        </section>

        <p className="text-slate-400 text-sm">
          If you want to integrate ChainGuard with a live pipeline, you can
          reuse the same CSV schema for batch jobs or streaming adapters.
        </p>
      </div>
    </main>
  );
}

/* ---------- (Optional) Summary item helper ---------- */

function SummaryItem({ label, value }) {
  return (
    <div className="summary-item">
      <div className="summary-value">{value}</div>
      <div className="summary-label">{label}</div>
    </div>
  );
}

export default App;
