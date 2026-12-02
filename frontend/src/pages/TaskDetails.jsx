import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ErrorMessage, Loading } from "../components/Feedback";
import TaskAttachments from "../components/TaskAttachments";
import TaskBadge, { statuses } from "../components/TaskBadge";
import { useAuth } from "../context/AuthContext";
import { useResource } from "../hooks/useResource";
import { useSubmit } from "../hooks/useSubmit";

function TaskView({ initialTask }) {
  const { request, user } = useAuth();
  const [task, setTask] = useState(initialTask);
  const [status, setStatus] = useState(initialTask.status);
  const [notice, setNotice] = useState("");
  const submission = useSubmit();
  const members = useResource(`/projects/${task.project_id}/members`);
  const assignee = members.data?.find((member) => member.user_id === task.assignee_id);

  function saveStatus(event) {
    event.preventDefault();
    setNotice("");
    submission.run(async () => {
      const updated = await request(`/tasks/${task.id}`, { method: "PATCH", data: { status } });
      setTask(updated);
      setStatus(updated.status);
      setNotice("Status updated.");
    });
  }

  const canUpdate = user.id === task.created_by || user.id === task.assignee_id;
  const incomplete = status === "Completed" && (!task.assignee_id || !task.description?.trim());

  return (
    <>
      <Link className="text-link justify-self-start text-sm" to={`/projects/${task.project_id}`}>Back to project</Link>
      <header className="grid gap-3">
        <h1 className="page-title break-words">{task.title}</h1>
        <div className="flex flex-wrap gap-2"><TaskBadge value={task.status} /><TaskBadge value={task.priority} /></div>
      </header>
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_22rem]">
        <section className="panel grid gap-5 p-5 sm:p-6">
          <div>
            <h2 className="section-title">Description</h2>
            <p className="mt-2 whitespace-pre-wrap break-words text-muted">{task.description || "No description provided."}</p>
          </div>
          <dl className="grid gap-4 border-t border-line pt-5 sm:grid-cols-2">
            <div>
              <dt className="text-sm font-semibold">Assignee</dt>
              <dd className="mt-1 break-words text-muted">{assignee?.name ?? (task.assignee_id ? `User ID ${task.assignee_id}` : "Unassigned")}</dd>
            </div>
            <div>
              <dt className="text-sm font-semibold">Due date</dt>
              <dd className="mt-1 text-muted">
                {task.due_date ? new Date(task.due_date).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "No due date"}
              </dd>
            </div>
          </dl>
        </section>
        <form className="panel grid gap-4 p-5 sm:p-6" onSubmit={saveStatus}>
          <h2 className="section-title">Update status</h2>
          <ErrorMessage message={submission.error} />
          {notice && <p className="text-sm font-semibold text-accent" role="status">{notice}</p>}
          <label className="field">Status
            <select className="input" value={status} disabled={submission.busy}
              onChange={(event) => { setStatus(event.target.value); setNotice(""); submission.clearError(); }}>
              {statuses.map((item) => <option key={item}>{item}</option>)}
            </select>
          </label>
          {!canUpdate && <p className="text-sm text-muted">The task creator or assignee can change its status.</p>}
          {incomplete && <p className="text-sm text-muted">Completion requires an assignee, a title, and a description.</p>}
          <button className="button button-primary justify-self-start" disabled={status === task.status || submission.busy}>
            {submission.busy ? "Saving…" : "Save status"}
          </button>
        </form>
      </div>
      <TaskAttachments taskId={task.id} canUpdate={canUpdate} />
    </>
  );
}

export default function TaskDetails() {
  const { taskId } = useParams();
  const task = useResource(`/tasks/${encodeURIComponent(taskId)}`);

  return (
    <>
      {task.loading && <Loading label="Loading task…" />}
      <ErrorMessage message={task.error} retry={task.reload} />
      {task.error && <Link className="text-link justify-self-start text-sm" to="/projects">Back to projects</Link>}
      {task.data && <TaskView key={task.data.id} initialTask={task.data} />}
    </>
  );
}
