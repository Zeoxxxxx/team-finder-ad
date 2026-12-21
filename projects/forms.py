from django import forms

from .models import Project


class ProjectForm(forms.ModelForm):
    status = forms.ChoiceField(
        label="Статус",
        choices=[
            (Project.Status.OPEN, "Открыт"),
            (Project.Status.CLOSED, "Закрыт"),
        ],
    )

    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}
