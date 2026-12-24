from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from api.models import MigrationJob
from connectors.api.source import ApiJsonSourceConnector
from connectors.base import BaseSourceConnector, BaseTargetConnector
from connectors.files.source import CsvSourceConnector, JsonSourceConnector
from connectors.files.target import CsvTargetConnector, JsonlTargetConnector
from connectors.mongo.source import MongoSourceConnector
from connectors.postgres.target import PostgresTargetConnector
from mapping.schema import MigrationSpec
from migrations_engine.runner import run_migration
from scripts.seed_mongo import seed_mongo

logger = logging.getLogger(__name__)

EXPORT_BASE_DIR = Path("/tmp/poly_migrate_exports")


def _get_default_postgres_dsn() -> str:
    target_dsn = settings.DATABASES["default"]
    return (
        f"postgresql://{target_dsn['USER']}:{target_dsn['PASSWORD']}"
        f"@{target_dsn['HOST']}:{target_dsn['PORT']}/{target_dsn['NAME']}"
    )


def _build_source_connector(
    source_mode: str,
    source_config: dict[str, Any],
) -> BaseSourceConnector:
    """Instantiate the matching SourceConnector for the requested input mode."""
    if source_mode == MigrationJob.SourceMode.MONGODB_URL:
        uri = source_config.get("mongo_uri") or settings.MONGO_URI
        database = source_config.get("mongo_db") or settings.MONGO_DB_NAME
        return MongoSourceConnector(uri=uri, database=database)

    if source_mode == MigrationJob.SourceMode.API_URL:
        api_url = source_config.get("api_url")
        if not api_url:
            raise ValueError("Missing 'api_url' in source_config for mode 'api_url'.")
        return ApiJsonSourceConnector(
            url=api_url,
            json_path=source_config.get("json_path") or None,
            collection_name=source_config.get("collection") or "api_data",
        )

    file_path = source_config.get("file_path")
    if not file_path:
        raise ValueError(
            f"Missing 'file_path' in source_config for mode '{source_mode}'."
        )

    if source_mode == MigrationJob.SourceMode.JSON_FILE:
        return JsonSourceConnector(file_path=file_path)

    if source_mode == MigrationJob.SourceMode.CSV_FILE:
        return CsvSourceConnector(file_path=file_path)

    raise ValueError(f"Unsupported source_mode: {source_mode}")


def _build_target_connector(
    job_id: str,
    target_mode: str,
    config: dict[str, Any],
) -> BaseTargetConnector:
    """Instantiate the matching TargetConnector for PostgreSQL, CSV export, or JSONL export."""
    job_export_dir = EXPORT_BASE_DIR / job_id

    if target_mode == MigrationJob.TargetMode.CSV_EXPORT:
        return CsvTargetConnector(output_dir=job_export_dir)

    if target_mode == MigrationJob.TargetMode.JSONL_EXPORT:
        return JsonlTargetConnector(output_dir=job_export_dir)

    dsn = config.get("target_dsn") or _get_default_postgres_dsn()
    return PostgresTargetConnector(dsn)


@shared_task(bind=True)
def execute_migration_job(
    self,
    job_id: str,
    source_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Asynchronously execute a MigrationJob, stream live progress, and persist the report."""
    config = source_config or {}
    job = MigrationJob.objects.select_related("mapping_spec").get(id=job_id)

    job.status = MigrationJob.Status.RUNNING
    job.celery_task_id = self.request.id or ""
    job.started_at = timezone.now()
    job.error_message = ""
    job.progress = {
        "phase": "starting",
        "message": "Connecting to source and target...",
        "current_table": None,
        "batches_processed": 0,
        "docs_read": 0,
        "rows_written": 0,
        "rows_skipped": 0,
        "quarantine_count": 0,
        "elapsed_seconds": 0.0,
        "rows_per_second": 0.0,
    }
    job.save(
        update_fields=[
            "status",
            "celery_task_id",
            "started_at",
            "error_message",
            "progress",
        ]
    )

    temp_file_path: Path | None = None
    if job.source_mode in (
        MigrationJob.SourceMode.JSON_FILE,
        MigrationJob.SourceMode.CSV_FILE,
    ):
        raw_path = config.get("file_path")
        if raw_path:
            temp_file_path = Path(raw_path)

    quarantine_path = EXPORT_BASE_DIR / str(job.id) / "quarantine.jsonl"

    def _on_progress(payload: dict[str, Any]) -> None:
        job.progress = payload
        job.save(update_fields=["progress"])

    try:
        spec = MigrationSpec.model_validate(job.mapping_spec.spec)
        source_connector = _build_source_connector(job.source_mode, config)
        target_connector = _build_target_connector(str(job.id), job.target_mode, config)

        with source_connector as src, target_connector as tgt:
            report = run_migration(
                spec,
                src,
                tgt,
                on_progress=_on_progress,
                quarantine_path=quarantine_path,
            )

        if isinstance(target_connector, (CsvTargetConnector, JsonlTargetConnector)):
            report["export_files"] = target_connector.output_files
        else:
            report["export_files"] = {}

        job.status = MigrationJob.Status.SUCCESS
        job.result = report
        job.finished_at = timezone.now()
        job.save(update_fields=["status", "result", "finished_at"])
        return report

    except Exception as exc:
        logger.exception("Celery task failed for MigrationJob %s", job_id)
        job.status = MigrationJob.Status.FAILED
        job.error_message = str(exc)
        job.progress = {
            **job.progress,
            "phase": "failed",
            "message": f"Failed: {exc}",
        }
        job.finished_at = timezone.now()
        job.save(update_fields=["status", "error_message", "progress", "finished_at"])
        raise

    finally:
        if (
            temp_file_path
            and temp_file_path.exists()
            and config.get("cleanup_file", True)
        ):
            try:
                temp_file_path.unlink()
                logger.info("Cleaned up temporary upload file: %s", temp_file_path)
            except OSError:
                logger.warning(
                    "Failed to remove temporary upload file: %s", temp_file_path
                )


@shared_task(bind=True)
def seed_mongo_task(
    self,
    users_count: int = 1000,
    orders_count: int = 1000,
    batch_size: int = 5000,
) -> dict[str, Any]:
    """Asynchronously seed MongoDB with dynamic test data."""
    logger.info(
        "Starting seed_mongo_task: users=%d, orders=%d, batch_size=%d",
        users_count,
        orders_count,
        batch_size,
    )
    return seed_mongo(
        users_count=users_count, orders_count=orders_count, batch_size=batch_size
    )
