import { motion } from "framer-motion";
import { Card } from "./ui/Card";

export default function RiskMetrics({ summary }) {
  const risks = summary
    ? [
        { label: "High Risk", count: summary.high, color: "from-red-500 to-red-600" },
        {
          label: "Medium Risk",
          count: summary.medium,
          color: "from-orange-500 to-orange-600",
        },
        {
          label: "Low Risk",
          count: summary.low,
          color: "from-green-500 to-green-600",
        },
      ]
    : [];

  return (
    <Card className="bg-gradient-to-br from-slate-950 to-slate-900/70 border-slate-800/60 p-6">
      <h3 className="text-lg font-bold mb-6 text-white">Risk Distribution</h3>

      <div className="space-y-4">
        {risks.map((risk, i) => (
          <motion.div
            key={risk.label}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.1 }}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-semibold text-slate-100">
                {risk.label}
              </span>
              <span className="text-lg font-bold text-sky-400">
                {risk.count}
              </span>
            </div>

            <div className="w-full h-2 bg-slate-900 rounded-full overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{
                  width:
                    summary && summary.total
                      ? `${(risk.count / summary.total) * 100}%`
                      : "0%",
                }}
                transition={{ delay: 0.3 + i * 0.1, duration: 0.8 }}
                className={`h-full bg-gradient-to-r ${risk.color} rounded-full`}
              />
            </div>
          </motion.div>
        ))}
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        className="mt-8 p-4 bg-sky-500/10 border border-sky-500/30 rounded-lg"
      >
        <p className="text-sm text-slate-100">
          <span className="font-semibold text-sky-400">Model ROC-AUC:</span>{" "}
          0.97
        </p>
        <p className="text-xs text-slate-400 mt-2">
          From your trained RandomForest on Elliptic dataset.
        </p>
      </motion.div>
    </Card>
  );
}
