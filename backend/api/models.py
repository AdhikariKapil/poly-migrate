from __future__ import annotations

import uuid

from django.db import models


class SavedMappingSpec(models.Model):
    """Stores a validated Declarative Mapping Spec created in the React Flow dashboard."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True, default="")
    source_engine = models.CharField(max_length=64, default="mongodb")
    target_engine = models.CharField(max_length=64, default="postgresql")
    spec = models.JSONField(help_text="Validated MigrationSpec JSON document.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.source_engine} -> {self.target_engine})"


class MigrationJob(models.Model):
    """Tracks an asynchronous Celery migration run and stores its detailed execution report."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"

    class SourceMode(models.TextChoices):
        MONGODB_URL = "mongodb_url", "Live MongoDB URL"
        JSON_FILE = "json_file", "JSON / JSONL Upload"
        CSV_FILE = "csv_file", "CSV Upload"
        API_URL = "api_url", "REST API URL (JSON)"

    class TargetMode(models.TextChoices):
        POSTGRESQL = "postgresql", "PostgreSQL"
        CSV_EXPORT = "csv_export", "CSV Export"
        JSONL_EXPORT = "jsonl_export", "JSONL Export"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mapping_spec = models.ForeignKey(
        SavedMappingSpec,
        on_delete=models.CASCADE,
        related_name="jobs",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    source_mode = models.CharField(
        max_length=20,
        choices=SourceMode.choices,
        default=SourceMode.MONGODB_URL,
    )
    target_mode = models.CharField(
        max_length=20,
        choices=TargetMode.choices,
        default=TargetMode.POSTGRESQL,
    )
    celery_task_id = models.CharField(
        max_length=255, blank=True, default="", db_index=True
    )
    error_message = models.TextField(blank=True, default="")
    progress = models.JSONField(
        default=dict,
        blank=True,
        help_text="Live execution progress updated by the Celery worker while running.",
    )
    result = models.JSONField(
        null=True,
        blank=True,
        help_text="Full execution report returned by migrations_engine.runner.run_migration().",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Job {self.id} [{self.status}] - {self.mapping_spec.name}"
