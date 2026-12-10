"use client";
// Documents for RAG. Admins upload PDFs; the backend chunks + embeds them in the
// background, so we poll every 3s while any document is still "processing".
import { useCallback, useEffect, useState } from "react";
import { useIsAdmin } from "@/components/MemberContext";
import { Badge, ErrorText } from "@/components/ui";
import { api, shortDate } from "@/lib/api";
import type { DocumentRow } from "@/lib/types";

export default function DocumentsPage() {
  const isAdmin = useIsAdmin();
  const [docs, setDocs] = useState<DocumentRow[]>([]);
  const [loaded, setLoaded] = useState(false); // false = first load still running
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [docType, setDocType] = useState("bylaws");

  const load = useCallback(() => api<DocumentRow[]>("/documents").then((d) => { setDocs(d); setLoaded(true); }).catch((e) => setError(e.message)), []);
  useEffect(() => { load(); }, [load]);

  // Poll while processing so the status flips to "ready" on its own.
  useEffect(() => {
    if (!docs.some((d) => d.status === "processing")) return;
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, [docs, load]);

  async function upload(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true); setError("");
    const form = e.currentTarget;
    try {
      await api("/documents", { method: "POST", body: new FormData(form) });
      form.reset();
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    }
    setBusy(false);
  }

  async function remove(id: string) {
    if (!confirm("Delete this document and its search index?")) return;
    await api(`/documents/${id}`, { method: "DELETE" });
    load();
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Documents</h1>
      <p className="text-sm text-slate-600">Bylaws, meeting minutes and notices. The assistant answers questions only from these, with page citations.</p>

      {isAdmin && (
        <form onSubmit={upload} className="card grid grid-cols-1 gap-3 sm:grid-cols-4">
          <div className="sm:col-span-2"><label className="label">Title</label>
            <input name="title" className="input" required placeholder="Bylaws 2023" /></div>
          <div><label className="label">Type</label>
            <select name="doc_type" className="input" value={docType} onChange={(e) => setDocType(e.target.value)}>
              <option value="bylaws">Bylaws</option><option value="minutes">Meeting minutes</option>
              <option value="notice">Notice</option><option value="other">Other</option>
            </select></div>
          <div><label className="label">Meeting date</label>
            <input name="meeting_date" type="date" className="input" required={docType === "minutes"} /></div>
          <div className="sm:col-span-3"><input name="file" type="file" accept="application/pdf" required className="text-sm" /></div>
          <button className="btn" disabled={busy}>{busy ? "Uploading…" : "Upload PDF"}</button>
        </form>
      )}
      <ErrorText error={error} />

      <div className="card overflow-x-auto p-0">
        <table className="table">
          <thead><tr><th>Title</th><th>Type</th><th>Meeting</th><th>Status</th><th>Chunks</th><th>Uploaded</th>{isAdmin && <th />}</tr></thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.id}>
                <td className="font-medium">{d.title}</td>
                <td>{d.doc_type}</td>
                <td>{d.meeting_date ? shortDate(d.meeting_date) : "—"}</td>
                <td><Badge value={d.status} />{d.error && <div className="text-xs text-red-600">{d.error}</div>}</td>
                <td>{d.chunk_count}</td>
                <td className="text-xs text-slate-500">{shortDate(d.created_at)}</td>
                {isAdmin && <td><button className="text-xs text-red-600 underline" onClick={() => remove(d.id)}>Delete</button></td>}
              </tr>
            ))}
            {docs.length === 0 && <tr><td colSpan={7} className="text-center text-slate-500">{loaded ? "No documents yet." : "Loading…"}</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
