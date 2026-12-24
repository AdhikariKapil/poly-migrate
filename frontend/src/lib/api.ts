import type {
  InspectSchemaResponse,
  MigrationJob,
  MigrationSpec,
  PreviewSourceResponse,
  PreviewTargetResponse,
  SavedMappingSpec,
  SeedMongoResponse,
  SourceMode,
  TargetMode,
  UploadResponse,
} from "../types/api";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, init);

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (typeof errBody?.detail === "string") {
        message = errBody.detail;
      } else {
        message = JSON.stringify(errBody);
      }
    } catch {
      // keep fallback HTTP status message
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export async function uploadSourceFile(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return requestJson<UploadResponse>("/upload/", {
    method: "POST",
    body: formData,
  });
}

export interface InspectSchemaPayload {
  source_mode: SourceMode;
  mongo_uri?: string;
  mongo_db?: string;
  api_url?: string;
  json_path?: string;
  file_path?: string;
  collection?: string;
  sample_size?: number;
}

export async function inspectSchema(
  payload: InspectSchemaPayload,
): Promise<InspectSchemaResponse> {
  return requestJson<InspectSchemaResponse>("/inspect-schema/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export interface PreviewSourcePayload {
  source_mode: SourceMode;
  mongo_uri?: string;
  mongo_db?: string;
  api_url?: string;
  json_path?: string;
  file_path?: string;
  collection?: string;
  limit?: number;
}

export async function previewSource(
  payload: PreviewSourcePayload,
): Promise<PreviewSourceResponse> {
  return requestJson<PreviewSourceResponse>("/preview-source/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export interface PreviewTargetPayload {
  target_table: string;
  target_dsn?: string;
  limit?: number;
}

export async function previewTarget(
  payload: PreviewTargetPayload,
): Promise<PreviewTargetResponse> {
  return requestJson<PreviewTargetResponse>("/preview-target/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function listSpecs(): Promise<SavedMappingSpec[]> {
  return requestJson<SavedMappingSpec[]>("/specs/");
}

export interface CreateSpecPayload {
  name: string;
  description?: string;
  spec: MigrationSpec;
}

export async function createSpec(
  payload: CreateSpecPayload,
): Promise<SavedMappingSpec> {
  return requestJson<SavedMappingSpec>("/specs/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export interface TriggerMigrationPayload {
  mapping_spec_id: string;
  source_mode: SourceMode;
  target_mode: TargetMode;
  mongo_uri?: string;
  mongo_db?: string;
  api_url?: string;
  json_path?: string;
  collection?: string;
  file_path?: string;
  target_dsn?: string;
  cleanup_file?: boolean;
}

export async function triggerMigration(
  payload: TriggerMigrationPayload,
): Promise<MigrationJob> {
  return requestJson<MigrationJob>("/migrations/trigger/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function listJobs(): Promise<MigrationJob[]> {
  return requestJson<MigrationJob[]>("/jobs/");
}

export async function getJob(jobId: string): Promise<MigrationJob> {
  return requestJson<MigrationJob>(`/jobs/${jobId}/`);
}

export function getJobDownloadUrl(
  jobId: string,
  kind: "export" | "quarantine",
  table?: string,
): string {
  const params = new URLSearchParams({ kind });
  if (table) params.set("table", table);
  return `${API_BASE_URL}/jobs/${jobId}/download/?${params.toString()}`;
}

export interface SeedMongoPayload {
  users_count: number;
  orders_count: number;
  batch_size: number;
}

export async function seedMongo(
  payload: SeedMongoPayload,
): Promise<SeedMongoResponse> {
  return requestJson<SeedMongoResponse>("/seed-mongo/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}
