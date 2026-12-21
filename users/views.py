from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from projects.models import Project

from .forms import LoginForm, ProfileForm, RegistrationForm
from .models import User


@require_GET
def user_list(request):
    participants = User.objects.order_by("id")
    page = Paginator(participants, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "users/participants.html",
        {"participants": participants, "page_obj": page},
    )


@require_GET
def user_detail(request, user_id):
    projects = Project.objects.annotate(
        participant_count=Count("participants")
    ).order_by("-created_at", "-pk")
    users = User.objects.prefetch_related(
        Prefetch("owned_projects", queryset=projects)
    )
    profile = get_object_or_404(users, pk=user_id)
    return render(request, "users/user-details.html", {"user": profile})


@require_http_methods(["GET", "POST"])
def register(request):
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        login(request, form.save())
        return redirect("projects:list")
    return render(request, "users/register.html", {"form": form})


@require_http_methods(["GET", "POST"])
def login_view(request):
    form = LoginForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        login(request, form.user)
        return redirect("projects:list")
    return render(request, "users/login.html", {"form": form})


@require_GET
def logout_view(request):
    logout(request)
    return redirect("projects:list")


@login_required
@require_http_methods(["GET", "POST"])
def edit_profile(request):
    form = ProfileForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        instance=request.user,
    )
    if form.is_valid():
        form.save()
        return redirect("users:detail", user_id=request.user.pk)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def change_password(request):
    form = PasswordChangeForm(
        request.user, request.POST if request.method == "POST" else None
    )
    if form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect("users:detail", user_id=user.pk)
    return render(request, "users/change_password.html", {"form": form})
