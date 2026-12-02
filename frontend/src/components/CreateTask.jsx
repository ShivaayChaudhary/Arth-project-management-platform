import { useAuth } from "../context/AuthContext";
import { useSubmit } from "../hooks/useSubmit";
import Dialog from "./Dialog";
import { ErrorMessage } from "./Feedback";
import { priorities } from "./TaskBadge";

export default function CreateTask({ projectId, members, close, onCreate }) {
  const { request } = useAuth();
  const submission = useSubmit();
  const dismiss = () => { if (!submission.busy) close(); };

  function submit(event) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    submission.run(async () => {
      const task = await request(`/projects/${projectId}/tasks`, {
        method: "POST",
        data: {
          title: fields.title.trim(),
          description: fields.description.trim() || null,
          priority: fields.priority,
          assignee_id: fields.assignee_id ? Number(fields.assignee_id) : null,
          due_date: fields.due_date ? new Date(fields.due_date).toISOString() : null,
        },
      });
      onCreate(task);
    });
  }

  return (
    <Dialog title="Create task" onClose={dismiss}>
      <form className="grid gap-4 p-5 sm:p-6" onSubmit={submit}>
        <ErrorMessage message={submission.error} />
        <label className="field">Title
          <input className="input" name="title" required maxLength={255} pattern=".*\S.*" />
        </label>
        <label className="field">Description
          <textarea className="input min-h-24 resize-y" name="description" />
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="field">Priority
            <select className="input" name="priority" defaultValue="Medium">
              {priorities.map((priority) => <option key={priority}>{priority}</option>)}
            </select>
          </label>
          <label className="field">Assignee
            <select className="input" name="assignee_id" disabled={!members}>
              <option value="">Unassigned</option>
              {members?.map((member) => <option value={member.user_id} key={member.user_id}>{member.name}</option>)}
            </select>
          </label>
        </div>
        <label className="field">Due date
          <input className="input" type="datetime-local" name="due_date" />
        </label>
        <div className="flex flex-wrap justify-end gap-2">
          <button className="button button-secondary" type="button" disabled={submission.busy} onClick={dismiss}>Cancel</button>
          <button className="button button-primary" disabled={submission.busy}>{submission.busy ? "Creating…" : "Create task"}</button>
        </div>
      </form>
    </Dialog>
  );
}
