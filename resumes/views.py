import logging

from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import (
    ResumeForm, EducationFormSet, ExperienceFormSet,
    ProjectFormSet, AwardFormSet, LanguageFormSet,
)
from .latex import build_resume_pdf
from .models import Resume

logger = logging.getLogger(__name__)

EXPERIENCE_HINT = (
    "اگر سابقه‌ی کاری ندارید، این بخش را خالی بگذارید. "
    "هر تجربه را با ۴ بخش کوتاه بنویسید: موقعیت (چه شرایطی بود)، "
    "وظیفه (چه کاری بر عهده‌تان بود)، اقدام (چه کردید) و نتیجه (چه حاصل شد)."
)


def _formsets(data, resume):
    # هر آیتم: (عنوان بخش، فرم‌ست، توضیح کوتاه)
    return [
        ("تحصیلات", EducationFormSet(data, instance=resume), ""),
        ("تجربه‌ها", ExperienceFormSet(data, instance=resume), EXPERIENCE_HINT),
        ("پروژه‌ها", ProjectFormSet(data, instance=resume), ""),
        ("افتخارات و گواهینامه‌ها", AwardFormSet(data, instance=resume), ""),
        ("سطح زبان", LanguageFormSet(data, instance=resume), ""),
    ]


def _resume_form(request, resume, editing):
    data = request.POST if request.method == "POST" else None
    form = ResumeForm(data, instance=resume)
    formsets = _formsets(data, resume)

    if request.method == "POST":
        if form.is_valid() and all(fs.is_valid() for _, fs, _ in formsets):
            with transaction.atomic():
                resume = form.save()
                for _, fs, _ in formsets:
                    fs.instance = resume
                    fs.save()
            try:
                build_resume_pdf(resume)
            except Exception:
                logger.exception("PDF build failed for resume %s", resume.pk)
                if resume.pdf:
                    resume.pdf.delete(save=True)
            url = reverse("resumes:success", kwargs={"token": resume.token})
            return redirect(url + "?edited=1" if editing else url)

    return render(request, "resumes/form.html", {
        "form": form,
        "formsets": formsets,
        "editing": editing,
    })


def resume_create(request):
    return _resume_form(request, Resume(), editing=False)


def resume_edit(request, token):
    resume = get_object_or_404(Resume, token=token)
    return _resume_form(request, resume, editing=True)


def success(request, token):
    resume = get_object_or_404(Resume, token=token)
    return render(request, "resumes/success.html", {"resume": resume})


def download(request, token):
    resume = get_object_or_404(Resume, token=token)
    if not resume.pdf:
        raise Http404("PDF not ready")
    return FileResponse(
        resume.pdf.open("rb"),
        as_attachment=True,
        filename=f"resume_{resume.pk}.pdf",
        content_type="application/pdf",
    )


@staff_member_required
def resume_preview(request, pk):
    resume = get_object_or_404(Resume, pk=pk)
    return render(request, "resumes/resume_pdf.html", {"resume": resume})