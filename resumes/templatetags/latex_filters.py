import re
from django import template

register = template.Library()

_SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "[": "{[}",
    "]": "{]}",
}

_LATIN_RUN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9@._/:+#%&=?~\- ]*[A-Za-z0-9/.+#])?")


def _escape(text):
    return "".join(_SPECIAL.get(ch, ch) for ch in text)


def _tex_inline(text):

    out = []
    pos = 0
    for m in _LATIN_RUN.finditer(text):
        out.append(_escape(text[pos:m.start()]))
        out.append(_wrap(m.group()))
        pos = m.end()
    out.append(_escape(text[pos:]))
    return "".join(out)


def _lines(value):
    return [l.strip() for l in str(value or "").splitlines() if l.strip()]


@register.filter
def tex(value):
    text = re.sub(r"\s*[\r\n]+\s*", " ", str(value or "")).strip()
    return _tex_inline(text)


@register.filter
def texlines(value):
    return r"\par ".join(_tex_inline(l) for l in _lines(value))


@register.filter
def texitems(value):
    return "\n".join(r"\item " + _tex_inline(l) for l in _lines(value))


@register.filter
def shorturl(value):
    text = str(value or "").strip()
    text = re.sub(r"^https?://", "", text, flags=re.I)
    text = re.sub(r"^www\.", "", text, flags=re.I)
    return text.rstrip("/")

_HAS_LETTER = re.compile(r"[A-Za-z@]")


def _wrap(run):
    # digit-only runs are left to xepersian so they print as Persian digits
    if not _HAS_LETTER.search(run):
        return _escape(run)
    return r"\lr{" + _escape(run) + "}"


@register.filter
def texlatin(value):
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return r"\lr{" + _escape(text) + "}"
