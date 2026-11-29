import re

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import (
    Skill, Interest, WorkCondition, Resume,
    Education, Experience,
    Project, Award, Language,
)


MAX_SKILLS = 20

PHONE_RE = re.compile(r"^(\+98|0098|98|0)?9\d{9}$")
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

HELP = {
    "start_year": "سال شمسی، مثلاً ۱۴۰۱",
    "end_year": "سال شمسی؛ اگر هنوز در حال تحصیلی، سال پیش‌بینی‌شده‌ی فارغ‌التحصیلی",
    "gpa": "از ۲۰، مثلاً ۱۷.۵",
    "period": "مثلاً مهر ۱۴۰۳ تا شهریور ۱۴۰۴",
    "situation": "مثال: تیم ما برای ثبت سفارش‌ها به یک سامانه‌ی ساده نیاز داشت.",
    "task": "مثال: مسئول طراحی پایگاه‌داده و API بودم.",
    "action": "مثال: با Django و PostgreSQL سامانه را پیاده‌سازی کردم.",
    "result": "مثال: زمان ثبت سفارش از ۵ دقیقه به ۱ دقیقه رسید.",
}



def fix_url(value):
    value = (value or "").strip()
    if not value:
        return value
    if not value.startswith(("http://", "https://")):
        value = "https://" + value
    try:
        URLValidator(schemes=["http", "https"])(value)
    except ValidationError:
        raise forms.ValidationError("این لینک معتبر نیست.")
    return value


def split_skills(text):
    seen, items = set(), []
    for part in re.split(r"[,،;\n]+", text or ""):
        item = part.strip()
        if item and item.lower() not in seen:
            seen.add(item.lower())
            items.append(item)
    return items


def to_number(value):
    if value is None:
        return None
    text = str(value).translate(DIGITS).strip()
    text = text.replace("٫", ".").replace("/", ".").replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None



class BaseStyledForm(forms.ModelForm):
    """ستاره‌ی فیلدهای الزامی، متن فارسی «انتخاب کنید» و راهنمای فیلدها."""

    required_css_class = "required"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, f in self.fields.items():
            if isinstance(f, forms.ModelChoiceField):
                if not isinstance(f, forms.ModelMultipleChoiceField):
                    f.empty_label = "انتخاب کنید"
            elif isinstance(f, forms.ChoiceField):
                f.choices = [
                    ("", "انتخاب کنید") if v == "" else (v, label)
                    for v, label in f.choices
                ]
            if name in HELP and not f.help_text:
                f.help_text = HELP[name]




class ResumeForm(BaseStyledForm):
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="مهارت‌ها",
    )

    other_skills = forms.CharField(
        required=False,
        max_length=1000,
        label="مهارت‌های دیگر",
        widget=forms.TextInput(attrs={"placeholder": "مثلاً: Docker، Redis، Figma"}),
    )

    interests = forms.ModelMultipleChoiceField(
        queryset=Interest.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="به کدام حوزه‌ها علاقه دارید؟",
    )

    work_types = forms.ModelMultipleChoiceField(
        queryset=WorkCondition.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="شرایط کاری مورد نظر",
    )

    github = forms.CharField(label="لینک گیت‌هاب", required=False)
    linkedin = forms.CharField(label="لینک لینکدین", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("mbti_type", "belbin_primary"):
            self.fields[name].required = True
    def clean_motivation_letter(self):
        text = (self.cleaned_data.get("motivation_letter") or "").strip()
        if len(text) > 3000:
            raise forms.ValidationError("انگیزه‌نامه حداکثر ۳۰۰۰ حرف باشد (تقریباً یک صفحه).")
        return text

    def clean_github(self):
        return fix_url(self.cleaned_data.get("github"))

    def clean_linkedin(self):
        return fix_url(self.cleaned_data.get("linkedin"))

    def clean_phone(self):
        raw = (self.cleaned_data.get("phone") or "").translate(DIGITS)
        raw = re.sub(r"[\s\-()]", "", raw)
        if not raw:
            return raw
        if not PHONE_RE.match(raw):
            raise forms.ValidationError("شماره موبایل معتبر وارد کن، مثلاً 09123456789.")
        return "0" + raw[-10:]

    def clean_other_skills(self):
        items = split_skills(self.cleaned_data.get("other_skills", ""))
        for item in items:
            if len(item) > 40:
                raise forms.ValidationError("هر مهارت حداکثر ۴۰ حرف باشد.")
        return "، ".join(items)

    def clean(self):
        cleaned = super().clean()
        selected = cleaned.get("skills")
        chosen = selected.count() if selected is not None else 0
        typed = len(split_skills(cleaned.get("other_skills", "")))
        if chosen + typed > MAX_SKILLS:
            self.add_error(
                "skills",
                f"حداکثر {MAX_SKILLS} مهارت می‌توانید وارد کنید (الان {chosen + typed} مورد وارد شده).",
            )
        primary = cleaned.get("belbin_primary")
        secondary = cleaned.get("belbin_secondary")
        if secondary and not primary:
            self.add_error("belbin_primary", "ابتدا نقش اصلی را انتخاب کن.")
        if primary and secondary and primary == secondary:
            self.add_error("belbin_secondary", "نقش دوم باید با نقش اصلی فرق داشته باشد.")
        return cleaned

    class Meta:
        model = Resume
        fields = [
            "first_name", "last_name", "email", "phone",
            "github", "linkedin", "status", "collaboration",
            "summary", "skills", "other_skills", "interests",
            "work_types", "future_plan", "motivation_letter",
            "mbti_type", "belbin_primary", "belbin_secondary",
        ]
        widgets = {
            "summary": forms.Textarea(attrs={"rows": 4}),
            "motivation_letter": forms.Textarea(attrs={
                "rows": 8,
                "placeholder": "چرا می‌خواهی در این حوزه کار کنی؟ چه هدفی داری و چه چیزی می‌توانی به تیم اضافه کنی؟",
            }),
            "future_plan": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "مثلاً: ادامه تحصیل، کار در حوزه‌ی بک‌اند، راه‌اندازی استارتاپ",
            }),
        }



class ProjectForm(BaseStyledForm):
    link = forms.CharField(label="لینک", required=False)

    def clean_link(self):
        return fix_url(self.cleaned_data.get("link"))

    class Meta:
        model = Project
        fields = ["title", "description", "link"]


class AwardForm(BaseStyledForm):
    link = forms.CharField(label="لینک مدرک یا گواهینامه", required=False)

    def clean_link(self):
        return fix_url(self.cleaned_data.get("link"))

    class Meta:
        model = Award
        fields = ["title", "issuer", "date", "link"]

class EducationBaseFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        for form in self.forms:
            if self.can_delete and self._should_delete_form(form):
                continue
            cd = getattr(form, "cleaned_data", None)
            if not cd:
                continue

            raw_start = cd.get("start_year")
            raw_end = cd.get("end_year")
            raw_gpa = cd.get("gpa")
            start, end, gpa = to_number(raw_start), to_number(raw_end), to_number(raw_gpa)

            if raw_start not in (None, "") and start is None:
                form.add_error("start_year", "سال را به صورت عدد وارد کن، مثلاً ۱۴۰۱.")
            if raw_end not in (None, "") and end is None:
                form.add_error("end_year", "سال را به صورت عدد وارد کن، مثلاً ۱۴۰۵.")
            if start is not None and end is not None and end < start:
                form.add_error("end_year", "سال پایان نمی‌تواند قبل از سال ورود باشد.")

            if raw_gpa not in (None, ""):
                if gpa is None:
                    form.add_error("gpa", "معدل را به صورت عدد وارد کن، مثلاً 17.5.")
                elif not (0 <= gpa <= 20):
                    form.add_error("gpa", "معدل باید بین ۰ تا ۲۰ باشد.")


EducationFormSet = inlineformset_factory(
    Resume,
    Education,
    form=BaseStyledForm,
    formset=EducationBaseFormSet,
    fields=["university", "field", "degree", "start_year", "end_year", "gpa"],
    extra=1,
    can_delete=True,
)

ExperienceFormSet = inlineformset_factory(
    Resume,
    Experience,
    form=BaseStyledForm,
    fields=["title", "organization", "period", "situation", "task", "action", "result"],
    extra=1,
    can_delete=True,
)

ProjectFormSet = inlineformset_factory(
    Resume,
    Project,
    form=ProjectForm,
    extra=1,
    can_delete=True,
)

AwardFormSet = inlineformset_factory(
    Resume,
    Award,
    form=AwardForm,
    extra=1,
    can_delete=True,
)

LanguageFormSet = inlineformset_factory(
    Resume,
    Language,
    form=BaseStyledForm,
    fields=["name", "level"],
    extra=1,
    can_delete=True,
)