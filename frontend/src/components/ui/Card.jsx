// src/components/ui/Card.jsx
export function Card({ className = "", ...props }) {
  return (
    <div
      className={`rounded-2xl border border-slate-800 bg-slate-950/80 shadow-lg ${className}`}
      {...props}
    />
  );
}
