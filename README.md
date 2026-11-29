# Wiki
Wikipedia is a free online encyclopedia that consists of a number of encyclopedia entries on various topics.

## Run locally

Install the dependencies with `pip install -r requirements.txt`, then run
`python manage.py runserver` and open `http://127.0.0.1:8000/`. Run the tests
with `python manage.py test encyclopedia`.

Entries are stored in the `Entries` directory. Existing extensionless entries
remain supported; newly created entries use the `.md` extension.

This is a development configuration. Set a unique `DJANGO_SECRET_KEY` and
configure Django appropriately before deploying. GitHub Pages serves static
files only and cannot run the search, creation, and editing features; these
require a running Django server.
