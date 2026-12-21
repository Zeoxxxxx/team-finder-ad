import pytest
from django.test import Client
from pytest_django.asserts import (
    assertContains,
    assertNotContains,
    assertRedirects,
)

from .models import Project, Skill

pytestmark = pytest.mark.django_db


@pytest.fixture
def project(user):
    project = Project.objects.create(name="Календарь", owner=user)
    project.participants.add(user)
    return project


@pytest.fixture
def project_url(project):
    return f"/projects/{project.pk}/"


def test_public_pages(client, project, project_url):
    assertRedirects(client.get("/"), "/project/list/")
    for path in ("/projects/list/", "/project/list", "/projects/list"):
        assertContains(client.get(path), project.name)
    response = client.get(project_url)
    assertContains(response, "Необходимые навыки")
    assertNotContains(response, 'id="add-skill-btn"')
    assertNotContains(response, 'id="participate-btn"')
    assert client.get("/projects/create-project/").status_code == 302


def test_create_and_edit(user_client, user, other_user):
    path = "/projects/create-project/"
    assert not user_client.get(path).context["is_edit"]
    data = {"name": "Карта", "status": "open", "owner": other_user.pk}
    response = user_client.post(path, data)
    project = Project.objects.get(name="Карта")
    assertRedirects(response, f"/projects/{project.pk}/")
    assert project in user.owned_projects.all()
    assert project in user.participated_projects.all()
    edit_path = f"/projects/{project.pk}/edit/"
    response = user_client.get(edit_path)
    assert response.context["is_edit"]
    assert response.context["form"].initial["name"] == "Карта"
    user_client.post(edit_path, {"name": "Карта города", "status": "closed"})
    project.refresh_from_db()
    assert project.name == "Карта города"
    assert project.status == "closed"


def test_form_errors(user_client):
    data = {
        "name": "",
        "status": "other",
        "github_url": "https://github.com.evil.org",
    }
    response = user_client.post("/projects/create-project/", data)
    assert set(response.context["form"].errors) == set(data)
    assert not Project.objects.exists()


@pytest.mark.parametrize(
    "action", ["edit/", "complete/", "skills/add/", "skills/1/remove/"]
)
def test_non_owner_cannot_manage(client, other_user, project_url, action):
    client.force_login(other_user)
    response = client.post(project_url + action, {"name": "Python"})
    assert response.status_code == 403
    assert not Skill.objects.exists()


def test_access_to_project_actions(client, other_user, project_url):
    for action in ("skills/add/", "toggle-participate/"):
        assert client.post(project_url + action).status_code == 403
    client.force_login(other_user)
    assert client.get(project_url + "edit/").status_code == 403
    assertNotContains(client.get(project_url), 'id="add-skill-btn"')


def test_join_leave_and_complete(
    client, user, other_user, project, project_url
):
    path = project_url + "toggle-participate/"
    client.force_login(other_user)
    assert client.post(path).json()["participant"]
    assert other_user in project.participants.all()
    assert not client.post(path).json()["participant"]
    client.force_login(user)
    assert client.post(path).status_code == 403
    assert client.post(project_url + "complete/").json()["status"] == "ok"
    client.force_login(other_user)
    assert client.post(path).status_code == 403
    assertNotContains(client.get(project_url), 'id="participate-btn"')


def test_suggestions_prefix_order_and_limit(client):
    names = [f"Py{index:02}" for index in range(13)]
    for name in [*reversed(names), "NotPython"]:
        Skill.objects.create(name=name)
    data = client.get("/projects/skills/", {"q": "py"}).json()
    assert [skill["name"] for skill in data] == names[:10]
    assert set(data[0]) == {"id", "name"}


def test_add_existing_and_new_skill(user_client, project, project_url):
    path = project_url + "skills/add"
    skill = Skill.objects.create(name="Python")
    response = user_client.post(path, {"skill_id": skill.pk})
    assert response.json() == {
        "skill_id": skill.pk,
        "added": True,
        "created": False,
    }
    assert project in skill.projects.all()
    response = user_client.post(
        path + "/", {"name": " python "}, content_type="application/json"
    )
    assert response.json() == {
        "skill_id": skill.pk,
        "added": False,
        "created": False,
    }
    response = user_client.post(
        path, {"name": "Django"}, content_type="application/json"
    )
    assert response.json()["created"]
    assert project.skills.count() == 2


def test_remove_skill_preserves_other_links(
    user_client, project, project_url, other_user
):
    skill = Skill.objects.create(name="Python")
    other = Project.objects.create(name="Второй проект", owner=other_user)
    project.skills.add(skill)
    other.skills.add(skill)
    path = project_url + f"skills/{skill.pk}/remove/"
    assert user_client.post(path).status_code == 200
    assert not project.skills.exists()
    assert Skill.objects.filter(pk=skill.pk).exists()
    assert skill in other.skills.all()
    assert user_client.post(path).status_code == 404


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"skill_id": "abc"},
        {"name": " "},
        {"name": "x" * 125},
        {"name": "x", "skill_id": 1},
    ],
)
def test_invalid_skill_data(user_client, project_url, data):
    response = user_client.post(project_url + "skills/add/", data)
    assert response.status_code == 400
    assert not Skill.objects.exists()


def test_missing_skill_and_project(user_client, project_url):
    path = project_url + "skills/add/"
    assert user_client.post(path, {"skill_id": 9999}).status_code == 404
    response = user_client.post("/projects/9999/skills/1/remove/")
    assert response.status_code == 404
    assert user_client.get(path).status_code == 405


def test_csrf_for_javascript(user, project_url):
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    client.get(project_url)
    path = project_url + "skills/add/"
    assert client.post(path, {"name": "SQL"}).status_code == 403
    token = client.cookies["csrftoken"].value
    response = client.post(path, {"name": "SQL"}, HTTP_X_CSRFTOKEN=token)
    assert response.json()["added"]


def test_exact_skill_filter_and_pagination(client, user, project):
    skill = Skill.objects.create(name="C++")
    projects = []
    for number in range(13):
        item = Project.objects.create(name=str(number), owner=user)
        item.skills.add(skill)
        projects.append(item)
    path = "/projects/list/"
    response = client.get(path, {"skill": "C++"})
    assertContains(response, 'href="?skill=C%2B%2B"')
    assertContains(response, 'class="filter-chip active"')
    assertContains(response, "skill=C%2B%2B&amp;page=2")
    newest_first = list(reversed(projects))
    assert list(response.context["page_obj"]) == newest_first[:12]
    response = client.get(path, {"skill": "C++", "page": 2})
    assert list(response.context["page_obj"]) == newest_first[12:]
    assert not client.get(path, {"skill": "C"}).context["projects"].exists()
