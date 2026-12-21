import json
from pathlib import Path

from django.db import transaction
from django.db.models import Q

from users.models import User

from .models import Project, Skill

FIXTURE = Path(__file__).parent / "fixtures" / "teamfinder_demo.json"


@transaction.atomic
def load_demo():
    """создать тестовые проекты и назначить им реальные ID из текущей базы"""
    records = json.loads(FIXTURE.read_text(encoding="utf-8"))
    profiles = [
        record["fields"] for record in records
        if record["model"] == "users.user"
    ]
    emails = [profile["email"] for profile in profiles]
    phones = [profile["phone"] for profile in profiles]

    if User.objects.filter(Q(email__in=emails) | Q(phone__in=phones)).exists():
        print("Тестовые аккаунты уже загружены или контакты заняты")
        return

    users = {}
    skills = {}
    for record in records:
        fields = record["fields"]
        fixture_id = record["pk"]
        if record["model"] == "users.user":
            # Пароль в фикстуре уже сохранён в формате django
            users[fixture_id] = User.objects.create(**fields)
        elif record["model"] == "projects.skill":
            skills[fixture_id], _ = Skill.objects.get_or_create(
                name__iexact=fields["name"], defaults=fields
            )

    projects_created = 0
    for record in records:
        if record["model"] != "projects.project":
            continue

        fields = record["fields"]
        participants = fields.pop("participants")
        required_skills = fields.pop("skills")
        owner = users[fields.pop("owner")]
        project = Project.objects.create(owner=owner, **fields)
        project.participants.set(users[pk] for pk in participants)
        project.skills.set(skills[pk] for pk in required_skills)
        projects_created += 1

    print(f"Пользователей: {len(users)}, проектов: {projects_created}.")
