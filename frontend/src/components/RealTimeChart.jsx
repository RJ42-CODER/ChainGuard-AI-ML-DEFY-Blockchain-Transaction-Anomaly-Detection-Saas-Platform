import { motion } from "framer-motion";
import { Card } from "./ui/Card";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

export default function RealTimeChart({ rows = [] }) {
  // super simple bucketing by index – you can improve later
  const chartData = rows.slice(0, 40).map((r, i) => ({
    idx: i + 1,
    risk: Number(r.final_risk_score ?? r.risk_score ?? 0) || 0,
  }));

  return (
    <Card className="bg-gradient-to-br from-slate-950 to-slate-900/70 border-slate-800/60 p-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <h3 className="text-lg font-bold mb-6 text-white">
          Risk Score Trend (first 40 txs)
        </h3>

        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={chartData}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="rgba(148,163,184,0.2)"
            />
            <XAxis
              dataKey="idx"
              stroke="rgba(148,163,184,0.7)"
              style={{ fontSize: "12px" }}
            />
            <YAxis
              stroke="rgba(148,163,184,0.7)"
              style={{ fontSize: "12px" }}
              domain={[0, 100]}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "rgba(15,23,42,0.95)",
                border: "1px solid rgba(56,189,248,0.4)",
                borderRadius: 8,
                color: "white",
              }}
            />
            <Line
              type="monotone"
              dataKey="risk"
              stroke="rgba(34,197,94,0.9)"
              strokeWidth={2}
              dot={false}
              name="Risk score"
            />
          </LineChart>
        </ResponsiveContainer>
      </motion.div>
    </Card>
  );
}
