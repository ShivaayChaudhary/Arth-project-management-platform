import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import CreateTask from "../components/CreateTask";
import { ErrorMessage, Loading } from "../components/Feedback";
import ProjectMembers from "../components/ProjectMembers";
import TaskList from "../components/TaskList";
import { useResource } from "../hooks/useResource";

function ProjectView({ project }) {
  const members = useResource(`/projects/${project.id}/members`);
  const [showCreate, setShowCreate] = useState(false);
  const [createdTask, setCreatedTask] = useState(null);
  const [taskRevision, setTaskRevision] = useState(0);
  const reloadTasks = () => setTaskRevision((revision) => revision + 1);

  return (
    <>
      <header>
        <h1 className="page-title break-words">{project.name}</h1>
        {project.description && <p className="mt-2 max-w-4xl whitespace-pre-wrap break-words text-muted">{project.description}</p>}
      </header>
      {createdTask && (
        <p className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900" role="status">
          Task created. <Link className="text-link" to={`/tasks/${createdTask.id}`}>View task</Link>
        </p>
      )}
      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_19rem]">
        <TaskList key={taskRevision} projectId={project.id} members={members.data} onCreate={() => setShowCreate(true)} />
        <ProjectMembers project={project} members={members} onRemove={reloadTasks} />
      </div>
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
