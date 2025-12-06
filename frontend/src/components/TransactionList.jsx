import { motion } from "framer-motion";
import { Card } from "./ui/Card";
import { AlertTriangle, CheckCircle } from "lucide-react";

function statusColor(status) {
  if (status === "High")
    return "bg-red-500/20 border-red-500/50 text-red-400";
  if (status === "Medium")
    return "bg-orange-500/20 border-orange-500/50 text-orange-400";
  return "bg-green-500/20 border-green-500/50 text-green-400";
}

function statusIcon(status) {
  if (status === "Low") return <CheckCircle className="w-4 h-4" />;
  return <AlertTriangle className="w-4 h-4" />;
}

function shorten(s) {
  if (!s) return "-";
  if (s.length <= 12) return s;
  return `${s.slice(0, 6)}...${s.slice(-4)}`;
}

export default function TransactionList({ rows = [] }) {
  const topRows = rows.slice(0, 20);

  return (
    <Card className="bg-slate-950/90 border-slate-800/60 overflow-hidden">
      <div className="p-6 border-b border-slate-800/60">
        <h2 className="text-xl font-bold text-white">Top Transactions</h2>
        <p className="text-slate-400 text-sm mt-1">
          Highest combined risk scores in this batch
        </p>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="border-b border-slate-800/80 bg-slate-950/80">
            <tr>
              <th className="px-6 py-4 text-left text-sm font-semibold text-slate-300">
                Tx ID
              </th>
              <th className="px-6 py-4 text-left text-sm font-semibold text-slate-300">
                Wallet
              </th>
              <th className="px-6 py-4 text-left text-sm font-semibold text-slate-300">
                Risk Score
              </th>
              <th className="px-6 py-4 text-left text-sm font-semibold text-slate-300">
                Status
              </th>
              <th className="px-6 py-4 text-left text-sm font-semibold text-slate-300">
                Alert
              </th>
            </tr>
          </thead>
          <tbody>
            {topRows.map((r, i) => {
              const band = r.risk_band ?? "Low";
              const score = Number(r.final_risk_score ?? r.risk_score ?? 0);
              return (
                <motion.tr
                  key={r.txId ?? i}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className="border-b border-slate-800/40 hover:bg-slate-900/60 cursor-pointer transition"
                >
                  <td className="px-6 py-4">
                    <code className="text-sm text-sky-400 font-mono">
                      {shorten(r.txId ?? r.txid)}
                    </code>
                  </td>
                  <td className="px-6 py-4 text-sm text-slate-100">
                    {shorten(r.wallet)}
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-full bg-gradient-to-r from-red-500 to-orange-500 flex items-center justify-center text-xs font-bold text-white">
                        {score.toFixed(0)}
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <span
                      className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold border ${statusColor(
                        band
                      )}`}
                    >
                      {statusIcon(band)}
                      {band}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-slate-400 text-sm">
                    {r.alert_tx_hash ? "On-chain alert" : "—"}
                  </td>
                </motion.tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
