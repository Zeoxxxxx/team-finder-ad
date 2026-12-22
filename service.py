import re

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404

from constants import ITEMS_PER_PAGE


def paginate(request, queryset):
    paginator = Paginator(queryset, ITEMS_PER_PAGE)
    return paginator.get_page(request.GET.get("page"))


def get_owned_project(user, project_id):
    from projects.models import Project

    if not user.is_authenticated:
        raise PermissionDenied
    project = get_object_or_404(Project, pk=project_id)
    if user.pk != project.owner_id:
        raise PermissionDenied
    return project


def normalize_phone(phone):
    if not phone:
        return None
    if not re.fullmatch(r"(?:8|\+7)[0-9]{10}", phone):
        raise ValidationError(
            {"phone": "Введите номер в формате 8XXXXXXXXXX или +7XXXXXXXXXX."}
        )
    return "+7" + phone[-10:]
