import re
import secrets

import markdown2
from django import forms
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from . import util


class NewEntryForm(forms.Form):
    title = forms.CharField(label="Title", max_length=200)
    content = forms.CharField(label="Markdown Content", strip=False, widget=forms.Textarea(attrs={"rows": 15}))

    def clean_title(self):
        title = self.cleaned_data["title"]
        if (re.search(r'[<>:"/\\|?*\x00-\x1f]', title)
                or title.endswith(".")
                or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", title)):
            raise forms.ValidationError("Please enter a valid file name for the title.")
        if _find_entry_title(title) is not None:
            raise forms.ValidationError("An encyclopedia entry with this title already exists.")
        return title


class EditEntryForm(forms.Form):
    content = forms.CharField(label="Markdown Content", strip=False, widget=forms.Textarea(attrs={"rows": 15}))


def _find_entry_title(title):
    for entry_title in util.list_entries():
        if entry_title.casefold() == title.casefold():
            return entry_title
    return None


def _not_found(request, title):
    return render(request, "error.html", {
        "message": f'The page "{title}" was not found.',
    }, status=404)


def index(request):
    return render(request, "index.html", {"entries": util.list_entries()})


def entry(request, entry):
    title = _find_entry_title(entry)
    content = util.get_entry(title) if title is not None else None
    if content is None:
        return _not_found(request, entry)
    return render(request, "entry.html", {
        "entrytitle": title,
        "entry": markdown2.markdown(content, extras=["fenced-code-blocks", "tables"]),
    })


def search(request):
    query = request.GET.get("q", "").strip()
    title = _find_entry_title(query) if query else None
    if title is not None:
        return HttpResponseRedirect(reverse("encyclopedia:entry", args=[title]))
    entries = [title for title in util.list_entries() if query.casefold() in title.casefold()] if query else []
    return render(request, "search.html", {"query": query, "entries": entries})


def newEntry(request):
    form = NewEntryForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        title = form.cleaned_data["title"]
        util.save_entry(title, form.cleaned_data["content"])
        return HttpResponseRedirect(reverse("encyclopedia:entry", args=[title]))
    return render(request, "newEntry.html", {"form": form})


def edit(request, entry):
    title = _find_entry_title(entry)
    content = util.get_entry(title) if title is not None else None
    if content is None:
        return _not_found(request, entry)
    form = EditEntryForm(request.POST if request.method == "POST" else None, initial={"content": content})
    if request.method == "POST" and form.is_valid():
        util.save_entry(title, form.cleaned_data["content"])
        return HttpResponseRedirect(reverse("encyclopedia:entry", args=[title]))
    return render(request, "edit.html", {"title": title, "form": form})


def random_page(request):
    entries = util.list_entries()
    if not entries:
        return render(request, "error.html", {"message": "There are no encyclopedia entries yet."}, status=404)
    return HttpResponseRedirect(reverse("encyclopedia:entry", args=[secrets.choice(entries)]))
