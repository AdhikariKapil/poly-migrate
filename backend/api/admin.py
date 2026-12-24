from __future__ import annotations

from django.contrib import admin

from api.models import MigrationJob, SavedMappingSpec


@admin.register(SavedMappingSpec)
class SavedMappingSpecAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "source_engine",
        "target_engine",
        "updated_at",
        "created_at",
    )
    list_filter = ("source_engine", "target_engine")
    search_fields = ("name", "description")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(MigrationJob)
class MigrationJobAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "mapping_spec",
        "status",
        "source_mode",
        "created_at",
        "finished_at",
    )
    list_filter = ("status", "source_mode")
    search_fields = ("id", "mapping_spec__name", "celery_task_id")
    readonly_fields = (
        "id",
        "celery_task_id",
        "result",
        "error_message",
        "created_at",
        "started_at",
        "finished_at",
    )
