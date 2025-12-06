// src/components/Dashboard.jsx
import { useMemo } from "react";
import { motion } from "framer-motion";
import { Activity, AlertTriangle, TrendingUp, ArrowLeft } from "lucide-react";
import { Button } from "./ui/Button";
import { Card } from "./ui/Card";
import RealTimeChart from "./RealTimeChart";
import RiskMetrics from "./RiskMetrics";
import TransactionList from "./TransactionList";

export default function Dashboard({
  onBack,
  summary,
  rows,
  file,
  threshold,
  histogramUrl,
  loadingPredict,
  error,
  onFileChange,
  onUpload,
  onHistogram,
  onThresholdChange,
  onDownloadCSV,
}) {
  const stats = useMemo(() => {
    if (!summary) {
      return {
        totalTransactions: 0,
        anomaliesDetected: 0,
        riskScore: 0,
        avgResponseTime: 0,
      };
    }

    const avgRisk =
      rows && rows.length
        ? rows.reduce(
            (acc, r) =>
              acc + (Number(r.final_risk_score ?? r.risk_score ?? 0) || 0),
            0
          ) / rows.length
        : 0;

    return {
      totalTransactions: summary.total,
      anomaliesDetected: summary.high, // treat High band as anomalies
      riskScore: Number(avgRisk.toFixed(1)),
      avgResponseTime: 87, // static for now
    };
  }, [summary, rows]);

  return (
    <section className="pt-24 pb-12 px-4 min-h-screen bg-slate-950">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center justify-between mb-8"
        >
          <div>
            <Button variant="ghost" onClick={onBack} className="mb-4">
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>
            <h1 className="text-4xl font-bold mb-2 text-white">
              Transaction Monitor
            </h1>
            <p className="text-slate-400">
              Real-time DeFi transaction analysis and anomaly detection
            </p>
          </div>
        </motion.div>

        {/* Upload + controls */}
        <Card className="mb-8 bg-slate-900/70 border-slate-800 p-6">
          <h2 className="text-xl font-semibold mb-4 text-white">
            1. Upload &amp; Score Transactions
          </h2>

          <form
            onSubmit={onUpload}
            className="flex flex-col md:flex-row gap-4 items-center"
          >
            <input
              type="file"
              accept=".csv"
              onChange={onFileChange}
              className="text-sm text-slate-200"
            />
            <Button type="submit" disabled={loadingPredict}>
              {loadingPredict ? "Analyzing..." : "Analyze"}
            </Button>
            {file && (
              <span className="text-xs text-slate-400 truncate max-w-xs">
                Selected: {file.name}
              </span>
            )}
          </form>

          <div className="flex flex-wrap gap-4 items-center mt-4">
            <label className="text-sm text-slate-300 flex items-center gap-2">
              Alert threshold:
              <input
                type="number"
                min={0}
                max={100}
                value={threshold}
                onChange={(e) =>
                  onThresholdChange(Number(e.target.value) || 0)
                }
                className="w-20 bg-slate-950 border border-slate-700 rounded px-2 py-1 text-sm text-slate-100"
              />
            </label>

            <Button type="button" variant="outline" onClick={onHistogram}>
              Show Risk Histogram
            </Button>

            <Button type="button" variant="outline" onClick={onDownloadCSV}>
              Download full CSV
            </Button>
          </div>

          <p className="mt-3 text-xs text-slate-400">
            CSV must include <code>wallet</code> and matching ML features{" "}
            <code>f1..f166</code>.
          </p>

          {error && (
            <p className="mt-3 text-sm text-red-400">
              {error}
            </p>
          )}
        </Card>

        {/* Optional histogram */}
        {histogramUrl && (
          <Card className="mb-8 bg-slate-900/70 border-slate-800 p-6">
            <h2 className="text-lg font-semibold mb-4 text-white">
              Risk Distribution Histogram
            </h2>
            <img
              src={histogramUrl}
              alt="Risk histogram"
              className="w-full max-h-80 object-contain rounded-lg border border-slate-800"
            />
          </Card>
        )}

        {/* Key metrics */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
          className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8"
        >
          {[
            {
              label: "Total Transactions",
              value: stats.totalTransactions.toLocaleString(),
              icon: Activity,
              color: "from-sky-500 to-blue-600",
            },
            {
              label: "High-risk (alerts)",
              value: stats.anomaliesDetected,
              icon: AlertTriangle,
              color: "from-orange-500 to-red-600",
            },
            {
              label: "Average Risk Score",
              value: stats.riskScore,
              icon: TrendingUp,
              color: "from-emerald-400 to-cyan-500",
            },
            {
              label: "Response Time (ms)",
              value: `${stats.avgResponseTime}ms`,
              icon: Activity,
              color: "from-green-500 to-emerald-600",
            },
          ].map((metric) => {
            const Icon = metric.icon;
            return (
              <motion.div key={metric.label} whileHover={{ y: -5 }}>
                <Card className="bg-gradient-to-br from-slate-950 to-slate-900/70 border-slate-800/60 p-6 hover:border-sky-500/60 transition">
                  <div className="flex items-start justify-between">
                    <div>
                      <p className="text-slate-400 text-sm mb-2">
                        {metric.label}
                      </p>
                      <p className="text-3xl font-bold text-white">
                        {metric.value}
                      </p>
                    </div>
                    <div
                      className={`p-3 bg-gradient-to-br ${metric.color} rounded-lg`}
                    >
                      <Icon className="w-5 h-5 text-white" />
                    </div>
                  </div>
                </Card>
              </motion.div>
            );
          })}
        </motion.div>

        {/* Charts + risk metrics */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="lg:col-span-2"
          >
            <RealTimeChart rows={rows} />
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
          >
            <RiskMetrics summary={summary} />
          </motion.div>
        </div>

        {/* Transactions table */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
        >
          <TransactionList rows={rows} />
        </motion.div>
      </div>
    </section>
  );
}
