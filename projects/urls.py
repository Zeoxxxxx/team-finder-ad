from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("list/", views.project_list, name="list"),
    path("list", views.project_list),
    path("create-project/", views.project_form, name="create"),
    path("<int:project_id>/", views.project_detail, name="detail"),
    path("<int:project_id>/edit/", views.project_form, name="edit"),
    path(
        "<int:project_id>/complete/", views.complete_project, name="complete"
    ),
    path(
        "<int:project_id>/toggle-participate/",
        views.toggle_participation,
        name="participate",
    ),
    path("skills/", views.skill_suggestions, name="skills"),
    path("<int:project_id>/skills/add", views.add_skill, name="add_skill"),
    path("<int:project_id>/skills/add/", views.add_skill),
    path(
        "<int:project_id>/skills/<int:skill_id>/remove/",
        views.remove_skill,
        name="remove_skill",
    ),
]
