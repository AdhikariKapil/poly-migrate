import React, { useRef, useState } from "react";
import { inspectSchema, seedMongo, uploadSourceFile } from "../lib/api";
import type {
  InspectSchemaResponse,
  SourceMode,
  TargetMode,
} from "../types/api";

export interface ActiveSourceContext {
  sourceMode: SourceMode;
  targetMode: TargetMode;
  mongoUri?: string;
  mongoDb?: string;
  apiUrl?: string;
  jsonPath?: string;
  filePath?: string;
  targetDsn?: string;
  collection: string;
  response: InspectSchemaResponse;
}

interface SourcePanelProps {
  onSchemaLoaded: (ctx: ActiveSourceContext) => void;
  onTargetChange?: (targetMode: TargetMode, targetDsn: string) => void;
}

export const SourcePanel: React.FC<SourcePanelProps> = ({
  onSchemaLoaded,
  onTargetChange,
}) => {
  const [sourceMode, setSourceMode] = useState<SourceMode>("mongodb_url");
  const [targetMode, setTargetMode] = useState<TargetMode>("postgresql");
  const [mongoUri, setMongoUri] = useState("");
  const [mongoDb, setMongoDb] = useState("");
  const [apiUrl, setApiUrl] = useState("");
  const [jsonPath, setJsonPath] = useState("");
  const [targetDsn, setTargetDsn] = useState("");
  const [filePath, setFilePath] = useState("");
  const [uploadedName, setUploadedName] = useState("");
  const [collections, setCollections] = useState<string[]>([]);
  const [selectedCollection, setSelectedCollection] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);

  const [seedUsers, setSeedUsers] = useState(10000);
  const [seedOrders, setSeedOrders] = useState(10000);
  const [seedBatch, setSeedBatch] = useState(5000);
  const [seedStatus, setSeedStatus] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const runInspect = async (
    mode: SourceMode,
    options?: {
      file?: string;
      collection?: string;
      nextTargetMode?: TargetMode;
    },
  ) => {
    setLoading(true);
    setError(null);
    try {
      const targetFile = options?.file ?? filePath;
      const res = await inspectSchema({
        source_mode: mode,
        mongo_uri:
          mode === "mongodb_url" ? mongoUri.trim() || undefined : undefined,
        mongo_db:
          mode === "mongodb_url" ? mongoDb.trim() || undefined : undefined,
        api_url: mode === "api_url" ? apiUrl.trim() || undefined : undefined,
        json_path:
          mode === "api_url" ? jsonPath.trim() || undefined : undefined,
        file_path:
          mode === "json_file" || mode === "csv_file" ? targetFile : undefined,
        collection: options?.collection || undefined,
      });

      setCollections(res.collections);
      const activeCol = res.schema?.collection ?? res.collections[0] ?? "";
      setSelectedCollection(activeCol);

      onSchemaLoaded({
        sourceMode: mode,
        targetMode: options?.nextTargetMode ?? targetMode,
        mongoUri:
          mode === "mongodb_url" ? mongoUri.trim() || undefined : undefined,
        mongoDb:
          mode === "mongodb_url" ? mongoDb.trim() || undefined : undefined,
        apiUrl: mode === "api_url" ? apiUrl.trim() || undefined : undefined,
        jsonPath: mode === "api_url" ? jsonPath.trim() || undefined : undefined,
        filePath:
          mode === "json_file" || mode === "csv_file" ? targetFile : undefined,
        targetDsn: targetDsn.trim() || undefined,
        collection: activeCol,
        response: res,
      });
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to inspect schema.",
      );
    } finally {
      setLoading(false);
    }
  };

  const handleFileSelected = async (file: File) => {
    setLoading(true);
    setError(null);
    try {
      const uploaded = await uploadSourceFile(file);
      setSourceMode(uploaded.source_mode);
      setFilePath(uploaded.file_path);
      setUploadedName(uploaded.original_name);
      await runInspect(uploaded.source_mode, { file: uploaded.file_path });
    } catch (err) {
      setError(err instanceof Error ? err.message : "File upload failed.");
      setLoading(false);
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files?.[0];
    if (file) void handleFileSelected(file);
  };

  const handleSeed = async () => {
    setSeedStatus("Queueing seed task...");
    setError(null);
    try {
      const res = await seedMongo({
        users_count: seedUsers,
        orders_count: seedOrders,
        batch_size: seedBatch,
      });
      setSeedStatus(
        `Queued task ${res.task_id.slice(0, 8)} (${res.users_count.toLocaleString()} users, ${res.orders_count.toLocaleString()} orders)`,
      );
    } catch (err) {
      setSeedStatus(null);
      setError(
        err instanceof Error ? err.message : "Failed to queue seed task.",
      );
    }
  };

  return (
    <div style={styles.panel}>
      <h2 style={styles.heading}>1. Source Data</h2>

      <div style={styles.tabs}>
        {(
          [
            ["mongodb_url", "MongoDB"],
            ["api_url", "API URL"],
            ["json_file", "JSON"],
            ["csv_file", "CSV"],
          ] as [SourceMode, string][]
        ).map(([mode, label]) => (
          <button
            key={mode}
            type="button"
            onClick={() => {
              setSourceMode(mode);
              setError(null);
            }}
            style={{
              ...styles.tab,
              ...(sourceMode === mode ? styles.tabActive : {}),
            }}
          >
            {label}
          </button>
        ))}
      </div>

      {sourceMode === "mongodb_url" && (
        <div style={styles.section}>
          <label style={styles.label}>
            MongoDB URI (optional — defaults to .env)
            <input
              type="text"
              placeholder="mongodb://user:pass@host:27017"
              value={mongoUri}
              onChange={(e) => setMongoUri(e.target.value)}
              style={styles.input}
            />
          </label>
          <label style={styles.label}>
            Database Name (optional)
            <input
              type="text"
              placeholder="polymigrate_source"
              value={mongoDb}
              onChange={(e) => setMongoDb(e.target.value)}
              style={styles.input}
            />
          </label>
          <button
            type="button"
            disabled={loading}
            onClick={() => void runInspect("mongodb_url")}
            style={styles.primaryBtn}
          >
            {loading ? "Inspecting..." : "Connect & Inspect Schema"}
          </button>
        </div>
      )}

      {sourceMode === "api_url" && (
        <div style={styles.section}>
          <label style={styles.label}>
            REST API URL (returns JSON)
            <input
              type="text"
              placeholder="https://jsonplaceholder.typicode.com/users"
              value={apiUrl}
              onChange={(e) => setApiUrl(e.target.value)}
              style={styles.input}
            />
          </label>
          <label style={styles.label}>
            JSON Path (optional, e.g. data.items)
            <input
              type="text"
              placeholder="auto-detects root array or data/results"
              value={jsonPath}
              onChange={(e) => setJsonPath(e.target.value)}
              style={styles.input}
            />
          </label>
          <button
            type="button"
            disabled={loading || !apiUrl.trim()}
            onClick={() => void runInspect("api_url")}
            style={styles.primaryBtn}
          >
            {loading ? "Fetching..." : "Fetch & Inspect Schema"}
          </button>
        </div>
      )}

      {(sourceMode === "json_file" || sourceMode === "csv_file") && (
        <div style={styles.section}>
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            style={{
              ...styles.dropZone,
              ...(dragActive ? styles.dropZoneActive : {}),
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept={
                sourceMode === "csv_file" ? ".csv" : ".json,.jsonl,.ndjson"
              }
              style={{ display: "none" }}
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) void handleFileSelected(file);
              }}
            />
            <div style={{ fontWeight: 600 }}>
              {loading
                ? "Uploading & inspecting..."
                : `Drop ${sourceMode === "csv_file" ? ".csv" : ".json / .jsonl"} file here`}
            </div>
            <div style={styles.muted}>or click to browse</div>
            {uploadedName && (
              <div style={styles.badge}>Loaded: {uploadedName}</div>
            )}
          </div>
        </div>
      )}

      {collections.length > 0 && (
        <div style={styles.section}>
          <label style={styles.label}>
            Active Collection
            <select
              value={selectedCollection}
              onChange={(e) => {
                const col = e.target.value;
                setSelectedCollection(col);
                void runInspect(sourceMode, { collection: col });
              }}
              style={styles.input}
            >
              {collections.map((col) => (
                <option key={col} value={col}>
                  {col}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}

      {/* Destination Mode & DSN */}
      <div
        style={{
          ...styles.section,
          borderTop: "1px solid #2e3440",
          paddingTop: 12,
        }}
      >
        <div style={styles.subHeading}>2. Destination</div>
        <div style={styles.tabs}>
          {(
            [
              ["postgresql", "PostgreSQL"],
              ["csv_export", "CSV Export"],
              ["jsonl_export", "JSONL Export"],
            ] as [TargetMode, string][]
          ).map(([mode, label]) => (
            <button
              key={mode}
              type="button"
              onClick={() => {
                setTargetMode(mode);
                onTargetChange?.(mode, targetDsn);
              }}
              style={{
                ...styles.tab,
                ...(targetMode === mode ? styles.tabActive : {}),
              }}
            >
              {label}
            </button>
          ))}
        </div>
        {targetMode === "postgresql" ? (
          <label style={styles.label}>
            PostgreSQL DSN (blank = local Docker Postgres)
            <input
              type="text"
              placeholder="postgresql://user:pass@host:5432/dbname"
              value={targetDsn}
              onChange={(e) => {
                setTargetDsn(e.target.value);
                onTargetChange?.(targetMode, e.target.value);
              }}
              style={styles.input}
            />
          </label>
        ) : (
          <div style={styles.muted}>
            Rows will stream into a downloadable{" "}
            <strong>{targetMode === "csv_export" ? ".csv" : ".jsonl"}</strong>{" "}
            file.
          </div>
        )}
      </div>

      {sourceMode === "mongodb_url" && (
        <div
          style={{
            ...styles.section,
            borderTop: "1px solid #2e3440",
            paddingTop: 12,
          }}
        >
          <div style={styles.subHeading}>Quick Seed Local MongoDB</div>
          <div style={styles.row}>
            <label style={styles.miniLabel}>
              Users
              <input
                type="number"
                value={seedUsers}
                onChange={(e) => setSeedUsers(Number(e.target.value))}
                style={styles.miniInput}
              />
            </label>
            <label style={styles.miniLabel}>
              Orders
              <input
                type="number"
                value={seedOrders}
                onChange={(e) => setSeedOrders(Number(e.target.value))}
                style={styles.miniInput}
              />
            </label>
            <label style={styles.miniLabel}>
              Batch
              <input
                type="number"
                value={seedBatch}
                onChange={(e) => setSeedBatch(Number(e.target.value))}
                style={styles.miniInput}
              />
            </label>
          </div>
          <button
            type="button"
            onClick={() => void handleSeed()}
            style={styles.secondaryBtn}
          >
            Seed via Celery
          </button>
          {seedStatus && <div style={styles.statusText}>{seedStatus}</div>}
        </div>
      )}

      {error && <div style={styles.error}>{error}</div>}
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  panel: {
    background: "#161b22",
    border: "1px solid #30363d",
    borderRadius: 8,
    padding: 16,
    color: "#e6edf3",
    display: "flex",
    flexDirection: "column",
    gap: 12,
  },
  heading: { margin: 0, fontSize: 16, fontWeight: 600 },
  subHeading: {
    fontSize: 13,
    fontWeight: 600,
    color: "#8b949e",
    marginBottom: 4,
  },
  tabs: { display: "flex", gap: 4 },
  tab: {
    flex: 1,
    padding: "6px 6px",
    borderRadius: 6,
    border: "1px solid #30363d",
    background: "#0d1117",
    color: "#8b949e",
    cursor: "pointer",
    fontSize: 11,
  },
  tabActive: { background: "#1f6feb", color: "#fff", borderColor: "#1f6feb" },
  section: { display: "flex", flexDirection: "column", gap: 8 },
  label: {
    display: "flex",
    flexDirection: "column",
    gap: 4,
    fontSize: 12,
    color: "#c9d1d9",
  },
  miniLabel: {
    display: "flex",
    flexDirection: "column",
    gap: 2,
    fontSize: 11,
    color: "#8b949e",
    flex: 1,
  },
  row: { display: "flex", gap: 6 },
  input: {
    padding: "6px 8px",
    borderRadius: 6,
    border: "1px solid #30363d",
    background: "#0d1117",
    color: "#e6edf3",
    fontSize: 12,
  },
  miniInput: {
    padding: "4px 6px",
    borderRadius: 4,
    border: "1px solid #30363d",
    background: "#0d1117",
    color: "#e6edf3",
    fontSize: 12,
    width: "100%",
    boxSizing: "border-box",
  },
  primaryBtn: {
    padding: "8px 12px",
    borderRadius: 6,
    border: "none",
    background: "#238636",
    color: "#fff",
    fontWeight: 600,
    cursor: "pointer",
    fontSize: 13,
  },
  secondaryBtn: {
    padding: "6px 10px",
    borderRadius: 6,
    border: "1px solid #30363d",
    background: "#21262d",
    color: "#e6edf3",
    cursor: "pointer",
    fontSize: 12,
  },
  dropZone: {
    border: "2px dashed #30363d",
    borderRadius: 8,
    padding: 20,
    textAlign: "center",
    cursor: "pointer",
    background: "#0d1117",
  },
  dropZoneActive: { borderColor: "#1f6feb", background: "#111c2d" },
  muted: { fontSize: 11, color: "#8b949e", marginTop: 4 },
  badge: {
    marginTop: 8,
    display: "inline-block",
    padding: "2px 8px",
    borderRadius: 12,
    background: "#1f6feb33",
    color: "#58a6ff",
    fontSize: 11,
  },
  statusText: { fontSize: 11, color: "#3fb950" },
  error: {
    padding: 8,
    borderRadius: 6,
    background: "#f8514922",
    border: "1px solid #f85149",
    color: "#ff7b72",
    fontSize: 12,
  },
};
