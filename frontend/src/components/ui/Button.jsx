// src/components/ui/Button.jsx
export function Button({ variant = "solid", className = "", ...props }) {
  const base =
    "inline-flex items-center justify-center rounded-full text-sm font-semibold transition focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-sky-500 focus:ring-offset-slate-950 disabled:opacity-60 disabled:cursor-not-allowed";

  const variants = {
    solid: "bg-sky-500 hover:bg-sky-400 text-white px-5 py-2",
    outline:
      "border border-slate-700 bg-transparent hover:bg-slate-900 text-slate-50 px-5 py-2",
    ghost: "bg-transparent hover:bg-slate-900 text-slate-300 px-3 py-1.5",
  };

  return (
    <button
      className={`${base} ${variants[variant] ?? variants.solid} ${className}`}
      {...props}
    />
  );
}
