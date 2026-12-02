import { useState } from "react";
import { Activity, ClipboardList, ListTodo, UsersRound } from "lucide-react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import CreateTask from "../components/CreateTask";
import { ErrorMessage, Loading } from "../components/Feedback";
import ProjectActivity from "../components/ProjectActivity";
import ProjectMembers from "../components/ProjectMembers";
import TaskList from "../components/TaskList";
import { useAuth } from "../context/AuthContext";
import { useLiveProject } from "../hooks/useLiveProject";
import { useResource } from "../hooks/useResource";

const sections = [
  ["tasks", "Tasks", ListTodo],
  ["members", "Members", UsersRound],
  ["activity", "Activity", Activity],
  ["audit", "Audit log", ClipboardList],
];

function ProjectView({ project }) {
  const { user } = useAuth();
  const members = useResource(`/projects/${project.id}/members`);
  const [params, setParams] = useSearchParams();
  const [showCreate, setShowCreate] = useState(false);
  const [createdTask, setCreatedTask] = useState(null);
  const [revision, setRevision] = useState(0);
  const visibleSections = sections.filter(([id]) => id !== "audit" || user.id === project.owner_id);
  const active = visibleSections.some(([id]) => id === params.get("view")) ? params.get("view") : "tasks";
  const reloadTasks = () => setRevision((value) => value + 1);
  const live = useLiveProject(project.id, () => { reloadTasks(); members.reload(); });
  const owner = members.data?.find((member) => member.user_id === project.owner_id);

  return (
    <>
      <header className="panel grid gap-3 border-t-4 border-t-accent p-5 sm:p-7">
        <div className="page-header">
          <h1 className="page-title break-words">{project.name}</h1>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-canvas px-3 py-1.5 text-sm font-semibold text-muted">
            <span className={`size-2 rounded-full ${live ? "bg-emerald-600" : "bg-slate-400"}`} aria-hidden="true" />
            {live ? "Live updates" : "Live updates offline"}
          </span>
        </div>
        {project.description && <p className="max-w-4xl whitespace-pre-wrap break-words text-muted">{project.description}</p>}
        <p className="text-sm text-muted">Owner · {owner?.name ?? `User #${project.owner_id}`}</p>
      </header>
      <nav aria-label="Project sections" className="flex flex-wrap gap-2 border-b border-line pb-3">
        {visibleSections.map(([id, label, Icon]) => (
          <button key={id} className={`button ${active === id ? "button-primary" : "button-secondary"}`}
            aria-pressed={active === id} onClick={() => setParams(id === "tasks" ? {} : { view: id })}>
            <Icon size={17} aria-hidden="true" /> {label}
          </button>
        ))}
      </nav>
      {createdTask && active === "tasks" && (
        <p className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900" role="status">
          Task created. <Link className="text-link" to={`/tasks/${createdTask.id}`}>View task</Link>
        </p>
      )}
      {active === "tasks" && <TaskList key={revision} projectId={project.id} members={members.data} onCreate={() => setShowCreate(true)} />}
      {active === "members" && <ProjectMembers project={project} members={members} onRemove={reloadTasks} />}
      {(active === "activity" || active === "audit") && (
        <ProjectActivity key={`${active}:${revision}`} projectId={project.id} members={members.data} audit={active === "audit"} />
      )}
      {showCreate && <CreateTask projectId={project.id} members={members.data} close={() => setShowCreate(false)}
        onCreate={(task) => { setCreatedTask(task); setShowCreate(false); reloadTasks(); }} />}
    </>
  );
}

export default function ProjectDetails() {
  const { projectId } = useParams();
  const project = useResource(`/projects/${encodeURIComponent(projectId)}`);

  return (
    <>
      <Link className="text-link justify-self-start text-sm" to="/projects">Projects</Link>
      {project.loading && <Loading label="Loading project…" />}
      <ErrorMessage message={project.error} retry={project.reload} />
      {project.data && <ProjectView key={project.data.id} project={project.data} />}
    </>
  );
}
