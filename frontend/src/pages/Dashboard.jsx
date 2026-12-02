import { Activity, CheckCircle2, ClipboardList, FolderKanban, Timer } from "lucide-react";
import { Link } from "react-router-dom";

import { Empty, ErrorMessage, Loading } from "../components/Feedback";
import { useResource } from "../hooks/useResource";

const cards = [
  { key: "total_projects", label: "Total projects", icon: FolderKanban, color: "bg-blue-50 text-blue-700" },
  { key: "active_projects", label: "Active projects", icon: Activity, color: "bg-violet-50 text-violet-700" },
  { key: "total_tasks", label: "Total tasks", icon: ClipboardList, color: "bg-cyan-50 text-cyan-800" },
  { key: "completed_tasks", label: "Completed tasks", icon: CheckCircle2, color: "bg-emerald-50 text-emerald-700" },
  { key: "pending_tasks", label: "Pending tasks", icon: Timer, color: "bg-amber-50 text-amber-800" },
];

export default function Dashboard() {
  const stats = useResource("/dashboard/stats");
  const data = stats.data;
  const completion = data?.total_tasks ? Math.round(data.completed_tasks / data.total_tasks * 100) : 0;
  const activity = data?.total_projects ? Math.round(data.active_projects / data.total_projects * 100) : 0;

  return (
    <>
      <header className="page-header">
        <h1 className="page-title">Dashboard</h1>
        <Link className="button button-primary" to="/projects"><FolderKanban size={17} aria-hidden="true" /> View projects</Link>
      </header>
      {stats.loading && <Loading label="Loading dashboard…" />}
      <ErrorMessage message={stats.error} retry={stats.reload} />
      {data && (
        <>
          <section aria-label="Workspace statistics" className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-5">
            {cards.map(({ key, label, icon: Icon, color }) => (
              <article className="panel grid gap-3 p-4 sm:p-5" key={key}>
                <span className={`grid size-10 place-items-center rounded-xl ${color}`}><Icon size={20} aria-hidden="true" /></span>
                <div>
                  <p className="text-3xl font-semibold tabular-nums tracking-tight">{data[key].toLocaleString()}</p>
                  <h2 className="mt-1 text-sm font-medium text-muted">{label}</h2>
                </div>
              </article>
            ))}
          </section>
          {data.total_projects === 0 ? (
            <Empty title="No projects to report" action={<Link to="/projects" className="button button-secondary">Open projects</Link>}>
              Create a project to start tracking work.
            </Empty>
          ) : (
            <div className="grid gap-4 lg:grid-cols-2">
              <section className="panel p-5 sm:p-6">
                <h2 className="section-title">Task completion</h2>
                <div className="mt-5 flex flex-wrap items-center gap-5">
                  <div className="grid size-26 place-items-center rounded-full"
                    style={{ background: `conic-gradient(#167c70 ${completion}%, #e7eef4 0)` }}>
                    <div className="grid size-20 place-items-center rounded-full bg-white text-xl font-semibold">{completion}%</div>
                  </div>
                  <p className="text-sm text-muted">{data.completed_tasks} of {data.total_tasks} tasks completed</p>
                </div>
              </section>
              <section className="panel p-5 sm:p-6">
                <h2 className="section-title">Project activity</h2>
                <div className="mt-7">
                  <p className="mb-2 text-sm text-muted">{data.active_projects} of {data.total_projects} projects have pending work</p>
                  <progress className="activity-progress" max="100" value={activity} aria-label="Percent of projects with pending work" />
                </div>
              </section>
            </div>
          )}
        </>
      )}
    </>
  );
}
