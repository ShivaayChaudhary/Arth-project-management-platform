export const statuses = ["Todo", "In Progress", "Completed"];
export const priorities = ["Low", "Medium", "High"];

const colors = {
  Todo: "bg-slate-100 text-slate-700",
  "In Progress": "bg-blue-100 text-blue-800",
  Completed: "bg-emerald-100 text-emerald-800",
  Low: "bg-slate-100 text-slate-700",
  Medium: "bg-amber-100 text-amber-900",
  High: "bg-rose-100 text-rose-800",
};

export default function TaskBadge({ value }) {
  return <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold whitespace-nowrap ${colors[value]}`}>{value}</span>;
}
