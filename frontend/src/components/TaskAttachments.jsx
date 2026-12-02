import { Download, Paperclip, Upload } from "lucide-react";

import { useAuth } from "../context/AuthContext";
import { useResource } from "../hooks/useResource";
import { useSubmit } from "../hooks/useSubmit";
import { ErrorMessage, Loading } from "./Feedback";

export default function TaskAttachments({ taskId, canUpdate }) {
  const path = `/tasks/${taskId}/attachments`;
  const files = useResource(path);
  const { request } = useAuth();
  const submit = useSubmit();

  function upload(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const file = new FormData(form).get("file");
    submit.run(async () => {
      if (file.size > 5 * 1024 * 1024) throw new Error("Attachments must be 5 MB or smaller.");
      await request(path, { method: "POST", data: file, params: { filename: file.name } });
      form.reset();
      files.reload();
    });
  }

  function download(file) {
    submit.run(async () => {
      const blob = await request(`${path}/${file.id}`, { responseType: "blob" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.filename;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
  }

  return (
    <section className="panel grid gap-4 p-5 sm:p-6">
      <h2 className="section-title flex items-center gap-2"><Paperclip size={19} aria-hidden="true" /> Attachments</h2>
      <ErrorMessage message={submit.error} />
      <ErrorMessage message={files.error} retry={files.reload} />
      {files.loading && <Loading label="Loading attachments…" />}
      {files.data?.length === 0 && <p className="text-sm text-muted">No attachments yet.</p>}
      {Boolean(files.data?.length) && (
        <ul className="divide-y divide-line">
          {files.data.map((file) => (
            <li key={file.id}>
              <button type="button" className="flex w-full min-w-0 items-center gap-3 py-3 text-left hover:text-accent"
                onClick={() => download(file)} disabled={submit.busy}>
                <Download size={16} className="shrink-0" aria-hidden="true" />
                <span className="min-w-0 flex-1 break-words font-semibold">{file.filename}</span>
                <span className="shrink-0 text-xs text-muted">{(file.size / 1024).toFixed(1)} KB</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {canUpdate && (
        <form onSubmit={upload} className="grid gap-3 rounded-xl border border-dashed border-line bg-canvas p-3">
          <label className="field">Choose a file (up to 5 MB)
            <input type="file" required name="file" className="w-full min-w-0 text-sm" />
          </label>
          <button className="button button-secondary justify-self-start" disabled={submit.busy}>
            <Upload size={16} aria-hidden="true" /> Upload file
          </button>
        </form>
      )}
    </section>
  );
}
