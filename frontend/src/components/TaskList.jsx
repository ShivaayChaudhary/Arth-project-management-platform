import { Filter, Plus } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";

import { useResource } from "../hooks/useResource";
import { Empty, ErrorMessage, Loading } from "./Feedback";
import TaskBadge, { priorities, statuses } from "./TaskBadge";

const limit = 10;
const filterFields = ["search", "status", "priority"];

export default function TaskList({ projectId, onCreate, members }) {
  const [params, setParams] = useSearchParams();
  const search = params.get("search")?.slice(0, 255) ?? "";
  const status = statuses.includes(params.get("status")) ? params.get("status") : "";
  const priority = priorities.includes(params.get("priority")) ? params.get("priority") : "";
  const rawPage = Number(params.get("page"));
  const page = Number.isInteger(rawPage) && rawPage > 0 && rawPage <= 2147483647 ? rawPage : 1;
  const query = new URLSearchParams({ page, limit });
  if (search) query.set("search", search);
  if (status) query.set("status", status);
  if (priority) query.set("priority", priority);

  const tasks = useResource(`/projects/${projectId}/tasks?${query}`);
  const total = tasks.data?.total;
  const tasksOnPage = tasks.data?.items ?? [];
  const lastPage = Math.max(1, Math.ceil((total ?? 0) / limit));
  const memberNames = new Map(members?.map((member) => [member.user_id, member.name]));

  function applyFilters(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const next = new URLSearchParams();
    filterFields.forEach((field) => {
      const value = form.get(field).trim();
      if (value) next.set(field, value);
    });
    setParams(next);
  }

  function changePage(nextPage) {
    const next = new URLSearchParams(params);
    next.set("page", nextPage);
    setParams(next);
  }

  return (
    <section className="grid min-w-0 content-start gap-4" aria-labelledby="tasks-heading">
      <header className="page-header">
        <h2 className="section-title" id="tasks-heading">Tasks</h2>
        <button className="button button-primary" onClick={onCreate}><Plus size={18} aria-hidden="true" /> Create task</button>
      </header>
      <form className="panel grid items-end gap-3 p-4 sm:grid-cols-2 xl:grid-cols-[minmax(0,1fr)_auto_auto_auto]"
        key={JSON.stringify([search, status, priority])} onSubmit={applyFilters}>
        <label className="field">Search
          <input className="input" name="search" type="search" maxLength={255} defaultValue={search} placeholder="Search tasks" />
        </label>
        <label className="field">Status
          <select className="input" name="status" defaultValue={status}>
            <option value="">All statuses</option>
            {statuses.map((item) => <option key={item}>{item}</option>)}
          </select>
        </label>
        <label className="field">Priority
          <select className="input" name="priority" defaultValue={priority}>
            <option value="">All priorities</option>
            {priorities.map((item) => <option key={item}>{item}</option>)}
          </select>
        </label>
        <button className="button button-secondary min-h-11"><Filter size={17} aria-hidden="true" /> Apply filters</button>
      </form>
      {tasks.loading && <Loading label="Loading tasks…" />}
      <ErrorMessage message={tasks.error} retry={tasks.reload} />
      {tasks.data && tasksOnPage.length === 0 && (
        <Empty title={page > lastPage ? "No tasks on this page" : search || status || priority ? "No matching tasks" : "No tasks yet"}
          action={(search || status || priority) && <button className="button button-secondary" onClick={() => setParams({})}>Clear filters</button>}>
          {!search && !status && !priority && page === 1 && "Create a task to start tracking work."}
        </Empty>
      )}
      {tasksOnPage.length > 0 && (
        <ul className="panel divide-y divide-line">
          {tasksOnPage.map((task) => (
            <li key={task.id}>
              <Link className="grid gap-2 rounded-xl px-4 py-3 transition-colors hover:bg-canvas sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center"
                to={`/tasks/${task.id}`}>
                <div className="min-w-0">
                  <p className="break-words font-semibold">{task.title}</p>
                  <p className="text-sm text-muted">
                    {task.assignee_id ? memberNames.get(task.assignee_id) ?? `User ID ${task.assignee_id}` : "Unassigned"}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <TaskBadge value={task.status} />
                  <TaskBadge value={task.priority} />
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {tasks.data && (total > 0 || page > 1) && (
        <nav aria-label="Task pagination" className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted">
          <span>Page {page} of {lastPage} · {total} {total === 1 ? "task" : "tasks"}</span>
          <div className="flex gap-2">
            <button className="button button-secondary" disabled={page <= 1} onClick={() => changePage(Math.min(page - 1, lastPage))}>Previous</button>
            <button className="button button-secondary" disabled={page >= lastPage} onClick={() => changePage(page + 1)}>Next</button>
          </div>
        </nav>
      )}
    </section>
  );
}
