from django.core.files.base import ContentFile
from django.core.files.storage import default_storage


def list_entries():
    """Return the titles of Markdown files and the original extensionless entries."""
    _, filenames = default_storage.listdir("")
    titles = {name[:-3] if name.endswith(".md") else name
              for name in filenames if not name.startswith(".")}
    return sorted(titles, key=str.casefold)


def _entry_filename(title):
    _, filenames = default_storage.listdir("")
    markdown_filename = f"{title}.md"
    if markdown_filename in filenames:
        return markdown_filename
    if title in filenames and not title.endswith(".md"):
        return title
    return None


def save_entry(title, content):
    """Save an entry, retaining the filename of an existing entry."""
    filename = _entry_filename(title) or f"{title}.md"
    if default_storage.exists(filename):
        default_storage.delete(filename)
    default_storage.save(filename, ContentFile(content.encode("utf-8")))


def get_entry(title):
    """Return an entry's Markdown, or None if it does not exist."""
    filename = _entry_filename(title)
    if filename is None:
        return None
    with default_storage.open(filename) as entry_file:
        return entry_file.read().decode("utf-8")
