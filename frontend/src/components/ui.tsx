// Tiny shared UI pieces.
export function Badge({ value }: { value: string }) {
  const colors: Record<string, string> = {
    open: "bg-red-50 text-red-700", assigned: "bg-amber-50 text-amber-700",
    in_progress: "bg-blue-50 text-blue-700", resolved: "bg-emerald-50 text-emerald-700",
    urgent: "bg-red-600 text-white", high: "bg-orange-100 text-orange-800",
    medium: "bg-slate-100 text-slate-700", low: "bg-slate-50 text-slate-500",
    paid: "bg-emerald-50 text-emerald-700", partial: "bg-amber-50 text-amber-700", unpaid: "bg-red-50 text-red-700",
    ready: "bg-emerald-50 text-emerald-700", processing: "bg-blue-50 text-blue-700", failed: "bg-red-50 text-red-700",
  };
  return (
    <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${colors[value] ?? "bg-slate-100 text-slate-700"}`}>
      {value.replace("_", " ")}
    </span>
  );
}

export function Stat({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <div className="card min-w-0">
      <div className="text-xs text-slate-500 sm:text-sm">{label}</div>
      <div className="mt-1 text-lg font-semibold sm:text-2xl">{value}</div>
      {hint && <div className="text-xs text-slate-400">{hint}</div>}
    </div>
  );
}

export function ErrorText({ error }: { error: string }) {
  return error ? <p className="text-sm text-red-600">{error}</p> : null;
}
