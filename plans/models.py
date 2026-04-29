from django.conf import settings
from django.db import models


class ProjectStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    GENERATING = "generating", "Generating"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"
    DRAFT = "draft", "Draft"


class Project(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="projects")
    title = models.CharField(max_length=255)
    short_description = models.TextField(blank=True)
    language = models.CharField(max_length=5, default="en")  # "en" or "ru"
    status = models.CharField(max_length=16, choices=ProjectStatus.choices, default=ProjectStatus.PENDING)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.title} ({self.user_id})"

    def get_latest_version(self):
        return self.versions.order_by("-version_number").first()

    def sync_status_from_latest_version(self):
        latest = self.get_latest_version()
        if not latest:
            self.status = ProjectStatus.PENDING
        else:
            self.status = latest.status
            self.language = latest.language
        self.save(update_fields=["status", "language", "updated_at"])


class ProjectInputPlanType(models.TextChoices):
    UNIVERSAL = "universal", "Universal"
    STARTUP = "startup", "Startup"
    COFFEE_SHOP = "coffee_shop", "Coffee Shop"
    ECOMMERCE = "ecommerce", "E-commerce"
    SAAS = "saas", "SaaS"
    SERVICE_BUSINESS = "service_business", "Service Business"


class ProjectInput(models.Model):
    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name="input")

    business_name = models.CharField(max_length=255, blank=True)
    business_idea = models.TextField()
    industry = models.CharField(max_length=255, blank=True)
    target_audience = models.CharField(max_length=255, blank=True)
    country = models.CharField(max_length=128, blank=True)
    city = models.CharField(max_length=128, blank=True)

    currency = models.CharField(max_length=8, default="USD")

    startup_budget = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    business_model = models.TextField(blank=True)
    product_service_description = models.TextField(blank=True)
    expected_monthly_expenses = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    expected_revenue_assumptions = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    plan_type = models.CharField(max_length=32, choices=ProjectInputPlanType.choices, default=ProjectInputPlanType.UNIVERSAL)

    created_at = models.DateTimeField(auto_now_add=True)


class PlanVersionStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    GENERATING = "generating", "Generating"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class PlanVersion(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()

    language = models.CharField(max_length=5, default="en")  # "en" or "ru"
    status = models.CharField(max_length=16, choices=PlanVersionStatus.choices, default=PlanVersionStatus.PENDING)
    generation_error = models.TextField(blank=True)
    ai_model = models.CharField(max_length=128, blank=True)
    prompt_text = models.TextField(blank=True)
    response_text = models.TextField(blank=True)

    # Snapshot of inputs at the time of generation.
    input_snapshot = models.JSONField(default=dict, blank=True)
    business_name_resolved = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("project", "version_number")]
        ordering = ["-version_number"]

    def __str__(self) -> str:
        return f"v{self.version_number} for {self.project_id}"


class BusinessPlan(models.Model):
    version = models.OneToOneField(PlanVersion, on_delete=models.CASCADE, related_name="business_plan")

    executive_summary = models.TextField(blank=True)
    market_analysis = models.TextField(blank=True)
    product_service_description = models.TextField(blank=True)
    marketing_strategy = models.TextField(blank=True)
    operations_plan = models.TextField(blank=True)
    financial_plan = models.TextField(blank=True)
    risk_analysis = models.TextField(blank=True)
    conclusion = models.TextField(blank=True)
    full_text = models.TextField(blank=True)


class FinancialModel(models.Model):
    version = models.OneToOneField(PlanVersion, on_delete=models.CASCADE, related_name="financial_model")

    currency = models.CharField(max_length=8, default="USD")

    startup_budget = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    expected_monthly_expenses = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    estimated_monthly_revenue = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    estimated_annual_revenue = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    gross_margin_percent = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    runway_months = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    assumptions = models.JSONField(default=dict, blank=True)


class GeneratedFile(models.Model):
    version = models.OneToOneField(PlanVersion, on_delete=models.CASCADE, related_name="generated_file")
    pdf_file = models.FileField(upload_to="generated_pdfs/")
    created_at = models.DateTimeField(auto_now_add=True)


class GenerationLogLevel(models.TextChoices):
    INFO = "info", "Info"
    WARNING = "warning", "Warning"
    ERROR = "error", "Error"


class GenerationLog(models.Model):
    version = models.ForeignKey(PlanVersion, on_delete=models.CASCADE, related_name="logs")
    level = models.CharField(max_length=16, choices=GenerationLogLevel.choices, default=GenerationLogLevel.INFO)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

