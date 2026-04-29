import threading

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404, HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView

from plans.forms import CreateNewPlanForm
from plans.models import (
    BusinessPlan,
    FinancialModel,
    GeneratedFile,
    PlanVersion,
    PlanVersionStatus,
    Project,
    ProjectInput,
    ProjectInputPlanType,
    ProjectStatus,
)
from plans.services.generator import detect_language
from plans.tasks import generate_plan_version


class LandingView(TemplateView):
    template_name = "landing/index.html"


class AboutView(TemplateView):
    template_name = "pages/about.html"


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        qs = Project.objects.filter(user=user)

        total = qs.count()
        completed = qs.filter(status=ProjectStatus.COMPLETED).count()
        generating = qs.filter(status=ProjectStatus.GENERATING).count()
        failed = qs.filter(status=ProjectStatus.FAILED).count()
        drafts = qs.filter(status=ProjectStatus.DRAFT).count()

        recent = qs.order_by("-created_at")[:6]

        ctx.update({
            "total_projects": total,
            "completed_count": completed,
            "generating_count": generating,
            "failed_count": failed,
            "drafts_count": drafts,
            "recent_projects": recent,
        })
        return ctx


class MyProjectsView(LoginRequiredMixin, View):
    template_name = "projects/my_projects.html"

    def get(self, request: HttpRequest):
        user = request.user
        qs = Project.objects.filter(user=user).order_by("-created_at")

        q = (request.GET.get("q") or "").strip()
        status = (request.GET.get("status") or "").strip()

        if q:
            qs = qs.filter(title__icontains=q)

        if status:
            qs = qs.filter(status=status)

        projects = list(qs[:200])

        return render(request, self.template_name, {
            "projects": projects,
            "q": q,
            "status": status,
            "status_options": ["pending", "generating", "completed", "failed", "draft"],
        })


class CreateNewPlanView(LoginRequiredMixin, View):
    template_name = "projects/create_new_plan.html"

    def get(self, request: HttpRequest):
        edit_id = request.GET.get("edit")
        initial = {
            "plan_type": ProjectInputPlanType.UNIVERSAL,
            "currency": "USD",
        }

        if edit_id:
            try:
                project = Project.objects.get(id=edit_id, user=request.user)
                project_input = project.input

                initial = {
                    "business_name": project_input.business_name,
                    "business_idea": project_input.business_idea,
                    "industry": project_input.industry,
                    "target_audience": project_input.target_audience,
                    "country": project_input.country,
                    "city": project_input.city,
                    "currency": project_input.currency or "USD",
                    "startup_budget": project_input.startup_budget,
                    "business_model": project_input.business_model,
                    "product_service_description": project_input.product_service_description,
                    "expected_monthly_expenses": project_input.expected_monthly_expenses,
                    "expected_revenue_assumptions": project_input.expected_revenue_assumptions,
                    "notes": project_input.notes,
                    "plan_type": project_input.plan_type,
                }
            except (Project.DoesNotExist, ProjectInput.DoesNotExist, AttributeError):
                messages.warning(request, "Черновик не найден или у вас нет к нему доступа.")
                return redirect("my_projects")

        form = CreateNewPlanForm(initial=initial)
        return render(request, self.template_name, {"form": form})

    def post(self, request: HttpRequest):
        form = CreateNewPlanForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form}, status=400)

        cleaned = form.cleaned_data
        business_idea = (cleaned.get("business_idea") or "").strip()
        business_name = (cleaned.get("business_name") or "").strip()
        currency = (cleaned.get("currency") or "USD").upper()

        language = detect_language(business_idea)
        title = business_name or "Untitled Business Plan"
        short_description = (business_idea or "")[:180].strip()

        is_draft = request.POST.get("action") == "save_draft"
        edit_id = request.GET.get("edit")

        if edit_id:
            project = get_object_or_404(Project, id=edit_id, user=request.user)

            project.title = title
            project.short_description = short_description
            project.language = language
            project.status = ProjectStatus.DRAFT if is_draft else ProjectStatus.PENDING
            project.save(update_fields=["title", "short_description", "language", "status"])

            project_input, _ = ProjectInput.objects.get_or_create(
                project=project,
                defaults={
                    "business_idea": business_idea,
                    "plan_type": cleaned.get("plan_type") or ProjectInputPlanType.UNIVERSAL,
                    "currency": currency,
                },
            )

            project_input.business_name = business_name
            project_input.business_idea = business_idea
            project_input.industry = cleaned.get("industry", "")
            project_input.target_audience = cleaned.get("target_audience", "")
            project_input.country = cleaned.get("country", "")
            project_input.city = cleaned.get("city", "")
            project_input.currency = currency
            project_input.startup_budget = cleaned.get("startup_budget")
            project_input.business_model = cleaned.get("business_model", "")
            project_input.product_service_description = cleaned.get("product_service_description", "")
            project_input.expected_monthly_expenses = cleaned.get("expected_monthly_expenses")
            project_input.expected_revenue_assumptions = cleaned.get("expected_revenue_assumptions", "")
            project_input.notes = cleaned.get("notes", "")
            project_input.plan_type = cleaned.get("plan_type") or ProjectInputPlanType.UNIVERSAL
            project_input.save()

        else:
            project = Project.objects.create(
                user=request.user,
                title=title,
                short_description=short_description,
                language=language,
                status=ProjectStatus.DRAFT if is_draft else ProjectStatus.PENDING,
            )

            ProjectInput.objects.create(
                project=project,
                business_name=business_name,
                business_idea=business_idea,
                industry=cleaned.get("industry", ""),
                target_audience=cleaned.get("target_audience", ""),
                country=cleaned.get("country", ""),
                city=cleaned.get("city", ""),
                currency=currency,
                startup_budget=cleaned.get("startup_budget"),
                business_model=cleaned.get("business_model", ""),
                product_service_description=cleaned.get("product_service_description", ""),
                expected_monthly_expenses=cleaned.get("expected_monthly_expenses"),
                expected_revenue_assumptions=cleaned.get("expected_revenue_assumptions", ""),
                notes=cleaned.get("notes", ""),
                plan_type=cleaned.get("plan_type") or ProjectInputPlanType.UNIVERSAL,
            )

        if is_draft:
            messages.success(request, "Черновик успешно сохранён!")
            return redirect("my_projects")

        latest_version = project.get_latest_version()
        next_version_number = 1 if not latest_version else latest_version.version_number + 1

        version = PlanVersion.objects.create(
            project=project,
            version_number=next_version_number,
            language=language,
            status=PlanVersionStatus.PENDING,
        )

        threading.Thread(
            target=generate_plan_version,
            args=(version.id,),
            daemon=True,
        ).start()

        return redirect(reverse("generation_status", kwargs={"project_id": project.id}))


class GenerationStatusView(LoginRequiredMixin, View):
    template_name = "projects/project_status.html"

    def get(self, request: HttpRequest, project_id: int):
        project = get_object_or_404(Project, id=project_id, user=request.user)
        latest_version = project.get_latest_version()

        if not latest_version:
            raise Http404("No versions found.")

        try:
            generated_file = latest_version.generated_file
        except GeneratedFile.DoesNotExist:
            generated_file = None

        return render(request, self.template_name, {
            "project": project,
            "version": latest_version,
            "versions": project.versions.all().order_by("-version_number"),
            "generated_file": generated_file,
        })


def generation_status_api(request: HttpRequest, project_id: int):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "unauthorized"}, status=401)

    project = get_object_or_404(Project, id=project_id, user=request.user)
    latest_version = project.get_latest_version()

    if not latest_version:
        return JsonResponse({"status": "pending"})

    data = {
        "status": latest_version.status,
        "version_number": latest_version.version_number,
        "error": latest_version.generation_error or "",
    }

    if latest_version.status == PlanVersionStatus.COMPLETED:
        data["result_version_id"] = latest_version.id

    return JsonResponse(data)


class ProjectResultView(LoginRequiredMixin, View):
    template_name = "projects/project_result.html"

    def get(self, request: HttpRequest, project_id: int, version_id: int):
        project = get_object_or_404(Project, id=project_id, user=request.user)
        version = get_object_or_404(PlanVersion, id=version_id, project=project)

        try:
            business_plan = version.business_plan
        except BusinessPlan.DoesNotExist:
            business_plan = None

        try:
            financial_model = version.financial_model
        except FinancialModel.DoesNotExist:
            financial_model = None

        try:
            generated_file = version.generated_file
        except GeneratedFile.DoesNotExist:
            generated_file = None

        return render(request, self.template_name, {
            "project": project,
            "version": version,
            "versions": project.versions.all().order_by("-version_number"),
            "business_plan": business_plan,
            "financial_model": financial_model,
            "generated_file": generated_file,
        })


class DownloadPDFView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest, project_id: int, version_id: int):
        project = get_object_or_404(Project, id=project_id, user=request.user)
        version = get_object_or_404(PlanVersion, id=version_id, project=project)

        try:
            generated_file = GeneratedFile.objects.get(version=version)
        except GeneratedFile.DoesNotExist:
            messages.warning(request, "PDF is not available for this version yet.")
            return redirect("project_result", project_id=project.id, version_id=version.id)

        if not generated_file.pdf_file:
            messages.warning(request, "PDF is not available for this version yet.")
            return redirect("project_result", project_id=project.id, version_id=version.id)

        return FileResponse(
            open(generated_file.pdf_file.path, "rb"),
            content_type="application/pdf",
        )


def regenerate_project_version(request: HttpRequest, project_id: int, version_id: int):
    if not request.user.is_authenticated:
        raise PermissionDenied()

    project = get_object_or_404(Project, id=project_id, user=request.user)
    _ = get_object_or_404(PlanVersion, id=version_id, project=project)

    latest_version = project.get_latest_version()
    next_version_number = 1 if not latest_version else latest_version.version_number + 1
    language = project.language

    version = PlanVersion.objects.create(
        project=project,
        version_number=next_version_number,
        language=language,
        status=PlanVersionStatus.PENDING,
    )

    threading.Thread(
        target=generate_plan_version,
        args=(version.id,),
        daemon=True,
    ).start()

    return redirect("generation_status", project_id=project.id)


def delete_project(request: HttpRequest, project_id: int):
    if not request.user.is_authenticated:
        raise PermissionDenied()

    if request.method != "POST":
        raise Http404()

    project = get_object_or_404(Project, id=project_id, user=request.user)
    project_title = project.title
    project.delete()

    messages.success(request, f'Проект "{project_title}" удалён.')
    return redirect("my_projects")