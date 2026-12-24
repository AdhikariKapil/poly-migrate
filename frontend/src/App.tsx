import React, { useEffect, useRef, useState } from "react";
import { MappingCanvas } from "./components/MappingCanvas";
import {
  SourcePanel,
  type ActiveSourceContext,
} from "./components/SourcePanel";
import {
  createSpec,
  getJob,
  listJobs,
  previewSource,
  previewTarget,
  triggerMigration,
} from "./lib/api";
import type {
  MigrationJob,
  MigrationSpec,
  PreviewSourceResponse,
  PreviewTargetResponse,
} from "./types/api";

export function App() {
  const [activeSource, setActiveSource] = useState<ActiveSourceContext | null>(
    null,
  );
  const [preview, setPreview] = useState<PreviewSourceResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  const [targetPreview, setTargetPreview] =
    useState<PreviewTargetResponse | null>(null);
  const [targetPreviewLoading, setTargetPreviewLoading] = useState(false);

  const [activeJob, setActiveJob] = useState<MigrationJob | null>(null);
  const [jobs, setJobs] = useState<MigrationJob[]>([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pollRef = useRef<number | null>(null);

  const refreshJobs = async () => {
    try {
      const data = await listJobs();
      setJobs(data);
    } catch {
      // Ignore transient initial load errors
    }
  };

  useEffect(() => {
    void refreshJobs();
    return () => {
      if (pollRef.current !== null) {
        window.clearInterval(pollRef.current);
      }
    };
  }, []);

  const stopPolling = () => {
    if (pollRef.current !== null) {
      window.clearInterval(pollRef.current);
      pollRef.current = null;
    }
  };

  const startPolling = (jobId: string) => {
    stopPolling();
    pollRef.current = window.setInterval(async () => {
      try {
        const updated = await getJob(jobId);
        setActiveJob(updated);
        if (updated.status === "success" || updated.status === "failed") {
          stopPolling();
          setRunning(false);
          void refreshJobs();
        }
      } catch (err) {
        stopPolling();
        setRunning(false);
        setError(
          err instanceof Error ? err.message : "Failed to poll job status.",
        );
      }
    }, 1500);
  };

  const handlePreviewSource = async () => {
    if (!activeSource) return;
    setPreviewLoading(true);
    setError(null);
    try {
      const res = await previewSource({
        source_mode: activeSource.sourceMode,
        mongo_uri: activeSource.mongoUri,
        mongo_db: activeSource.mongoDb,
        api_url: activeSource.apiUrl,
        json_path: activeSource.jsonPath,
        file_path: activeSource.filePath,
        collection: activeSource.collection,
        limit: 10,
      });
      setPreview(res);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to preview source data.",
      );
    } finally {
      setPreviewLoading(false);
    }
  };

  const handlePreviewTarget = async (tableName: string) => {
    setTargetPreviewLoading(true);
    setError(null);
    try {
      const res = await previewTarget({
        target_table: tableName,
        target_dsn: activeSource?.targetDsn,
        limit: 10,
      });
      setTargetPreview(res);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to preview destination table.",
      );
    } finally {
      setTargetPreviewLoading(false);
    }
  };

  const handleRunMigration = async (spec: MigrationSpec) => {
    if (!activeSource) return;
    setRunning(true);
    setError(null);
    setTargetPreview(null);

    try {
      const uniqueName = `${spec.name}_${Date.now().toString(36)}`;
      const savedSpec = await createSpec({
        name: uniqueName,
        description: `Created from React Flow (${activeSource.sourceMode})`,
        spec: { ...spec, name: uniqueName },
      });

      const job = await triggerMigration({
        mapping_spec_id: savedSpec.id,
        source_mode: activeSource.sourceMode,
        mongo_uri: activeSource.mongoUri,
        mongo_db: activeSource.mongoDb,
        api_url: activeSource.apiUrl,
        json_path: activeSource.jsonPath,
        collection: activeSource.collection,
        file_path: activeSource.filePath,
        target_dsn: activeSource.targetDsn,
        cleanup_file: false,
      });

      setActiveJob(job);
      startPolling(job.id);
    } catch (err) {
      setRunning(false);
      setError(
        err instanceof Error ? err.message : "Failed to trigger migration.",
      );
    }
  };

  const sourceEngine =
    activeSource?.sourceMode === "mongodb_url"
      ? "mongodb"
      : activeSource?.sourceMode === "csv_file"
        ? "csv"
        : "json";

  const previewKeys =
    preview && preview.rows.length > 0
      ? Array.from(new Set(preview.rows.flatMap((row) => Object.keys(row))))
      : [];

  const targetPreviewKeys =
    targetPreview && targetPreview.rows.length > 0
      ? Array.from(
          new Set(targetPreview.rows.flatMap((row) => Object.keys(row))),
        )
      : [];

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <div>
          <h1 style={styles.title}>poly-migrate</h1>
          <div style={styles.subtitle}>
            Visual NoSQL / API / File → PostgreSQL Migration Platform
          </div>
        </div>
        <a
          href="http://localhost:8000/api/docs/"
          target="_blank"
          rel="noreferrer"
          style={styles.docsLink}
        >
          API Docs ↗
        </a>
      </header>

      {error && <div style={styles.error}>{error}</div>}

      <main style={styles.grid}>
        <aside style={styles.sidebar}>
          <SourcePanel
            onSchemaLoaded={(ctx) => {
              setActiveSource(ctx);
              setPreview(null);
              setError(null);
            }}
          />

          <div style={styles.historyPanel}>
            <div style={styles.historyHeader}>
              <h3 style={{ margin: 0, fontSize: 14 }}>Recent Jobs</h3>
              <button
                type="button"
                onClick={() => void refreshJobs()}
                style={styles.refreshBtn}
              >
                Refresh
              </button>
            </div>
            {jobs.length === 0 ? (
              <div style={styles.muted}>No jobs yet.</div>
            ) : (
              <div style={styles.jobList}>
                {jobs.slice(0, 8).map((job) => (
                  <button
                    key={job.id}
                    type="button"
                    onClick={() => {
                      setActiveJob(job);
                      setTargetPreview(null);
                    }}
                    style={{
                      ...styles.jobItem,
                      ...(activeJob?.id === job.id ? styles.jobItemActive : {}),
                    }}
                  >
                    <div style={{ fontWeight: 600, fontSize: 12 }}>
                      {job.mapping_spec_name}
                    </div>
                    <div style={styles.muted}>
                      {job.status.toUpperCase()} • {job.source_mode}
                    </div>
                    {job.progress?.message && (
                      <div
                        style={{ fontSize: 10, color: "#58a6ff", marginTop: 2 }}
                      >
                        {job.progress.message}
                      </div>
                    )}
                  </button>
                ))}
              </div>
            )}
          </div>
        </aside>

        <section style={styles.main}>
          {activeSource && (
            <div style={styles.previewBar}>
              <div>
                <strong>Active Source:</strong> {activeSource.collection} (
                {activeSource.sourceMode})
              </div>
              <button
                type="button"
                disabled={previewLoading}
                onClick={() => void handlePreviewSource()}
                style={styles.previewBtn}
              >
                {previewLoading
                  ? "Loading Preview..."
                  : "Preview Source (10 rows)"}
              </button>
            </div>
          )}

          {preview && (
            <div style={styles.reportPanel}>
              <div style={styles.reportHeader}>
                <h3 style={{ margin: 0, fontSize: 14 }}>
                  Source Preview: {preview.collection} ({preview.count} rows)
                </h3>
                <button
                  type="button"
                  onClick={() => setPreview(null)}
                  style={styles.refreshBtn}
                >
                  Close
                </button>
              </div>
              {preview.rows.length === 0 ? (
                <div style={styles.muted}>No rows found in this source.</div>
              ) : (
                <div style={{ overflowX: "auto", maxHeight: 260 }}>
                  <table style={styles.table}>
                    <thead>
                      <tr>
                        {previewKeys.map((k) => (
                          <th key={k} style={styles.th}>
                            {k}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {preview.rows.map((row, idx) => (
                        <tr key={idx}>
                          {previewKeys.map((k) => (
                            <td key={k} style={styles.td}>
                              {typeof row[k] === "object" && row[k] !== null
                                ? JSON.stringify(row[k])
                                : String(row[k] ?? "")}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          <MappingCanvas
            schema={activeSource?.response.schema ?? null}
            sourceEngine={sourceEngine}
            onRunMigration={handleRunMigration}
            running={running}
          />

          {activeJob && (
            <div style={styles.reportPanel}>
              <div style={styles.reportHeader}>
                <h3 style={{ margin: 0, fontSize: 15 }}>
                  Job Report: {activeJob.mapping_spec_name}
                </h3>
                <span
                  style={{
                    ...styles.statusBadge,
                    background:
                      activeJob.status === "success"
                        ? "#238636"
                        : activeJob.status === "failed"
                          ? "#da3633"
                          : "#1f6feb",
                  }}
                >
                  {activeJob.status.toUpperCase()}
                </span>
              </div>

              {activeJob.progress &&
                Object.keys(activeJob.progress).length > 0 && (
                  <div style={styles.progressBox}>
                    <div
                      style={{
                        fontWeight: 600,
                        fontSize: 13,
                        color: "#58a6ff",
                      }}
                    >
                      {activeJob.progress.message ||
                        `Phase: ${activeJob.progress.phase ?? "working"}`}
                    </div>
                    <div style={styles.progressMeta}>
                      <span>
                        Table:{" "}
                        <strong>
                          {activeJob.progress.current_table ?? "—"}
                        </strong>
                      </span>
                      <span>
                        Batches:{" "}
                        <strong>
                          {activeJob.progress.batches_processed ?? 0}
                        </strong>
                      </span>
                      <span>
                        Read:{" "}
                        <strong>
                          {(activeJob.progress.docs_read ?? 0).toLocaleString()}
                        </strong>
                      </span>
                      <span>
                        Written:{" "}
                        <strong>
                          {(
                            activeJob.progress.rows_written ?? 0
                          ).toLocaleString()}
                        </strong>
                      </span>
                      <span>
                        Skipped:{" "}
                        <strong>
                          {(
                            activeJob.progress.rows_skipped ?? 0
                          ).toLocaleString()}
                        </strong>
                      </span>
                      <span>
                        Speed:{" "}
                        <strong>
                          {(
                            activeJob.progress.rows_per_second ?? 0
                          ).toLocaleString()}{" "}
                          rows/s
                        </strong>
                      </span>
                      <span>
                        Elapsed:{" "}
                        <strong>
                          {activeJob.progress.elapsed_seconds ?? 0}s
                        </strong>
                      </span>
                    </div>
                  </div>
                )}

              {activeJob.error_message && (
                <div style={styles.error}>{activeJob.error_message}</div>
              )}

              {activeJob.result && (
                <>
                  <div style={styles.statsRow}>
                    <div style={styles.statCard}>
                      <div style={styles.statLabel}>Docs Read</div>
                      <div style={styles.statValue}>
                        {activeJob.result.total_docs_read.toLocaleString()}
                      </div>
                    </div>
                    <div style={styles.statCard}>
                      <div style={styles.statLabel}>Rows Written</div>
                      <div style={styles.statValue}>
                        {activeJob.result.total_rows_written.toLocaleString()}
                      </div>
                    </div>
                    <div style={styles.statCard}>
                      <div style={styles.statLabel}>Rows Skipped</div>
                      <div style={styles.statValue}>
                        {activeJob.result.total_rows_skipped.toLocaleString()}
                      </div>
                    </div>
                    <div style={styles.statCard}>
                      <div style={styles.statLabel}>Total Time</div>
                      <div style={styles.statValue}>
                        {activeJob.result.total_elapsed_seconds}s
                      </div>
                    </div>
                  </div>

                  <table style={styles.table}>
                    <thead>
                      <tr>
                        <th style={styles.th}>Table</th>
                        <th style={styles.th}>Docs Read</th>
                        <th style={styles.th}>Rows Written</th>
                        <th style={styles.th}>Skipped</th>
                        <th style={styles.th}>Time (s)</th>
                        <th style={styles.th}>Rows/s</th>
                        <th style={styles.th}>Inspect</th>
                      </tr>
                    </thead>
                    <tbody>
                      {activeJob.result.tables.map((t) => (
                        <tr key={t.table}>
                          <td style={styles.td}>{t.table}</td>
                          <td style={styles.td}>
                            {t.docs_read.toLocaleString()}
                          </td>
                          <td style={styles.td}>
                            {t.rows_written.toLocaleString()}
                          </td>
                          <td style={styles.td}>
                            {t.rows_skipped.toLocaleString()}
                          </td>
                          <td style={styles.td}>{t.elapsed_seconds}</td>
                          <td style={styles.td}>
                            {t.rows_per_second.toLocaleString()}
                          </td>
                          <td style={styles.td}>
                            <button
                              type="button"
                              disabled={targetPreviewLoading}
                              onClick={() => void handlePreviewTarget(t.table)}
                              style={styles.previewBtn}
                            >
                              Preview Destination
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              )}
            </div>
          )}

          {targetPreview && (
            <div style={styles.reportPanel}>
              <div style={styles.reportHeader}>
                <h3 style={{ margin: 0, fontSize: 14 }}>
                  Destination Preview: {targetPreview.table} (
                  {targetPreview.count} rows)
                </h3>
                <button
                  type="button"
                  onClick={() => setTargetPreview(null)}
                  style={styles.refreshBtn}
                >
                  Close
                </button>
              </div>
              {targetPreview.rows.length === 0 ? (
                <div style={styles.muted}>
                  No rows found in destination table.
                </div>
              ) : (
                <div style={{ overflowX: "auto", maxHeight: 260 }}>
                  <table style={styles.table}>
                    <thead>
                      <tr>
                        {targetPreviewKeys.map((k) => (
                          <th key={k} style={styles.th}>
                            {k}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {targetPreview.rows.map((row, idx) => (
                        <tr key={idx}>
                          {targetPreviewKeys.map((k) => (
                            <td key={k} style={styles.td}>
                              {typeof row[k] === "object" && row[k] !== null
                                ? JSON.stringify(row[k])
                                : String(row[k] ?? "")}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: {
    minHeight: "100vh",
    background: "#0d1117",
    color: "#e6edf3",
    fontFamily: "system-ui, -apple-system, sans-serif",
    padding: 20,
    boxSizing: "border-box",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 16,
    paddingBottom: 12,
    borderBottom: "1px solid #30363d",
  },
  title: { margin: 0, fontSize: 22, fontWeight: 700 },
  subtitle: { fontSize: 12, color: "#8b949e", marginTop: 2 },
  docsLink: {
    padding: "6px 12px",
    borderRadius: 6,
    border: "1px solid #30363d",
    color: "#58a6ff",
    textDecoration: "none",
    fontSize: 12,
  },
  grid: {
    display: "grid",
    gridTemplateColumns: "340px 1fr",
    gap: 16,
    alignItems: "start",
  },
  sidebar: { display: "flex", flexDirection: "column", gap: 16 },
  main: { display: "flex", flexDirection: "column", gap: 16, minWidth: 0 },
  previewBar: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    background: "#161b22",
    border: "1px solid #30363d",
    borderRadius: 8,
    padding: "10px 14px",
    fontSize: 13,
  },
  previewBtn: {
    padding: "5px 10px",
    borderRadius: 6,
    border: "1px solid #1f6feb",
    background: "#1f6feb22",
    color: "#58a6ff",
    fontWeight: 600,
    fontSize: 11,
    cursor: "pointer",
  },
  historyPanel: {
    background: "#161b22",
    border: "1px solid #30363d",
    borderRadius: 8,
    padding: 16,
  },
  historyHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 10,
  },
  refreshBtn: {
    padding: "4px 8px",
    borderRadius: 4,
    border: "1px solid #30363d",
    background: "#21262d",
    color: "#e6edf3",
    fontSize: 11,
    cursor: "pointer",
  },
  jobList: { display: "flex", flexDirection: "column", gap: 6 },
  jobItem: {
    textAlign: "left",
    padding: 8,
    borderRadius: 6,
    border: "1px solid #30363d",
    background: "#0d1117",
    color: "#e6edf3",
    cursor: "pointer",
  },
  jobItemActive: { borderColor: "#1f6feb", background: "#111c2d" },
  reportPanel: {
    background: "#161b22",
    border: "1px solid #30363d",
    borderRadius: 8,
    padding: 16,
    display: "flex",
    flexDirection: "column",
    gap: 12,
  },
  reportHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
  },
  progressBox: {
    background: "#0d1117",
    border: "1px solid #1f6feb55",
    borderRadius: 6,
    padding: 10,
    display: "flex",
    flexDirection: "column",
    gap: 6,
  },
  progressMeta: {
    display: "flex",
    flexWrap: "wrap",
    gap: 12,
    fontSize: 12,
    color: "#c9d1d9",
  },
  statusBadge: {
    padding: "3px 10px",
    borderRadius: 12,
    fontSize: 11,
    fontWeight: 700,
    color: "#fff",
  },
  statsRow: {
    display: "grid",
    gridTemplateColumns: "repeat(4, 1fr)",
    gap: 10,
  },
  statCard: {
    background: "#0d1117",
    border: "1px solid #30363d",
    borderRadius: 6,
    padding: 10,
  },
  statLabel: { fontSize: 11, color: "#8b949e" },
  statValue: { fontSize: 18, fontWeight: 700, marginTop: 4 },
  table: { width: "100%", borderCollapse: "collapse", fontSize: 12 },
  th: {
    textAlign: "left",
    padding: "6px 8px",
    borderBottom: "1px solid #30363d",
    color: "#8b949e",
    whiteSpace: "nowrap",
  },
  td: {
    padding: "6px 8px",
    borderBottom: "1px solid #21262d",
    whiteSpace: "nowrap",
  },
  muted: { fontSize: 11, color: "#8b949e" },
  error: {
    padding: 10,
    borderRadius: 6,
    background: "#f8514922",
    border: "1px solid #f85149",
    color: "#ff7b72",
    fontSize: 12,
    marginBottom: 12,
  },
};

export default App;
