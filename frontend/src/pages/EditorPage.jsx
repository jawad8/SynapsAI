// frontend/src/pages/EditorPage.jsx
import React, { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import toast from "react-hot-toast";
import API from "../api";

function classNames(...xs) {
  return xs.filter(Boolean).join(" ");
}

function htmlEscape(s = "") {
  return String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

export default function EditorPage({ docId: docIdProp, embedded = false }) {
  const params = useParams(); // /editor/:id (if used standalone)
  const docId = Number(docIdProp ?? params?.id);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [doc, setDoc] = useState(null);
  const [version, setVersion] = useState(null);
  const [blocks, setBlocks] = useState([]);
  const [suggestions, setSuggestions] = useState([]);

  // Local edits: { [blockId]: {text, html} }
  const [draft, setDraft] = useState({});

  async function loadLatest() {
    if (!docId || Number.isNaN(docId)) {
      setError("Invalid editor document id.");
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      const res = await API.get(`editor/documents/${docId}/latest/`);
      const data = res.data;

      setDoc(data.editor_document);
      setVersion(data.version);
      setBlocks(data.version?.blocks || []);
      setSuggestions(data.suggestions || []);
      setDraft({});
      setError("");
    } catch (e) {
      console.error(e);
      setError(
        "Failed to load editor document. Ensure it exists (Admin/DB) and backend is running."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadLatest();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [docId]);

  const dirtyCount = useMemo(() => Object.keys(draft).length, [draft]);

  function getBlockValue(block) {
    return draft[block.id] || { text: block.text || "", html: block.html || "" };
  }

  function updateBlockDraft(blockId, nextText) {
    const original = blocks.find((b) => b.id === blockId);
    const isHeading = original?.block_type === "heading";

    const safe = htmlEscape(nextText);
    const nextHtml = isHeading ? `<h1>${safe}</h1>` : `<p>${safe}</p>`;

    setDraft((prev) => ({
      ...prev,
      [blockId]: { text: nextText, html: nextHtml },
    }));
  }

  async function onSave() {
    if (!version?.id) return;

    const payloadBlocks = Object.entries(draft).map(([blockId, v]) => ({
      id: Number(blockId),
      text: v.text,
      html: v.html,
    }));

    if (payloadBlocks.length === 0) {
      toast("Nothing to save");
      return;
    }

    try {
      setSaving(true);
      await API.post(`editor/blocks/bulk-save/`, {
        version_id: version.id,
        blocks: payloadBlocks,
      });
      toast.success("Saved");
      await loadLatest();
    } catch (e) {
      console.error(e);
      toast.error("Save failed");
      setError("Save failed. Check server logs.");
    } finally {
      setSaving(false);
    }
  }

  async function onDecideSuggestion(sId, decision) {
    try {
      await API.post(`editor/suggestions/${sId}/decide/`, { decision });
      toast.success(`Suggestion ${decision}ed`);
      await loadLatest();
    } catch (e) {
      console.error(e);
      toast.error("Failed to apply suggestion");
      setError("Failed to apply suggestion.");
    }
  }

  // Layout wrappers
  const Outer = ({ children }) =>
    embedded ? (
      <div className="w-full">{children}</div>
    ) : (
      <div className="min-h-screen bg-zinc-950 text-zinc-100">{children}</div>
    );

  const TopBarClass = embedded
    ? "rounded-2xl border border-white/10 bg-white/5 backdrop-blur"
    : "sticky top-0 z-10 bg-zinc-950/80 backdrop-blur border-b border-zinc-800";

  const HeaderInnerClass = embedded
    ? "px-5 py-4 flex items-center justify-between gap-4"
    : "max-w-7xl mx-auto px-5 py-4 flex items-center justify-between gap-4";

  const ContentWrapClass = embedded
    ? "mt-4 grid grid-cols-1 lg:grid-cols-3 gap-6"
    : "max-w-7xl mx-auto px-5 py-6 grid grid-cols-1 lg:grid-cols-3 gap-6";

  if (loading) {
    return (
      <Outer>
        <div
          className={
            embedded
              ? "py-10 text-center text-white/70"
              : "flex items-center justify-center h-screen"
          }
        >
          Loading editor…
        </div>
      </Outer>
    );
  }

  if (error) {
    return (
      <Outer>
        <div className={embedded ? "py-6" : "flex items-center justify-center p-6"}>
          <div className="w-full rounded-2xl border border-white/10 bg-white/5 p-6">
            <div className="text-lg font-semibold mb-2">Editor Error</div>
            <div className="text-sm text-white/70">{error}</div>
          </div>
        </div>
      </Outer>
    );
  }

  return (
    <Outer>
      {/* Top bar */}
      <div className={TopBarClass}>
        <div className={HeaderInnerClass}>
          <div>
            <div className="text-sm text-white/60">Synapse Editor</div>
            <div className="text-lg font-semibold">
              {doc?.title || `Editor Document #${docId}`}
            </div>
            <div className="text-xs text-white/50 mt-1">
              Version {version?.version_number} · Editor Doc ID {docId}
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="text-xs text-white/60">
              {dirtyCount > 0 ? (
                <span className="text-amber-300">{dirtyCount} unsaved changes</span>
              ) : (
                <span>No pending changes</span>
              )}
            </div>

            <button
              onClick={onSave}
              disabled={saving || dirtyCount === 0}
              className={classNames(
                "px-4 py-2 rounded-xl text-sm font-semibold transition",
                dirtyCount === 0 || saving
                  ? "bg-white/10 text-white/40 cursor-not-allowed"
                  : "bg-indigo-500/90 hover:bg-indigo-500 text-white"
              )}
            >
              {saving ? "Saving…" : "Save changes"}
            </button>
          </div>
        </div>
      </div>

      {/* Body */}
      <div className={ContentWrapClass}>
        {/* Document */}
        <div className="lg:col-span-2">
          <div className="bg-white text-zinc-900 rounded-2xl shadow-xl border border-zinc-200 overflow-hidden">
            <div className="px-6 py-4 border-b border-zinc-200 flex items-center justify-between">
              <div className="text-sm font-semibold">Document</div>
              <div className="text-xs text-zinc-500">Blocks: {blocks.length}</div>
            </div>

            <div className="p-6 space-y-3">
              {blocks.map((b) => {
                const v = getBlockValue(b);
                const isHeading = b.block_type === "heading";

                return (
                  <div key={b.id} className="group">
                    <div className="flex items-start gap-3">
                      <div className="w-10 text-right text-xs text-zinc-400 pt-2 select-none">
                        {b.order}
                      </div>

                      <div className="flex-1">
                        <textarea
                          value={v.text}
                          onChange={(e) => updateBlockDraft(b.id, e.target.value)}
                          className={classNames(
                            "w-full resize-none rounded-xl border px-4 py-3 outline-none transition",
                            "focus:ring-2 focus:ring-indigo-300/60",
                            isHeading
                              ? "text-xl font-bold border-zinc-200 bg-zinc-50"
                              : "text-sm border-zinc-200 bg-white"
                          )}
                          rows={
                            isHeading
                              ? 2
                              : Math.min(
                                  10,
                                  Math.max(2, Math.ceil((v.text?.length || 0) / 90))
                                )
                          }
                        />

                        <div className="mt-1 flex items-center gap-2 text-[11px] text-zinc-500">
                          <span className="uppercase tracking-wide">{b.block_type}</span>
                          <span>·</span>
                          <span>Block #{b.id}</span>
                          {draft[b.id] ? (
                            <>
                              <span>·</span>
                              <span className="text-amber-600">edited</span>
                            </>
                          ) : null}
                        </div>
                      </div>
                    </div>

                    <div className="h-px bg-zinc-100 mt-3 opacity-0 group-hover:opacity-100 transition" />
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Suggestions */}
        <div className="lg:col-span-1">
          <div className="rounded-2xl border border-white/10 bg-white/5 backdrop-blur overflow-hidden">
            <div className="px-5 py-4 border-b border-white/10 flex items-center justify-between">
              <div className="text-sm font-semibold">Suggestions</div>
              <div className="text-xs text-white/60">{suggestions.length}</div>
            </div>

            <div className="p-4 space-y-3">
              {suggestions.length === 0 ? (
                <div className="text-sm text-white/70">No suggestions yet.</div>
              ) : (
                suggestions.map((s) => (
                  <div
                    key={s.id}
                    className="rounded-2xl border border-white/10 bg-black/20 p-4"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <div className="text-xs text-white/60">
                        Block #{s.block} · {String(s.status || "open").toUpperCase()}
                      </div>
                      <StatusPill status={s.status} />
                    </div>

                    {s.selected_text ? (
                      <div className="mt-3">
                        <div className="text-[11px] text-white/60 mb-1">Selected</div>
                        <div className="text-xs text-white/80 rounded-xl border border-white/10 bg-white/5 p-3">
                          {s.selected_text}
                        </div>
                      </div>
                    ) : null}

                    <div className="mt-3">
                      <div className="text-[11px] text-white/60 mb-1">Proposal</div>
                      <div className="text-xs text-white rounded-xl border border-indigo-400/25 bg-indigo-500/10 p-3">
                        {s.proposal_text}
                      </div>
                    </div>

                    {s.rationale ? (
                      <div className="mt-3 text-xs text-white/80">
                        <span className="text-white/60">Why:</span> {s.rationale}
                      </div>
                    ) : null}

                    <div className="mt-4 flex gap-2">
                      <button
                        onClick={() => onDecideSuggestion(s.id, "accept")}
                        disabled={s.status !== "open"}
                        className={classNames(
                          "flex-1 px-3 py-2 rounded-xl text-sm font-semibold transition",
                          s.status !== "open"
                            ? "bg-white/10 text-white/40 cursor-not-allowed"
                            : "bg-emerald-500/90 hover:bg-emerald-500 text-white"
                        )}
                      >
                        Accept
                      </button>
                      <button
                        onClick={() => onDecideSuggestion(s.id, "reject")}
                        disabled={s.status !== "open"}
                        className={classNames(
                          "flex-1 px-3 py-2 rounded-xl text-sm font-semibold transition",
                          s.status !== "open"
                            ? "bg-white/10 text-white/40 cursor-not-allowed"
                            : "bg-red-500/90 hover:bg-red-500 text-white"
                        )}
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="mt-3 text-xs text-white/50">
            Next: AI “Generate suggestion” + block comments.
          </div>
        </div>
      </div>
    </Outer>
  );
}

function StatusPill({ status }) {
  const s = String(status || "open").toLowerCase();
  const cls =
    s === "accepted"
      ? "bg-emerald-500/15 text-emerald-200 border-emerald-400/30"
      : s === "rejected"
      ? "bg-red-500/15 text-red-200 border-red-400/30"
      : "bg-amber-500/15 text-amber-200 border-amber-400/30";

  return (
    <span className={classNames("text-[11px] px-2 py-1 rounded-full border", cls)}>
      {s}
    </span>
  );
}