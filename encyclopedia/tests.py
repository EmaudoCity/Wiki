from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import Client, SimpleTestCase, override_settings
from django.urls import reverse

from . import util


class WikiTests(SimpleTestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.settings_override = override_settings(MEDIA_ROOT=self.directory.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        Path(self.directory.name, "Python").write_bytes(b"# Python\n\nA **language**.\n")
        Path(self.directory.name, "Django.md").write_bytes(b"# Django\n\nA framework.\n")

    def test_index_links_to_both_existing_entry_formats(self):
        response = self.client.get(reverse("encyclopedia:index"))
        self.assertContains(response, 'href="/wiki/Python"')
        self.assertContains(response, 'href="/wiki/Django"')

    def test_entry_displays_markdown_and_title(self):
        response = self.client.get(reverse("encyclopedia:entry", args=["Python"]))
        self.assertContains(response, "<title>Python</title>", html=True)
        self.assertContains(response, "<strong>language</strong>", html=True)
        self.assertContains(response, 'href="/wiki/Python/edit"')

    def test_missing_entry_and_edit_show_404(self):
        for route in ("entry", "edit"):
            response = self.client.get(reverse(f"encyclopedia:{route}", args=["Missing"]))
            self.assertContains(response, "Missing", status_code=404)
            self.assertContains(response, "was not found", status_code=404)

    def test_search_redirects_exact_case_insensitive_match(self):
        response = self.client.get(reverse("encyclopedia:search"), {"q": "python"})
        self.assertRedirects(response, reverse("encyclopedia:entry", args=["Python"]))

    def test_search_results_link_to_substring_matches(self):
        response = self.client.get(reverse("encyclopedia:search"), {"q": "YTHO"})
        self.assertContains(response, 'href="/wiki/Python"')
        self.assertNotContains(response, 'href="/wiki/Django"')
        self.assertContains(self.client.get(reverse("encyclopedia:search"), {"q": "zzz"}), "No encyclopedia entries")

    def test_new_page_is_linked_and_has_fields(self):
        self.assertContains(self.client.get("/"), 'href="/new"')
        response = self.client.get(reverse("encyclopedia:new"))
        self.assertContains(response, 'name="title"')
        self.assertContains(response, '<textarea')
        self.assertContains(response, 'name="content"')

    def test_create_saves_markdown_and_redirects(self):
        content = "# New\n\n  Markdown content.\n"
        response = self.client.post(reverse("encyclopedia:newEntry"), {"title": "New page", "content": content})
        self.assertRedirects(response, reverse("encyclopedia:entry", args=["New page"]))
        self.assertEqual(util.get_entry("New page"), content)
        self.assertTrue(Path(self.directory.name, "New page.md").is_file())

    def test_duplicate_and_invalid_title_do_not_overwrite(self):
        for title in ("python", "../outside", "CON"):
            response = self.client.post(reverse("encyclopedia:new"), {"title": title, "content": "replacement"})
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "already exists" if title == "python" else "valid file name")
        self.assertEqual(util.get_entry("Python"), "# Python\n\nA **language**.\n")

    def test_edit_prepopulates_and_saves_existing_entry(self):
        url = reverse("encyclopedia:edit", args=["Python"])
        response = self.client.get(url)
        self.assertContains(response, "# Python")
        self.assertContains(response, "A **language**.")
        content = "  indented\n\n# Updated\n"
        response = self.client.post(url, {"content": content})
        self.assertRedirects(response, reverse("encyclopedia:entry", args=["Python"]))
        self.assertEqual(util.get_entry("Python"), content)
        self.assertFalse(Path(self.directory.name, "Python.md").exists())

    def test_empty_form_shows_errors(self):
        response = self.client.post(reverse("encyclopedia:new"), {"title": "", "content": ""})
        self.assertContains(response, "This field is required.")
        response = self.client.post(reverse("encyclopedia:edit", args=["Python"]), {"content": ""})
        self.assertContains(response, "This field is required.")

    def test_random_selects_entry_and_handles_empty_directory(self):
        response = self.client.get(reverse("encyclopedia:random"))
        self.assertIn(response.url, [reverse("encyclopedia:entry", args=[title]) for title in util.list_entries()])
        Path(self.directory.name, "Python").unlink()
        Path(self.directory.name, "Django.md").unlink()
        response = self.client.get(reverse("encyclopedia:random"))
        self.assertContains(response, "no encyclopedia entries", status_code=404)

    def test_post_requires_csrf_token(self):
        response = Client(enforce_csrf_checks=True).post(
            reverse("encyclopedia:new"), {"title": "New", "content": "text"}
        )
        self.assertEqual(response.status_code, 403)
