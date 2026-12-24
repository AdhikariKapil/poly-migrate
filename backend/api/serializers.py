from __future__ import annotations

from pydantic import ValidationError as PydanticValidationError
from rest_framework import serializers

from api.models import MigrationJob, SavedMappingSpec
from mapping.schema import MigrationSpec


class SavedMappingSpecSerializer(serializers.ModelSerializer):
    """Serializes and validates SavedMappingSpec using Pydantic MigrationSpec."""

    class Meta:
        model = SavedMappingSpec
        fields = (
            "id",
            "name",
            "description",
            "source_engine",
            "target_engine",
            "spec",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_spec(self, value: dict) -> dict:
        try:
            validated = MigrationSpec.model_validate(value)
        except PydanticValidationError as exc:
            raise serializers.ValidationError(exc.errors()) from exc
        return validated.model_dump()

    def validate(self, attrs: dict) -> dict:
        spec = attrs.get("spec")
        if spec:
            attrs["source_engine"] = spec["source_engine"]
            attrs["target_engine"] = spec["target_engine"]
        return attrs


class MigrationJobSerializer(serializers.ModelSerializer):
    """Read-only serializer for MigrationJob status polling, live progress, and reports."""

    mapping_spec_name = serializers.CharField(
        source="mapping_spec.name", read_only=True
    )

    class Meta:
        model = MigrationJob
        fields = (
            "id",
            "mapping_spec",
            "mapping_spec_name",
            "status",
            "source_mode",
            "target_mode",
            "celery_task_id",
            "error_message",
            "progress",
            "result",
            "created_at",
            "started_at",
            "finished_at",
        )
        read_only_fields = fields


class TriggerMigrationSerializer(serializers.Serializer):
    """Validates payload for launching an async migration job."""

    mapping_spec_id = serializers.UUIDField()
    source_mode = serializers.ChoiceField(
        choices=MigrationJob.SourceMode.choices,
        default=MigrationJob.SourceMode.MONGODB_URL,
    )
    target_mode = serializers.ChoiceField(
        choices=MigrationJob.TargetMode.choices,
        default=MigrationJob.TargetMode.POSTGRESQL,
    )
    mongo_uri = serializers.CharField(required=False, allow_blank=True)
    mongo_db = serializers.CharField(required=False, allow_blank=True)
    api_url = serializers.CharField(required=False, allow_blank=True)
    json_path = serializers.CharField(required=False, allow_blank=True)
    collection = serializers.CharField(required=False, allow_blank=True)
    file_path = serializers.CharField(required=False, allow_blank=True)
    target_dsn = serializers.CharField(required=False, allow_blank=True)
    cleanup_file = serializers.BooleanField(required=False, default=True)

    def validate(self, attrs: dict) -> dict:
        mode = attrs.get("source_mode")
        if mode in (
            MigrationJob.SourceMode.JSON_FILE,
            MigrationJob.SourceMode.CSV_FILE,
        ):
            if not attrs.get("file_path"):
                raise serializers.ValidationError(
                    {"file_path": "Required when source_mode is json_file or csv_file."}
                )
        if mode == MigrationJob.SourceMode.API_URL and not attrs.get("api_url"):
            raise serializers.ValidationError(
                {"api_url": "Required when source_mode is api_url."}
            )
        return attrs


class SchemaInspectSerializer(serializers.Serializer):
    """Validates payload for listing collections and inferring source schemas."""

    source_mode = serializers.ChoiceField(
        choices=MigrationJob.SourceMode.choices,
        default=MigrationJob.SourceMode.MONGODB_URL,
    )
    mongo_uri = serializers.CharField(required=False, allow_blank=True)
    mongo_db = serializers.CharField(required=False, allow_blank=True)
    api_url = serializers.CharField(required=False, allow_blank=True)
    json_path = serializers.CharField(required=False, allow_blank=True)
    file_path = serializers.CharField(required=False, allow_blank=True)
    collection = serializers.CharField(required=False, allow_blank=True)
    sample_size = serializers.IntegerField(min_value=1, max_value=5000, default=500)


class PreviewSourceSerializer(serializers.Serializer):
    """Validates payload for fetching a bounded sample of source rows/documents."""

    source_mode = serializers.ChoiceField(
        choices=MigrationJob.SourceMode.choices,
        default=MigrationJob.SourceMode.MONGODB_URL,
    )
    mongo_uri = serializers.CharField(required=False, allow_blank=True)
    mongo_db = serializers.CharField(required=False, allow_blank=True)
    api_url = serializers.CharField(required=False, allow_blank=True)
    json_path = serializers.CharField(required=False, allow_blank=True)
    file_path = serializers.CharField(required=False, allow_blank=True)
    collection = serializers.CharField(required=False, allow_blank=True)
    limit = serializers.IntegerField(min_value=1, max_value=50, default=10)


class PreviewTargetSerializer(serializers.Serializer):
    """Validates payload for previewing rows written to a destination PostgreSQL table."""

    target_table = serializers.CharField(max_length=255)
    target_dsn = serializers.CharField(required=False, allow_blank=True)
    limit = serializers.IntegerField(min_value=1, max_value=50, default=10)


class SeedMongoSerializer(serializers.Serializer):
    """Validates payload for triggering dynamic background MongoDB seeding."""

    users_count = serializers.IntegerField(
        min_value=1, max_value=5_000_000, default=10_000
    )
    orders_count = serializers.IntegerField(
        min_value=1, max_value=5_000_000, default=10_000
    )
    batch_size = serializers.IntegerField(
        min_value=100, max_value=50_000, default=5_000
    )
