export type CanonicalType =
  | "string"
  | "text"
  | "integer"
  | "bigint"
  | "float"
  | "decimal"
  | "boolean"
  | "date"
  | "datetime"
  | "uuid"
  | "json";

export type TransformType =
  "none" | "trim" | "lowercase" | "uppercase" | "to_string";

export type SourceMode = "mongodb_url" | "api_url" | "json_file" | "csv_file";

export type TargetMode = "postgresql" | "csv_export" | "jsonl_export";

export type JobStatus = "pending" | "running" | "success" | "failed";

export interface ColumnMapping {
  source_field: string;
  target_column: string;
  target_type: CanonicalType;
  nullable: boolean;
  primary_key: boolean;
  default_value?: string | number | boolean | null;
  transform: TransformType;
}

export interface TableMapping {
  target_table: string;
  source_collection: string;
  parent_table?: string | null;
  parent_fk_column?: string | null;
  source_array_path?: string | null;
  columns: ColumnMapping[];
}

export interface MigrationSpec {
  version: "1.0";
  name: string;
  source_engine: string;
  target_engine: string;
  batch_size: number;
  tables: TableMapping[];
}

export interface SavedMappingSpec {
  id: string;
  name: string;
  description: string;
  source_engine: string;
  target_engine: string;
  spec: MigrationSpec;
  created_at: string;
  updated_at: string;
}

export interface SourceField {
  path: string;
  inferred_type: string;
  nullable: boolean;
  is_array: boolean;
  sample_values: string[];
}

export interface SourceSchema {
  collection: string;
  estimated_count: number;
  fields: SourceField[];
}

export interface UploadResponse {
  file_path: string;
  source_mode: SourceMode;
  original_name: string;
  size_bytes: number;
}

export interface InspectSchemaResponse {
  source_mode: SourceMode;
  collections: string[];
  schema: SourceSchema | null;
}

export interface PreviewSourceResponse {
  collection: string | null;
  count: number;
  rows: Record<string, unknown>[];
}

export interface PreviewTargetResponse {
  table: string;
  count: number;
  rows: Record<string, unknown>[];
}

export interface JobProgress {
  phase?: string;
  message?: string;
  load_order?: string[];
  current_table?: string | null;
  batches_processed?: number;
  docs_read?: number;
  rows_written?: number;
  rows_skipped?: number;
  quarantine_count?: number;
  elapsed_seconds?: number;
  rows_per_second?: number;
}

export interface TableMigrationReport {
  table: string;
  source_collection: string;
  parent_table: string | null;
  batches_processed: number;
  docs_read: number;
  rows_extracted: number;
  rows_written: number;
  rows_skipped: number;
  elapsed_seconds: number;
  rows_per_second: number;
}

export interface MigrationReport {
  status: "success";
  spec_name: string;
  source_engine: string;
  target_engine: string;
  started_at: string;
  finished_at: string;
  total_elapsed_seconds: number;
  load_order: string[];
  total_docs_read: number;
  total_rows_written: number;
  total_rows_skipped: number;
  quarantine_count?: number;
  quarantine_file?: string | null;
  export_files?: Record<string, string>;
  tables: TableMigrationReport[];
}

export interface MigrationJob {
  id: string;
  mapping_spec: string;
  mapping_spec_name: string;
  status: JobStatus;
  source_mode: SourceMode;
  target_mode: TargetMode;
  celery_task_id: string;
  error_message: string;
  progress: JobProgress;
  result: MigrationReport | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface SeedMongoResponse {
  task_id: string;
  status: string;
  users_count: number;
  orders_count: number;
  batch_size: number;
}
