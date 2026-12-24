import React, { useEffect, useRef, useState } from "react";
import { MappingCanvas } from "./components/MappingCanvas";
import {
  SourcePanel,
  type ActiveSourceContext,
} from "./components/SourcePanel";
import { createSpec, getJob, listJobs, triggerMigration } from "./lib/api";
import type { MigrationJob, MigrationSpec } from "./types/api";

export function App() {
  const [activeSource, setActiveSource] = useState<ActiveSourceContext | null>(
    null,
  );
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
    }, 2000);
  };

  const handleRunMigration = async (spec: MigrationSpec) => {
    if (!activeSource) return;
    setRunning(true);
    setError(null);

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
        file_path: activeSource.filePath,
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

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <div>
          <h1 style={styles.title}>poly-migrate</h1>
          <div style={styles.subtitle}>
            Visual NoSQL / File → PostgreSQL Migration Platform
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
                    onClick={() => setActiveJob(job)}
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
                  </button>
                ))}
              </div>
            )}
          </div>
        </aside>

        <section style={styles.main}>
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
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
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
  },
  td: { padding: "6px 8px", borderBottom: "1px solid #21262d" },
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
