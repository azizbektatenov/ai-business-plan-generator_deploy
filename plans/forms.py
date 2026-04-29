from decimal import Decimal

from django import forms

from plans.models import ProjectInput, ProjectInputPlanType


CURRENCY_CHOICES = [
    ("KZT", "KZT"),
    ("RUB", "RUB"),
    ("USD", "USD"),
    ("EUR", "EUR"),
    ("GBP", "GBP"),
    ("CNY", "CNY"),
]


class CreateNewPlanForm(forms.Form):
    business_name = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"placeholder": "Optional"}),
    )
    business_idea = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={"rows": 7, "placeholder": "Describe your idea..."}),
    )
    industry = forms.CharField(required=False, max_length=255)
    target_audience = forms.CharField(required=False, max_length=255)

    country = forms.CharField(required=False, max_length=128)
    city = forms.CharField(required=False, max_length=128)

    currency = forms.ChoiceField(
        choices=CURRENCY_CHOICES,
        initial="USD",
    )

    startup_budget = forms.DecimalField(
        required=False,
        max_digits=14,
        decimal_places=2,
        min_value=Decimal("0"),
    )

    business_model = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
    product_service_description = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
    expected_monthly_expenses = forms.DecimalField(
        required=False,
        max_digits=14,
        decimal_places=2,
        min_value=Decimal("0"),
    )
    expected_revenue_assumptions = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))

    plan_type = forms.ChoiceField(
        choices=ProjectInputPlanType.choices,
        initial=ProjectInputPlanType.UNIVERSAL,
    )

    def cleaned_as_input_payload(self) -> dict:
        data = self.cleaned_data.copy()
        return data