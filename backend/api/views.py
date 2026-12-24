from __future__ import annotations

import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any

import psycopg
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from psycopg import sql
from rest_framework import status, viewsets
from rest_framework.parsers import MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.models import MigrationJob, SavedMappingSpec
from api.serializers import (
    MigrationJobSerializer,
    PreviewSourceSerializer,
    PreviewTargetSerializer,
    SavedMappingSpecSerializer,
    SchemaInspectSerializer,
    SeedMongoSerializer,
    TriggerMigrationSerializer,
)
from api.tasks import (
    _build_source_connector,
    _get_default_postgres_dsn,
    execute_migration_job,
    seed_mongo_task,
)

UPLOAD_DIR = Path("/tmp/poly_migrate_uploads")
ALLOWED_EXTENSIONS = {
    ".json": MigrationJob.SourceMode.JSON_FILE,
    ".jsonl": MigrationJob.SourceMode.JSON_FILE,
    ".ndjson": MigrationJob.SourceMode.JSON_FILE,
    ".csv": MigrationJob.SourceMode.CSV_FILE,
}


def _to_json_safe(value: Any) -> Any:
    """Recursively convert non-JSON types (like ObjectId/datetime) for preview responses."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, list):
        return [_to_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    return str(value)


class SavedMappingSpecViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for validated React Flow mapping specs."""

    queryset = SavedMappingSpec.objects.all()
    serializer_class = SavedMappingSpecSerializer


class MigrationJobViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only endpoints for polling migration job status, live progress, and reports."""

    queryset = MigrationJob.objects.select_related("mapping_spec").all()
    serializer_class = MigrationJobSerializer


class UploadSourceFileView(APIView):
    """Stream-upload a .json, .jsonl, .ndjson, or .csv file to disk."""

    parser_classes = [MultiPartParser]

    def post(self, request: Request) -> Response:
        uploaded = request.FILES.get("file")
        if uploaded is None:
            return Response(
                {
                    "detail": "No file provided. Send multipart form-data with key 'file'."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        suffix = Path(uploaded.name).suffix.lower()
        source_mode = ALLOWED_EXTENSIONS.get(suffix)
        if source_mode is None:
            return Response(
                {
                    "detail": f"Unsupported file extension '{suffix}'. Allowed: .json, .jsonl, .ndjson, .csv"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        dest_path = UPLOAD_DIR / f"{uuid.uuid4()}{suffix}"

        with dest_path.open("wb") as dest:
            for chunk in uploaded.chunks():
                dest.write(chunk)

        return Response(
            {
                "file_path": str(dest_path),
                "source_mode": source_mode,
                "original_name": uploaded.name,
                "size_bytes": uploaded.size,
            },
            status=status.HTTP_201_CREATED,
        )


class InspectSchemaView(APIView):
    """List collections and infer canonical field schemas from MongoDB, API URL, or uploaded file."""

    def post(self, request: Request) -> Response:
        serializer = SchemaInspectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        source_mode = data["source_mode"]
        source_config: dict[str, Any] = {
            "mongo_uri": data.get("mongo_uri"),
            "mongo_db": data.get("mongo_db"),
            "api_url": data.get("api_url"),
            "json_path": data.get("json_path"),
            "collection": data.get("collection"),
            "file_path": data.get("file_path"),
        }

        try:
            connector = _build_source_connector(source_mode, source_config)
            with connector as src:
                collections = src.list_collections()
                target_collection = data.get("collection") or (
                    collections[0] if collections else None
                )

                schema_payload = None
                if target_collection:
                    schema = src.infer_schema(
                        target_collection, sample_size=data["sample_size"]
                    )
                    schema_payload = asdict(schema)

            return Response(
                {
                    "source_mode": source_mode,
                    "collections": collections,
                    "schema": schema_payload,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class PreviewSourceView(APIView):
    """Return a bounded sample of rows/documents from MongoDB URL, API URL, JSON/JSONL, or CSV."""

    def post(self, request: Request) -> Response:
        serializer = PreviewSourceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        source_mode = data["source_mode"]
        source_config: dict[str, Any] = {
            "mongo_uri": data.get("mongo_uri"),
            "mongo_db": data.get("mongo_db"),
            "api_url": data.get("api_url"),
            "json_path": data.get("json_path"),
            "collection": data.get("collection"),
            "file_path": data.get("file_path"),
        }

        try:
            connector = _build_source_connector(source_mode, source_config)
            with connector as src:
                collections = src.list_collections()
                target_collection = data.get("collection") or (
                    collections[0] if collections else None
                )
                if not target_collection:
                    return Response(
                        {"collection": None, "count": 0, "rows": []},
                        status=status.HTTP_200_OK,
                    )

                raw_rows = next(
                    iter(src.read_batches(target_collection, batch_size=data["limit"])),
                    [],
                )
                safe_rows = [_to_json_safe(r) for r in raw_rows[: data["limit"]]]

            return Response(
                {
                    "collection": target_collection,
                    "count": len(safe_rows),
                    "rows": safe_rows,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class PreviewTargetView(APIView):
    """Return a bounded sample of rows written to a destination PostgreSQL table."""

    def post(self, request: Request) -> Response:
        serializer = PreviewTargetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        dsn = data.get("target_dsn") or _get_default_postgres_dsn()
        table_name = data["target_table"]
        limit = data["limit"]

        try:
            with psycopg.connect(dsn) as conn:
                with conn.cursor() as cur:
                    query = sql.SQL("SELECT * FROM {} LIMIT %s").format(
                        sql.Identifier(table_name)
                    )
                    cur.execute(query, (limit,))
                    columns = (
                        [desc[0] for desc in cur.description] if cur.description else []
                    )
                    raw_rows = cur.fetchall()
                    rows = [
                        {col: _to_json_safe(val) for col, val in zip(columns, row)}
                        for row in raw_rows
                    ]

            return Response(
                {
                    "table": table_name,
                    "count": len(rows),
                    "rows": rows,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class JobFileDownloadView(APIView):
    """Download an exported CSV/JSONL file or the quarantine JSONL file for a completed job."""

    def get(self, request: Request, job_id: str) -> Response | FileResponse:
        job = get_object_or_404(MigrationJob, id=job_id)
        report = job.result or {}
        kind = request.query_params.get("kind", "export")

        if kind == "quarantine":
            raw_path = report.get("quarantine_file")
        else:
            table_name = request.query_params.get("table", "")
            export_files = report.get("export_files") or {}
            raw_path = export_files.get(table_name)

        if not raw_path:
            return Response(
                {"detail": "Requested file is not available for this job."},
                status=status.HTTP_404_NOT_FOUND,
            )

        file_path = Path(raw_path)
        if not file_path.exists():
            return Response(
                {"detail": f"File not found on disk: {file_path.name}"},
                status=status.HTTP_404_NOT_FOUND,
            )

        return FileResponse(
            file_path.open("rb"),
            as_attachment=True,
            filename=file_path.name,
        )


class TriggerMigrationView(APIView):
    """Create a MigrationJob and dispatch execute_migration_job to Celery."""

    def post(self, request: Request) -> Response:
        serializer = TriggerMigrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        mapping_spec = get_object_or_404(SavedMappingSpec, id=data["mapping_spec_id"])

        job = MigrationJob.objects.create(
            mapping_spec=mapping_spec,
            source_mode=data["source_mode"],
            target_mode=data["target_mode"],
            status=MigrationJob.Status.PENDING,
            progress={
                "phase": "queued",
                "message": "Queued in Celery worker...",
                "current_table": None,
                "batches_processed": 0,
                "docs_read": 0,
                "rows_written": 0,
                "rows_skipped": 0,
                "quarantine_count": 0,
                "elapsed_seconds": 0.0,
                "rows_per_second": 0.0,
            },
        )

        source_config = {
            "mongo_uri": data.get("mongo_uri"),
            "mongo_db": data.get("mongo_db"),
            "api_url": data.get("api_url"),
            "json_path": data.get("json_path"),
            "collection": data.get("collection"),
            "file_path": data.get("file_path"),
            "target_dsn": data.get("target_dsn") or None,
            "cleanup_file": data.get("cleanup_file", True),
        }

        task = execute_migration_job.delay(str(job.id), source_config)
        job.celery_task_id = task.id or ""
        job.save(update_fields=["celery_task_id"])

        return Response(
            MigrationJobSerializer(job).data,
            status=status.HTTP_202_ACCEPTED,
        )


class SeedMongoView(APIView):
    """Dispatch dynamic MongoDB seeding as an async Celery task."""

    def post(self, request: Request) -> Response:
        serializer = SeedMongoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        task = seed_mongo_task.delay(
            users_count=data["users_count"],
            orders_count=data["orders_count"],
            batch_size=data["batch_size"],
        )

        return Response(
            {
                "task_id": task.id,
                "status": "queued",
                "users_count": data["users_count"],
                "orders_count": data["orders_count"],
                "batch_size": data["batch_size"],
            },
            status=status.HTTP_202_ACCEPTED,
        )
