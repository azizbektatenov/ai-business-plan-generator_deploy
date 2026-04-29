from typing import Dict

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.template.loader import render_to_string

from plans.models import (
    BusinessPlan,
    FinancialModel,
    GenerationLog,
    GenerationLogLevel,
    GeneratedFile,
    PlanVersion,
    PlanVersionStatus,
    Project,
    ProjectStatus,
)
from plans.services.generator import (
    detect_language,
    generate_business_name,
    generate_financials,
)
from plans.services.openrouter_client import (
    OpenRouterConfigError,
    OpenRouterError,
    generate_business_plan_text,
)
from plans.services.pdf_builder import build_basic_business_plan_pdf
from plans.services.prompt_builder import build_business_plan_prompt
from plans.services.response_parser import parse_business_plan_response


def generate_plan_version(version_id: int):
    version = PlanVersion.objects.select_related("project", "project__input").get(id=version_id)
    project: Project = version.project

    with transaction.atomic():
        version.status = PlanVersionStatus.GENERATING
        version.generation_error = ""
        version.save(update_fields=["status", "generation_error", "business_name_resolved"])

        project.status = ProjectStatus.GENERATING
        project.save(update_fields=["status", "updated_at"])

        GenerationLog.objects.create(
            version=version,
            level=GenerationLogLevel.INFO,
            message="Generation started.",
        )

    try:
        input_obj = project.input

        idea = input_obj.business_idea or ""
        combined_text = " ".join(
            [
                input_obj.business_idea or "",
                input_obj.product_service_description or "",
                input_obj.notes or "",
                input_obj.expected_revenue_assumptions or "",
            ]
        )
        language = detect_language(combined_text)
        version.language = language

        resolved_name = input_obj.business_name.strip() if input_obj.business_name else ""
        if not resolved_name:
            resolved_name = generate_business_name(
                idea=idea,
                industry=input_obj.industry,
                language=language,
            )

        version.business_name_resolved = resolved_name

        input_snapshot: Dict[str, str] = {
            "business_name": input_obj.business_name,
            "business_idea": input_obj.business_idea,
            "industry": input_obj.industry,
            "target_audience": input_obj.target_audience,
            "country": input_obj.country,
            "city": input_obj.city,
            "startup_budget": str(input_obj.startup_budget) if input_obj.startup_budget is not None else None,
            "business_model": input_obj.business_model,
            "product_service_description": input_obj.product_service_description,
            "expected_monthly_expenses": (
                str(input_obj.expected_monthly_expenses)
                if input_obj.expected_monthly_expenses is not None
                else None
            ),
            "expected_revenue_assumptions": input_obj.expected_revenue_assumptions,
            "notes": input_obj.notes,
            "plan_type": input_obj.plan_type,
            "currency": input_obj.currency,
        }

        version.input_snapshot = input_snapshot
        prompt_text = build_business_plan_prompt(project_input=input_snapshot, language=language)
        version.prompt_text = prompt_text

        version.save(
            update_fields=[
                "language",
                "business_name_resolved",
                "input_snapshot",
                "prompt_text",
            ]
        )

        GenerationLog.objects.create(
            version=version,
            level=GenerationLogLevel.INFO,
            message=f"Language detected: {language}.",
        )

        financials, _break_even = generate_financials(
            language=language,
            startup_budget=input_obj.startup_budget,
            expected_monthly_expenses=input_obj.expected_monthly_expenses,
            plan_type=input_obj.plan_type,
            expected_revenue_assumptions=input_obj.expected_revenue_assumptions,
            currency=input_obj.currency,
        )

        generated_text, model_name = generate_business_plan_text(prompt_text)
        version.ai_model = model_name
        version.response_text = generated_text
        version.save(update_fields=["ai_model", "response_text"])

        sections = parse_business_plan_response(generated_text)

        GenerationLog.objects.create(
            version=version,
            level=GenerationLogLevel.INFO,
            message=f"OpenRouter generation completed with model: {model_name}.",
        )

        with transaction.atomic():
            BusinessPlan.objects.update_or_create(
                version=version,
                defaults={
                    "executive_summary": sections.get("executive_summary", ""),
                    "market_analysis": sections.get("market_analysis", ""),
                    "product_service_description": sections.get("product_service_description", ""),
                    "marketing_strategy": sections.get("marketing_strategy", ""),
                    "operations_plan": sections.get("operations_plan", ""),
                    "financial_plan": sections.get("financial_plan", ""),
                    "risk_analysis": sections.get("risk_analysis", ""),
                    "conclusion": sections.get("conclusion", ""),
                    "full_text": generated_text,
                },
            )

            FinancialModel.objects.update_or_create(
                version=version,
                defaults={
                    "currency": financials.get("currency", "USD"),
                    "startup_budget": financials.get("startup_budget"),
                    "expected_monthly_expenses": financials.get("expected_monthly_expenses"),
                    "estimated_monthly_revenue": financials.get("estimated_monthly_revenue"),
                    "estimated_annual_revenue": financials.get("estimated_annual_revenue"),
                    "gross_margin_percent": financials.get("gross_margin_percent"),
                    "runway_months": financials.get("runway_months"),
                    "assumptions": financials.get("assumptions", {}),
                },
            )

        try:
            financial_model = FinancialModel.objects.get(version=version)
            business_plan = BusinessPlan.objects.get(version=version)

            html = render_to_string(
                "plans/pdf/business_plan.html",
                {
                    "project": project,
                    "version": version,
                    "business_plan": business_plan,
                    "financial_model": financial_model,
                },
            )

            from weasyprint import HTML

            pdf_bytes = HTML(string=html, base_url=str(settings.BASE_DIR)).write_pdf()
            pdf_source = "weasyprint"
            filename = f"business-plan-{project.id}-v{version.version_number}.pdf"
            pdf_content = ContentFile(pdf_bytes, name=filename)

            with transaction.atomic():
                GeneratedFile.objects.update_or_create(
                    version=version,
                    defaults={"pdf_file": pdf_content},
                )

        except Exception as pdf_error:
            GenerationLog.objects.create(
                version=version,
                level=GenerationLogLevel.WARNING,
                message=f"WeasyPrint PDF generation failed, trying fallback: {pdf_error}",
            )

            try:
                financial_model = FinancialModel.objects.get(version=version)
                business_plan = BusinessPlan.objects.get(version=version)

                pdf_bytes = build_basic_business_plan_pdf(
                    project=project,
                    version=version,
                    business_plan=business_plan,
                    financial_model=financial_model,
                )
                pdf_source = "reportlab-fallback"
                filename = f"business-plan-{project.id}-v{version.version_number}.pdf"
                pdf_content = ContentFile(pdf_bytes, name=filename)

                with transaction.atomic():
                    GeneratedFile.objects.update_or_create(
                        version=version,
                        defaults={"pdf_file": pdf_content},
                    )

            except Exception as fallback_pdf_error:
                GenerationLog.objects.create(
                    version=version,
                    level=GenerationLogLevel.WARNING,
                    message=f"PDF generation skipped: {fallback_pdf_error}",
                )
                pdf_source = ""

        if pdf_source:
            GenerationLog.objects.create(
                version=version,
                level=GenerationLogLevel.INFO,
                message=f"PDF generated successfully via {pdf_source}.",
            )

        with transaction.atomic():
            version.status = PlanVersionStatus.COMPLETED
            version.generation_error = ""
            version.save(update_fields=["status", "generation_error"])

            project.title = resolved_name
            project.language = language
            project.status = ProjectStatus.COMPLETED
            project.save(update_fields=["title", "language", "status", "updated_at"])

        GenerationLog.objects.create(
            version=version,
            level=GenerationLogLevel.INFO,
            message="Generation completed successfully.",
        )

    except (OpenRouterConfigError, OpenRouterError) as e:
        user_error = (
            "AI generation is temporarily unavailable. Please check settings and try again."
            if isinstance(e, OpenRouterConfigError)
            else "AI generation failed due to a provider/network issue. Please try again."
        )

        with transaction.atomic():
            version.status = PlanVersionStatus.FAILED
            version.generation_error = user_error
            version.save(update_fields=["status", "generation_error"])

            project.status = ProjectStatus.FAILED
            project.save(update_fields=["status", "updated_at"])

            GenerationLog.objects.create(
                version=version,
                level=GenerationLogLevel.ERROR,
                message=f"Generation failed: {e}",
            )

    except Exception as e:
        with transaction.atomic():
            version.status = PlanVersionStatus.FAILED
            version.generation_error = str(e)
            version.save(update_fields=["status", "generation_error"])

            project.status = ProjectStatus.FAILED
            project.save(update_fields=["status", "updated_at"])

            GenerationLog.objects.create(
                version=version,
                level=GenerationLogLevel.ERROR,
                message=f"Generation failed: {e}",
            )