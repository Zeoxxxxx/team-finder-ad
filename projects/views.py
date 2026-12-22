import json
from http import HTTPStatus
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import (
    require_GET,
    require_http_methods,
    require_POST,
)

from constants import (
    BIGINT_MAX_DIGITS,
    BIGINT_MAX_VALUE,
    SKILL_NAME_MAX_LENGTH,
    SKILL_NAME_MIN_LENGTH,
    SKILL_SUGGESTIONS_LIMIT,
)
from service import get_owned_project, paginate

from .forms import ProjectForm
from .models import Project, Skill


@require_GET
def project_list(request):
    active_skill = request.GET.get("skill", "")
    projects = (
        Project.objects.select_related("owner")
        .annotate(participant_count=Count("participants"))
        .order_by("-created_at", "-pk")
    )
    if active_skill:
        projects = projects.filter(skills__name=active_skill)
    page = paginate(request, projects)
    context = {
        "projects": projects,
        "page_obj": page,
        "all_skills": Skill.objects.all(),
        "active_skill": active_skill,
        "query_prefix": urlencode({"skill": active_skill}) + "&"
        if active_skill
        else "",
    }
    return render(request, "projects/project_list.html", context)


@require_GET
@ensure_csrf_cookie
def project_detail(request, project_id):
    projects = Project.objects.select_related("owner").prefetch_related(
        "participants", "skills"
    )
    project = get_object_or_404(projects, pk=project_id)
    return render(
        request, "projects/project-details.html", {"project": project}
    )


@login_required
@require_http_methods(["GET", "POST"])
def project_form(request, project_id=None):
    is_edit = project_id is not None
    project = get_owned_project(request.user, project_id) if is_edit else None
    form = ProjectForm(request.POST or None, instance=project)
    if form.is_valid():
        with transaction.atomic():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            project.participants.add(request.user)
        return redirect(project)
    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": is_edit},
    )


@require_POST
@transaction.atomic
def toggle_participation(request, project_id):
    if not request.user.is_authenticated:
        raise PermissionDenied
    project = get_object_or_404(
        Project.objects.select_for_update(), pk=project_id
    )
    if (
        project.owner_id == request.user.pk
        or project.status == Project.Status.CLOSED
    ):
        raise PermissionDenied
    joined = project.participants.filter(pk=request.user.pk).exists()
    if joined:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)
    return JsonResponse({"status": "ok", "participant": not joined})


@require_POST
def complete_project(request, project_id):
    project = get_owned_project(request.user, project_id)
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok"})


@require_GET
def skill_suggestions(request):
    prefix = request.GET.get("q", "").strip()
    skills = Skill.objects.filter(name__istartswith=prefix).values(
        "id", "name"
    )[:SKILL_SUGGESTIONS_LIMIT]
    return JsonResponse(list(skills), safe=False)


@require_POST
@transaction.atomic
def add_skill(request, project_id):
    project = get_owned_project(request.user, project_id)
    try:
        data = (
            json.loads(request.body)
            if request.content_type == "application/json"
            else request.POST
        )
    except ValueError:
        return JsonResponse(
            {"error": "Некорректный JSON."}, status=HTTPStatus.BAD_REQUEST
        )

    if not isinstance(data, dict) or ("skill_id" in data) == ("name" in data):
        return JsonResponse(
            {"error": "Укажите skill_id или name."},
            status=HTTPStatus.BAD_REQUEST,
        )

    if "skill_id" in data:
        skill_id = str(data["skill_id"])
        if (
            not skill_id.isascii()
            or not skill_id.isdecimal()
            or len(skill_id) > BIGINT_MAX_DIGITS
            or int(skill_id) > BIGINT_MAX_VALUE
        ):
            return JsonResponse(
                {"error": "Некорректный skill_id."},
                status=HTTPStatus.BAD_REQUEST,
            )
        skill = get_object_or_404(Skill, pk=skill_id)
        created = False
    else:
        raw_name = data["name"]
        name = raw_name.strip() if isinstance(raw_name, str) else ""
        if (
            not SKILL_NAME_MIN_LENGTH <= len(name) <= SKILL_NAME_MAX_LENGTH
            or "\x00" in name
        ):
            message = (
                f"Введите от {SKILL_NAME_MIN_LENGTH} "
                f"до {SKILL_NAME_MAX_LENGTH} символов"
            )
            return JsonResponse(
                {"error": message}, status=HTTPStatus.BAD_REQUEST
            )
        skill, created = Skill.objects.get_or_create(
            name__iexact=name, defaults={"name": name}
        )

    _, added = Project.skills.through.objects.get_or_create(
        project=project, skill=skill
    )
    return JsonResponse(
        {"skill_id": skill.pk, "created": created, "added": added}
    )


@require_POST
def remove_skill(request, project_id, skill_id):
    project = get_owned_project(request.user, project_id)
    skill = get_object_or_404(project.skills, pk=skill_id)
    project.skills.remove(skill)
    return JsonResponse({"status": "ok"})
