// frontend/src/pages/Dashboard.jsx
import React, { useEffect, useMemo, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import toast from "react-hot-toast";
import API from "../api";
import { useAuth } from "../context/AuthContext";

import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Tooltip,
  Legend,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";

import EditorPage from "./EditorPage";

const TAB_OVERVIEW = "overview";
const TAB_CLAUSES = "clauses";
const TAB_EDITOR = "editor";

const RISK_COLORS = {
  High: "#EF4444",
  Medium: "#F59E0B",
  Low: "#10B981",
};

function classNames(...xs) {
  return xs.filter(Boolean).join(" ");
}

export default function Dashboard() {
  const { logout } = useAuth();

  const [contracts, setContracts] = useState([]);
  const [selectedId, setSelectedId] = useState(null);

  const [selectedContract, setSelectedContract] = useState(null);
  const [analytics, setAnalytics] = useState(null);

  const [loadingList, setLoadingList] = useState(false);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const [tab, setTab] = useState(TAB_OVERVIEW);

  // Upload modal state
  const [showUpload, setShowUpload] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadName, setUploadName] = useState("");
  const [uploadFile, setUploadFile] = useState(null);

  // Clauses filters
  const [query, setQuery] = useState("");
  const [riskFilter, setRiskFilter] = useState("All");
  const [categoryFilter, setCategoryFilter] = useState("All");

  const clauses = selectedContract?.clauses || [];

  async function fetchContracts() {
    setLoadingList(true);
    try {
      const res = await API.get("contracts/");
      const list = Array.isArray(res.data) ? res.data : [];
      setContracts(list);

      if (!selectedId && list.length > 0) setSelectedId(list[0].id);
      if (selectedId && !list.some((c) => c.id === selectedId)) {
        setSelectedId(list.length ? list[0].id : null);
      }
    } catch (e) {
      console.error(e);
      toast.error("Failed to load contracts");
    } finally {
      setLoadingList(false);
    }
  }

  async function fetchContractDetail(id) {
    if (!id) return;
    setLoadingDetail(true);
    try {
      const res = await API.get(`contracts/${id}/`);
      setSelectedContract(res.data?.contract ?? null);
      setAnalytics(res.data?.analytics ?? null);

      // reset UI
      setTab(TAB_OVERVIEW);
      setQuery("");
      setRiskFilter("All");
      setCategoryFilter("All");
    } catch (e) {
      console.error(e);
      toast.error("Failed to load contract details");
      setSelectedContract(null);
      setAnalytics(null);
    } finally {
      setLoadingDetail(false);
    }
  }

  useEffect(() => {
    fetchContracts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (selectedId) fetchContractDetail(selectedId);
    else {
      setSelectedContract(null);
      setAnalytics(null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedId]);

  function openUpload() {
    setUploadName("");
    setUploadFile(null);
    setShowUpload(true);
  }

  function closeUpload() {
    if (uploading) return;
    setShowUpload(false);
  }

  async function handleUpload(e) {
    e.preventDefault();
    if (!uploadFile) return toast.error("Please choose a file");

    const derived =
      uploadFile?.name?.replace(/\.[^/.]+$/, "")?.replace(/[_-]+/g, " ")?.trim() ||
      "Contract";

    const nameToSend = (uploadName || derived).trim();
    if (!nameToSend) return toast.error("Please enter a contract name");

    setUploading(true);
    const form = new FormData();
    form.append("name", nameToSend);
    form.append("file", uploadFile);

    try {
      const res = await API.post("upload/", form);
      const newId = res.data?.contract_id;

      toast.success("Uploaded & analyzed");
      setShowUpload(false);
      setUploadName("");
      setUploadFile(null);

      await fetchContracts();
      if (newId) setSelectedId(newId);
    } catch (err) {
      console.error(err);
      const msg =
        err?.response?.data?.error ||
        err?.response?.data?.detail ||
        "Upload failed";
      toast.error(msg);
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(id) {
    if (!id) return;
    const ok = window.confirm("Delete this contract? This cannot be undone.");
    if (!ok) return;

    try {
      await API.delete(`contracts/${id}/`);
      toast.success("Deleted");

      setContracts((prev) => prev.filter((c) => c.id !== id));
      if (selectedId === id) {
        setSelectedId(null);
        setSelectedContract(null);
        setAnalytics(null);
      }

      await fetchContracts();
    } catch (e) {
      console.error(e);
      toast.error("Failed to delete");
    }
  }

  // ----- Analytics derived -----
  const riskDist = useMemo(() => {
    const dist = analytics?.risk_distribution || {};
    return {
      Low: dist.Low ?? 0,
      Medium: dist.Medium ?? 0,
      High: dist.High ?? 0,
    };
  }, [analytics]);

  const pieData = useMemo(
    () => [
      { name: "High", value: riskDist.High, key: "High" },
      { name: "Medium", value: riskDist.Medium, key: "Medium" },
      { name: "Low", value: riskDist.Low, key: "Low" },
    ],
    [riskDist]
  );

  const categoryBars = useMemo(() => {
    const map = new Map();
    for (const c of clauses) {
      const cat = c.category || "Other";
      const row = map.get(cat) || { category: cat, totalRiskScore: 0, clauses: 0 };
      row.totalRiskScore += Number(c.risk_score || 0);
      row.clauses += 1;
      map.set(cat, row);
    }
    return Array.from(map.values())
      .sort((a, b) => b.totalRiskScore - a.totalRiskScore)
      .slice(0, 10);
  }, [clauses]);

  const allCategories = useMemo(() => {
    const set = new Set(["All"]);
    for (const c of clauses) set.add(c.category || "Other");
    return Array.from(set);
  }, [clauses]);

  const filteredClauses = useMemo(() => {
    const q = query.trim().toLowerCase();
    return clauses.filter((c) => {
      const cat = (c.category || "Other").toLowerCase();
      const text = (c.text || "").toLowerCase();
      const matchesQuery = !q || cat.includes(q) || text.includes(q);
      const matchesRisk = riskFilter === "All" || (c.risk_level || "Low") === riskFilter;
      const matchesCategory =
        categoryFilter === "All" || (c.category || "Other") === categoryFilter;
      return matchesQuery && matchesRisk && matchesCategory;
    });
  }, [clauses, query, riskFilter, categoryFilter]);

  // Editor Doc mapping:
  // If backend sends editor_document_id, use it.
  // Otherwise fallback to contract id (works for your test where editor_document id = 1).
  const editorDocId = selectedContract?.editor_document_id ?? selectedId;

  return (
    <div className="min-h-screen bg-[#070A12] text-white">
      <div className="mx-auto max-w-7xl px-4 py-6">
        <div className="grid grid-cols-12 gap-6">
          {/* Sidebar */}
          <aside className="col-span-12 md:col-span-3">
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur">
              <div className="text-lg font-semibold">
                <span className="text-indigo-300">Synapse</span> AI
              </div>

              <button
                onClick={openUpload}
                className="mt-4 w-full rounded-xl bg-indigo-500/90 px-4 py-2 text-sm font-semibold hover:bg-indigo-500"
              >
                + Upload file
              </button>

              <div className="mt-4 space-y-2">
                <div className="text-xs uppercase tracking-wider text-white/60">
                  Contracts
                </div>

                {loadingList ? (
                  <div className="space-y-2">
                    <div className="h-10 w-full animate-pulse rounded-xl bg-white/10" />
                    <div className="h-10 w-full animate-pulse rounded-xl bg-white/10" />
                    <div className="h-10 w-full animate-pulse rounded-xl bg-white/10" />
                  </div>
                ) : contracts.length === 0 ? (
                  <div className="rounded-xl border border-white/10 bg-white/5 p-3 text-sm text-white/70">
                    No contracts yet. Upload one to start.
                  </div>
                ) : (
                  <div className="space-y-2">
                    {contracts.map((c) => {
                      const active = c.id === selectedId;
                      return (
                        <motion.div
                          key={c.id}
                          layout
                          className={classNames(
                            "group flex items-center justify-between rounded-xl border px-3 py-2 transition",
                            active
                              ? "border-indigo-400/40 bg-indigo-500/10"
                              : "border-white/10 bg-white/5 hover:bg-white/10"
                          )}
                        >
                          <button
                            onClick={() => setSelectedId(c.id)}
                            className="flex-1 truncate text-left text-sm"
                            title={c.name}
                          >
                            <div className="flex items-center gap-2">
                              <span className="truncate">{c.name}</span>
                              {c.overall_risk && (
                                <span className="rounded-full border border-white/10 bg-black/20 px-2 py-0.5 text-[10px] text-white/70">
                                  {c.overall_risk}
                                </span>
                              )}
                            </div>
                            {typeof c.risk_score === "number" && (
                              <div className="mt-1 text-[11px] text-white/50">
                                Risk score: {c.risk_score}
                              </div>
                            )}
                          </button>

                          <button
                            onClick={() => handleDelete(c.id)}
                            className="ml-2 rounded-lg px-2 py-1 text-xs text-red-300 opacity-80 hover:bg-red-500/10 hover:text-red-200 group-hover:opacity-100"
                            title="Delete"
                          >
                            ✕
                          </button>
                        </motion.div>
                      );
                    })}
                  </div>
                )}
              </div>

              <button
                onClick={logout}
                className="mt-4 w-full rounded-xl bg-red-500/90 px-4 py-2 text-sm font-semibold hover:bg-red-500"
              >
                Logout
              </button>
            </div>
          </aside>

          {/* Main */}
          <main className="col-span-12 md:col-span-9">
            <div className="rounded-2xl border border-white/10 bg-white/5 p-6 backdrop-blur">
              {!selectedId ? (
                <EmptyState />
              ) : loadingDetail ? (
                <LoadingState />
              ) : !selectedContract ? (
                <ErrorState />
              ) : (
                <>
                  {/* Header + Tabs */}
                  <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                    <div>
                      <h1 className="text-3xl font-bold">{selectedContract?.name}</h1>
                      <div className="mt-1 text-sm text-white/70">
                        Overall risk:{" "}
                        <span className="font-semibold text-white">
                          {selectedContract?.overall_risk ?? "N/A"}
                        </span>{" "}
                        • Score:{" "}
                        <span className="font-semibold text-white">
                          {selectedContract?.risk_score ?? "N/A"}
                        </span>{" "}
                        • Clauses:{" "}
                        <span className="font-semibold text-white">{clauses.length}</span>
                      </div>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <TabButton active={tab === TAB_OVERVIEW} onClick={() => setTab(TAB_OVERVIEW)}>
                        Overview
                      </TabButton>
                      <TabButton active={tab === TAB_CLAUSES} onClick={() => setTab(TAB_CLAUSES)}>
                        Clauses
                      </TabButton>
                      <TabButton active={tab === TAB_EDITOR} onClick={() => setTab(TAB_EDITOR)}>
                        Editor
                      </TabButton>
                    </div>
                  </div>

                  <AnimatePresence mode="wait">
                    {tab === TAB_OVERVIEW ? (
                      <motion.div
                        key="overview"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: 10 }}
                        transition={{ duration: 0.2 }}
                      >
                        {/* KPI Row */}
                        <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
                          <KpiCard title="High Risk" value={riskDist.High} accent="High" />
                          <KpiCard title="Medium Risk" value={riskDist.Medium} accent="Medium" />
                          <KpiCard title="Low Risk" value={riskDist.Low} accent="Low" />
                          <KpiCard title="Total Clauses" value={clauses.length} accent="neutral" />
                        </div>

                        {/* Charts */}
                        <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
                          <GlassCard title="Risk distribution" subtitle="Breakdown by severity">
                            <div className="h-[280px]">
                              <ResponsiveContainer width="100%" height="100%">
                                <PieChart>
                                  <Tooltip
                                    contentStyle={{
                                      background: "rgba(10,14,28,0.9)",
                                      border: "1px solid rgba(255,255,255,0.1)",
                                      borderRadius: 12,
                                      color: "white",
                                    }}
                                  />
                                  <Legend />
                                  <Pie
                                    data={pieData}
                                    dataKey="value"
                                    nameKey="name"
                                    innerRadius={70}
                                    outerRadius={100}
                                    paddingAngle={2}
                                  >
                                    {pieData.map((entry, idx) => (
                                      <Cell key={`cell-${idx}`} fill={RISK_COLORS[entry.key] || "#60A5FA"} />
                                    ))}
                                  </Pie>
                                </PieChart>
                              </ResponsiveContainer>
                            </div>
                          </GlassCard>

                          <GlassCard title="Risk by category" subtitle="Total risk score (top 10)">
                            <div className="h-[280px]">
                              <ResponsiveContainer width="100%" height="100%">
                                <BarChart data={categoryBars} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                                  <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
                                  <XAxis dataKey="category" tick={{ fill: "rgba(255,255,255,0.7)", fontSize: 12 }} />
                                  <YAxis tick={{ fill: "rgba(255,255,255,0.7)", fontSize: 12 }} />
                                  <Tooltip
                                    contentStyle={{
                                      background: "rgba(10,14,28,0.9)",
                                      border: "1px solid rgba(255,255,255,0.1)",
                                      borderRadius: 12,
                                      color: "white",
                                    }}
                                  />
                                  <Bar dataKey="totalRiskScore" radius={[10, 10, 0, 0]} />
                                </BarChart>
                              </ResponsiveContainer>
                            </div>
                          </GlassCard>
                        </div>
                      </motion.div>
                    ) : tab === TAB_CLAUSES ? (
                      <motion.div
                        key="clauses"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: 10 }}
                        transition={{ duration: 0.2 }}
                      >
                        {/* Filters */}
                        <div className="mt-6 grid grid-cols-1 gap-3 lg:grid-cols-12">
                          <div className="lg:col-span-6">
                            <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
                              <div className="text-xs uppercase tracking-wider text-white/60">Search</div>
                              <input
                                value={query}
                                onChange={(e) => setQuery(e.target.value)}
                                placeholder="Search by text or category..."
                                className="mt-2 w-full rounded-xl border border-white/10 bg-black/20 px-3 py-2 text-sm outline-none placeholder:text-white/40 focus:border-indigo-400/40"
                              />
                            </div>
                          </div>

                          <div className="lg:col-span-3">
                            <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
                              <div className="text-xs uppercase tracking-wider text-white/60">Risk</div>
                              <select
                                value={riskFilter}
                                onChange={(e) => setRiskFilter(e.target.value)}
                                className="mt-2 w-full rounded-xl border border-white/10 bg-black/20 px-3 py-2 text-sm outline-none focus:border-indigo-400/40"
                              >
                                <option>All</option>
                                <option>Low</option>
                                <option>Medium</option>
                                <option>High</option>
                              </select>
                            </div>
                          </div>

                          <div className="lg:col-span-3">
                            <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
                              <div className="text-xs uppercase tracking-wider text-white/60">Category</div>
                              <select
                                value={categoryFilter}
                                onChange={(e) => setCategoryFilter(e.target.value)}
                                className="mt-2 w-full rounded-xl border border-white/10 bg-black/20 px-3 py-2 text-sm outline-none focus:border-indigo-400/40"
                              >
                                {allCategories.map((c) => (
                                  <option key={c}>{c}</option>
                                ))}
                              </select>
                            </div>
                          </div>
                        </div>

                        {/* Clause list */}
                        <div className="mt-4 space-y-3">
                          {filteredClauses.length === 0 ? (
                            <div className="rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-white/70">
                              No clauses match your filters.
                            </div>
                          ) : (
                            filteredClauses.map((c) => (
                              <div
                                key={c.id}
                                className="rounded-2xl border border-white/10 bg-black/20 p-4"
                              >
                                <div className="flex items-start justify-between gap-4">
                                  <div>
                                    <div className="text-sm font-semibold">
                                      {c.category || "Other"}
                                    </div>
                                    <div className="mt-1 text-xs text-white/60">
                                      Risk: {c.risk_level || "Low"} • Score: {c.risk_score ?? 0}
                                    </div>
                                  </div>
                                  <RiskBadge level={c.risk_level || "Low"} />
                                </div>
                                <div className="mt-3 whitespace-pre-wrap text-sm text-white/80">
                                  {c.text || ""}
                                </div>
                                {c.explanation ? (
                                  <div className="mt-3 rounded-xl border border-white/10 bg-white/5 p-3 text-xs text-white/75 whitespace-pre-wrap">
                                    {c.explanation}
                                  </div>
                                ) : null}
                              </div>
                            ))
                          )}
                        </div>
                      </motion.div>
                    ) : (
                      <motion.div
                        key="editor"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: 10 }}
                        transition={{ duration: 0.2 }}
                        className="mt-6"
                      >
                        {/* If mapping isn't ready yet, you can still open editorDocId=selectedId */}
                        <EditorPage docId={editorDocId} embedded />
                      </motion.div>
                    )}
                  </AnimatePresence>
                </>
              )}
            </div>
          </main>
        </div>
      </div>

      {/* Upload Modal */}
      <AnimatePresence>
        {showUpload && (
          <motion.div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onMouseDown={(e) => {
              if (e.target === e.currentTarget) closeUpload();
            }}
          >
            <motion.div
              className="w-full max-w-lg rounded-2xl border border-white/10 bg-[#0B1020] p-5 shadow-2xl"
              initial={{ y: 30, opacity: 0, scale: 0.98 }}
              animate={{ y: 0, opacity: 1, scale: 1 }}
              exit={{ y: 30, opacity: 0, scale: 0.98 }}
            >
              <div className="mb-4 flex items-center justify-between">
                <div className="text-lg font-semibold">Upload Contract</div>
                <button
                  onClick={closeUpload}
                  className="rounded-lg px-2 py-1 text-white/70 hover:bg-white/10 hover:text-white"
                  disabled={uploading}
                  title="Close"
                >
                  ✕
                </button>
              </div>

              <form onSubmit={handleUpload} className="space-y-4">
                <div>
                  <label className="mb-1 block text-sm text-white/80">
                    Contract name (optional)
                  </label>
                  <input
                    value={uploadName}
                    onChange={(e) => setUploadName(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm outline-none placeholder:text-white/40 focus:border-indigo-400/40"
                    placeholder="If empty, name will be derived from filename"
                    disabled={uploading}
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm text-white/80">
                    File (PDF / DOCX)
                  </label>
                  <input
                    type="file"
                    accept=".pdf,.doc,.docx"
                    onChange={(e) => setUploadFile(e.target.files?.[0] ?? null)}
                    className="block w-full cursor-pointer rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white/70 file:mr-4 file:rounded-lg file:border-0 file:bg-indigo-500/80 file:px-3 file:py-1 file:text-sm file:font-semibold file:text-white hover:file:bg-indigo-500"
                    disabled={uploading}
                  />
                </div>

                <button
                  type="submit"
                  disabled={uploading}
                  className="w-full rounded-xl bg-indigo-500/90 px-4 py-2 text-sm font-semibold hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {uploading ? "Uploading..." : "Upload & Analyze"}
                </button>

                <div className="text-xs text-white/50">
                  Note: analysis runs during upload — large files may take longer.
                </div>
              </form>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/* ---------------- UI helpers ---------------- */

function TabButton({ active, onClick, children }) {
  return (
    <button
      onClick={onClick}
      className={classNames(
        "rounded-xl px-4 py-2 text-sm font-semibold transition border",
        active
          ? "bg-indigo-500/20 border-indigo-400/30 text-white"
          : "bg-white/5 border-white/10 text-white/70 hover:bg-white/10 hover:text-white"
      )}
    >
      {children}
    </button>
  );
}

function KpiCard({ title, value, accent }) {
  const color =
    accent === "High"
      ? "text-red-200"
      : accent === "Medium"
      ? "text-amber-200"
      : accent === "Low"
      ? "text-emerald-200"
      : "text-white";

  return (
    <div className="rounded-2xl border border-white/10 bg-black/20 p-4">
      <div className="text-xs uppercase tracking-wider text-white/60">{title}</div>
      <div className={classNames("mt-2 text-3xl font-bold", color)}>{value}</div>
    </div>
  );
}

function GlassCard({ title, subtitle, children }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-black/20 p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-sm font-semibold">{title}</div>
          {subtitle ? <div className="mt-1 text-xs text-white/60">{subtitle}</div> : null}
        </div>
      </div>
      <div className="mt-4">{children}</div>
    </div>
  );
}

function RiskBadge({ level }) {
  const s = String(level || "Low").toLowerCase();
  const cls =
    s === "high"
      ? "bg-red-500/15 text-red-200 border-red-400/30"
      : s === "medium"
      ? "bg-amber-500/15 text-amber-200 border-amber-400/30"
      : "bg-emerald-500/15 text-emerald-200 border-emerald-400/30";

  return <span className={classNames("text-[11px] px-2 py-1 rounded-full border", cls)}>{s}</span>;
}

function EmptyState() {
  return (
    <div className="rounded-2xl border border-white/10 bg-black/20 p-8 text-center">
      <div className="text-xl font-semibold">No contract selected</div>
      <div className="mt-2 text-sm text-white/70">Select a contract or upload a new one.</div>
    </div>
  );
}

function LoadingState() {
  return (
    <div className="rounded-2xl border border-white/10 bg-black/20 p-8">
      <div className="h-6 w-52 animate-pulse rounded bg-white/10" />
      <div className="mt-4 space-y-2">
        <div className="h-4 w-full animate-pulse rounded bg-white/10" />
        <div className="h-4 w-5/6 animate-pulse rounded bg-white/10" />
        <div className="h-4 w-4/6 animate-pulse rounded bg-white/10" />
      </div>
    </div>
  );
}

function ErrorState() {
  return (
    <div className="rounded-2xl border border-red-400/20 bg-red-500/10 p-8">
      <div className="text-lg font-semibold text-red-200">Failed to load contract</div>
      <div className="mt-2 text-sm text-white/70">
        Try selecting the contract again or refresh the page.
      </div>
    </div>
  );
}