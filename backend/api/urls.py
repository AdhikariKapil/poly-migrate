from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from api.views import (
    InspectSchemaView,
    JobFileDownloadView,
    MigrationJobViewSet,
    PreviewSourceView,
    PreviewTargetView,
    SavedMappingSpecViewSet,
    SeedMongoView,
    TriggerMigrationView,
    UploadSourceFileView,
)

router = DefaultRouter()
router.register(r"specs", SavedMappingSpecViewSet, basename="mapping-spec")
router.register(r"jobs", MigrationJobViewSet, basename="migration-job")

urlpatterns = [
    path("", include(router.urls)),
    path("upload/", UploadSourceFileView.as_view(), name="upload-source-file"),
    path("inspect-schema/", InspectSchemaView.as_view(), name="inspect-schema"),
    path("preview-source/", PreviewSourceView.as_view(), name="preview-source"),
    path("preview-target/", PreviewTargetView.as_view(), name="preview-target"),
    path(
        "jobs/<uuid:job_id>/download/",
        JobFileDownloadView.as_view(),
        name="job-file-download",
    ),
    path(
        "migrations/trigger/", TriggerMigrationView.as_view(), name="trigger-migration"
    ),
    path("seed-mongo/", SeedMongoView.as_view(), name="seed-mongo"),
]
