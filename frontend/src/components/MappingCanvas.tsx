import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Background,
  Controls,
  ReactFlow,
  addEdge,
  useEdgesState,
  useNodesState,
  type Connection,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";

import type {
  CanonicalType,
  ColumnMapping,
  MigrationSpec,
  SourceField,
  SourceSchema,
  TransformType,
} from "../types/api";

interface MappingCanvasProps {
  schema: SourceSchema | null;
  sourceEngine: string;
  onRunMigration: (spec: MigrationSpec) => void;
  running: boolean;
}

const CANONICAL_TYPES: CanonicalType[] = [
  "string",
  "text",
  "integer",
  "bigint",
  "float",
  "decimal",
  "boolean",
  "date",
  "datetime",
  "uuid",
  "json",
];

const TRANSFORMS: TransformType[] = [
  "none",
  "trim",
  "lowercase",
  "uppercase",
  "to_string",
];

function guessCanonicalType(inferred: string): CanonicalType {
  switch (inferred) {
    case "integer":
      return "integer";
    case "float":
      return "float";
    case "boolean":
      return "boolean";
    case "datetime":
      return "datetime";
    case "object_id":
    case "string":
    default:
      return "string";
  }
}

function toSqlIdentifier(path: string): string {
  if (path === "_id") return "id";
  return path
    .replace(/\./g, "_")
    .replace(/[^a-zA-Z0-9_]/g, "_")
    .toLowerCase();
}

interface TargetConfig {
  target_column: string;
  target_type: CanonicalType;
  transform: TransformType;
  primary_key: boolean;
  nullable: boolean;
}

export const MappingCanvas: React.FC<MappingCanvasProps> = ({
  schema,
  sourceEngine,
  onRunMigration,
  running,
}) => {
  const [specName, setSpecName] = useState("ui_migration_spec");
  const [targetTable, setTargetTable] = useState("pg_migrated");
  const [batchSize, setBatchSize] = useState(5000);
  const [configs, setConfigs] = useState<Record<string, TargetConfig>>({});

  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);

  const scalarFields: SourceField[] = useMemo(() => {
    if (!schema) return [];
    return schema.fields.filter((f) => !f.is_array && !f.path.includes("[]"));
  }, [schema]);

  useEffect(() => {
    if (!schema) {
      setNodes([]);
      setEdges([]);
      setConfigs({});
      return;
    }

    setTargetTable(`pg_${toSqlIdentifier(schema.collection)}`);
    setSpecName(`${sourceEngine}_to_pg_${toSqlIdentifier(schema.collection)}`);

    const initialConfigs: Record<string, TargetConfig> = {};
    const newNodes: Node[] = [];
    const newEdges: Edge[] = [];

    scalarFields.forEach((field, idx) => {
      const y = idx * 64;
      const colName = toSqlIdentifier(field.path);
      const isPk = field.path === "_id" || field.path === "id";

      initialConfigs[field.path] = {
        target_column: colName,
        target_type: guessCanonicalType(field.inferred_type),
        transform: isPk ? "none" : "none",
        primary_key: isPk,
        nullable: isPk ? false : field.nullable,
      };

      newNodes.push({
        id: `src:${field.path}`,
        position: { x: 40, y },
        data: { label: `${field.path} (${field.inferred_type})` },
        sourcePosition: "right" as any,
        style: {
          background: "#0d1117",
          color: "#58a6ff",
          border: "1px solid #30363d",
          borderRadius: 6,
          padding: "6px 10px",
          fontSize: 12,
          width: 220,
        },
      });

      newNodes.push({
        id: `tgt:${field.path}`,
        position: { x: 420, y },
        data: {
          label: `${colName} : ${initialConfigs[field.path].target_type}`,
        },
        targetPosition: "left" as any,
        style: {
          background: "#0d1117",
          color: "#3fb950",
          border: isPk ? "1px solid #d29922" : "1px solid #30363d",
          borderRadius: 6,
          padding: "6px 10px",
          fontSize: 12,
          width: 220,
        },
      });

      newEdges.push({
        id: `edge:${field.path}`,
        source: `src:${field.path}`,
        target: `tgt:${field.path}`,
        animated: true,
        style: { stroke: "#58a6ff" },
      });
    });

    setConfigs(initialConfigs);
    setNodes(newNodes);
    setEdges(newEdges);
  }, [schema, scalarFields, sourceEngine, setNodes, setEdges]);

  const onConnect = useCallback(
    (connection: Connection) => {
      setEdges((eds) => addEdge({ ...connection, animated: true }, eds));
    },
    [setEdges],
  );

  const handleRun = () => {
    if (!schema) return;

    const columns: ColumnMapping[] = [];
    for (const edge of edges) {
      const srcPath = edge.source.replace(/^src:/, "");
      const tgtKey = edge.target.replace(/^tgt:/, "");
      const cfg = configs[tgtKey];
      if (!cfg) continue;

      columns.push({
        source_field: srcPath,
        target_column: cfg.target_column,
        target_type: cfg.target_type,
        nullable: cfg.nullable,
        primary_key: cfg.primary_key,
        transform: cfg.transform,
      });
    }

    const spec: MigrationSpec = {
      version: "1.0",
      name: specName,
      source_engine: sourceEngine,
      target_engine: "postgresql",
      batch_size: batchSize,
      tables: [
        {
          target_table: targetTable,
          source_collection: schema.collection,
          columns,
        },
      ],
    };

    onRunMigration(spec);
  };

  if (!schema) {
    return (
      <div style={styles.empty}>
        Load a MongoDB collection, JSON/JSONL, or CSV file on the left to start
        visual mapping.
      </div>
    );
  }

  return (
    <div style={styles.container}>
      <div style={styles.toolbar}>
        <label style={styles.label}>
          Spec Name
          <input
            value={specName}
            onChange={(e) => setSpecName(e.target.value)}
            style={styles.input}
          />
        </label>
        <label style={styles.label}>
          Target Table
          <input
            value={targetTable}
            onChange={(e) => setTargetTable(e.target.value)}
            style={styles.input}
          />
        </label>
        <label style={styles.label}>
          Batch Size
          <input
            type="number"
            value={batchSize}
            onChange={(e) => setBatchSize(Number(e.target.value))}
            style={{ ...styles.input, width: 90 }}
          />
        </label>
        <button
          type="button"
          disabled={running || edges.length === 0}
          onClick={handleRun}
          style={styles.runBtn}
        >
          {running ? "Running..." : `Run Migration (${edges.length} cols)`}
        </button>
      </div>

      <div style={styles.canvasWrap}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          fitView
        >
          <Background color="#30363d" gap={16} />
          <Controls />
        </ReactFlow>
      </div>

      <div style={styles.tableWrap}>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Source Field</th>
              <th style={styles.th}>Target Column</th>
              <th style={styles.th}>SQL Type</th>
              <th style={styles.th}>Transform</th>
              <th style={styles.th}>PK</th>
            </tr>
          </thead>
          <tbody>
            {scalarFields.map((field) => {
              const cfg = configs[field.path];
              if (!cfg) return null;
              return (
                <tr key={field.path}>
                  <td style={styles.td}>{field.path}</td>
                  <td style={styles.td}>
                    <input
                      value={cfg.target_column}
                      onChange={(e) =>
                        setConfigs((prev) => ({
                          ...prev,
                          [field.path]: {
                            ...cfg,
                            target_column: e.target.value,
                          },
                        }))
                      }
                      style={styles.cellInput}
                    />
                  </td>
                  <td style={styles.td}>
                    <select
                      value={cfg.target_type}
                      onChange={(e) =>
                        setConfigs((prev) => ({
                          ...prev,
                          [field.path]: {
                            ...cfg,
                            target_type: e.target.value as CanonicalType,
                          },
                        }))
                      }
                      style={styles.cellInput}
                    >
                      {CANONICAL_TYPES.map((t) => (
                        <option key={t} value={t}>
                          {t}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td style={styles.td}>
                    <select
                      value={cfg.transform}
                      onChange={(e) =>
                        setConfigs((prev) => ({
                          ...prev,
                          [field.path]: {
                            ...cfg,
                            transform: e.target.value as TransformType,
                          },
                        }))
                      }
                      style={styles.cellInput}
                    >
                      {TRANSFORMS.map((tr) => (
                        <option key={tr} value={tr}>
                          {tr}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td style={styles.td}>
                    <input
                      type="checkbox"
                      checked={cfg.primary_key}
                      onChange={(e) =>
                        setConfigs((prev) => ({
                          ...prev,
                          [field.path]: {
                            ...cfg,
                            primary_key: e.target.checked,
                          },
                        }))
                      }
                    />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  empty: {
    background: "#161b22",
    border: "1px dashed #30363d",
    borderRadius: 8,
    padding: 40,
    color: "#8b949e",
    textAlign: "center",
    fontSize: 14,
  },
  container: {
    display: "flex",
    flexDirection: "column",
    gap: 12,
    background: "#161b22",
    border: "1px solid #30363d",
    borderRadius: 8,
    padding: 16,
    color: "#e6edf3",
  },
  toolbar: {
    display: "flex",
    gap: 12,
    alignItems: "flex-end",
    flexWrap: "wrap",
  },
  label: {
    display: "flex",
    flexDirection: "column",
    gap: 4,
    fontSize: 11,
    color: "#8b949e",
  },
  input: {
    padding: "6px 8px",
    borderRadius: 6,
    border: "1px solid #30363d",
    background: "#0d1117",
    color: "#e6edf3",
    fontSize: 12,
  },
  runBtn: {
    marginLeft: "auto",
    padding: "8px 16px",
    borderRadius: 6,
    border: "none",
    background: "#238636",
    color: "#fff",
    fontWeight: 600,
    cursor: "pointer",
    fontSize: 13,
  },
  canvasWrap: {
    height: 360,
    border: "1px solid #30363d",
    borderRadius: 6,
    background: "#0d1117",
  },
  tableWrap: { overflowX: "auto" },
  table: { width: "100%", borderCollapse: "collapse", fontSize: 12 },
  th: {
    textAlign: "left",
    padding: "6px 8px",
    borderBottom: "1px solid #30363d",
    color: "#8b949e",
    fontWeight: 600,
  },
  td: { padding: "6px 8px", borderBottom: "1px solid #21262d" },
  cellInput: {
    padding: "4px 6px",
    borderRadius: 4,
    border: "1px solid #30363d",
    background: "#0d1117",
    color: "#e6edf3",
    fontSize: 12,
  },
};
