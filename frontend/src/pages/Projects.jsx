import { useState } from "react";
import { FolderKanban, Plus } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";

import Dialog from "../components/Dialog";
import { Empty, ErrorMessage, Loading } from "../components/Feedback";
import { useAuth } from "../context/AuthContext";
import { useResource } from "../hooks/useResource";
import { useSubmit } from "../hooks/useSubmit";

function CreateProject({ close }) {
  const { request } = useAuth();
  const navigate = useNavigate();
  const submission = useSubmit();
  const dismiss = () => { if (!submission.busy) close(); };

  function submit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    submission.run(async () => {
      const project = await request("/projects", {
        method: "POST",
        data: { name: fields.get("name").trim(), description: fields.get("description").trim() || null },
      });
      navigate(`/projects/${project.id}`);
    });
  }

  return (
    <Dialog title="Create project" onClose={dismiss}>
      <form className="grid gap-4 p-5 sm:p-6" onSubmit={submit}>
        <ErrorMessage message={submission.error} />
        <label className="field">Project name
          <input className="input" name="name" required maxLength={255} pattern=".*\S.*" />
        </label>
        <label className="field">Description
          <textarea className="input min-h-24 resize-y" name="description" />
        </label>
        <div className="flex flex-wrap justify-end gap-2">
          <button className="button button-secondary" type="button" disabled={submission.busy} onClick={dismiss}>Cancel</button>
          <button className="button button-primary" disabled={submission.busy}>{submission.busy ? "Creating…" : "Create project"}</button>
        </div>
      </form>
    </Dialog>
  );
}

export default function Projects() {
  const projects = useResource("/projects");
  const [showCreate, setShowCreate] = useState(false);

  return (
    <>
      <header className="page-header">
        <h1 className="page-title">Projects</h1>
        <button className="button button-primary" onClick={() => setShowCreate(true)}>
          <Plus size={18} aria-hidden="true" /> Create project
        </button>
      </header>
      {projects.loading && <Loading label="Loading projects…" />}
      <ErrorMessage message={projects.error} retry={projects.reload} />
      {projects.data?.length === 0 && (
        <Empty title="No projects yet">Create a project or ask a project owner to add you.</Empty>
      )}
      {Boolean(projects.data?.length) && (
        <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {projects.data.map((project) => (
            <li className="panel transition-colors hover:border-accent" key={project.id}>
              <Link className="grid h-full content-start gap-4 rounded-2xl p-5" to={`/projects/${project.id}`}>
                <span className="icon-tile"><FolderKanban size={20} aria-hidden="true" /></span>
                <div className="min-w-0">
                  <h2 className="section-title break-words">{project.name}</h2>
                  {project.description && <p className="mt-2 line-clamp-3 break-words text-sm text-muted">{project.description}</p>}
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {showCreate && <CreateProject close={() => setShowCreate(false)} />}
    </>
  );
}
