from django.urls import path

from plans import views

urlpatterns = [
    path("", views.LandingView.as_view(), name="landing"),
    path("about/", views.AboutView.as_view(), name="about"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("projects/", views.MyProjectsView.as_view(), name="my_projects"),
    path("projects/new/", views.CreateNewPlanView.as_view(), name="create_new_plan"),
    path(
        "projects/<int:project_id>/status/",
        views.GenerationStatusView.as_view(),
        name="generation_status",
    ),
    path(
        "projects/<int:project_id>/api/status/",
        views.generation_status_api,
        name="generation_status_api",
    ),
    path(
        "projects/<int:project_id>/versions/<int:version_id>/",
        views.ProjectResultView.as_view(),
        name="project_result",
    ),
    path(
        "projects/<int:project_id>/versions/<int:version_id>/download-pdf/",
        views.DownloadPDFView.as_view(),
        name="download_pdf",
    ),
    path(
        "projects/<int:project_id>/versions/<int:version_id>/regenerate/",
        views.regenerate_project_version,
        name="regenerate_project_version",
    ),
    path(
        "projects/<int:project_id>/delete/",
        views.delete_project,
        name="delete_project",
    ),
]