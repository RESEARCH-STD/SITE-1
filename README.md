# Sustainable Solutions Tanzania (SST)

The website for Sustainable Solutions Tanzania: About, Services, Products, Projects,
Insights & Opportunities, and Partners, built around two tools that share one set of
user accounts and one admin:

- **TakwimuBridge** (`/datasets/`), where students create accounts, upload their own
  socio-economic research datasets, and search/download datasets shared by other students.
- **TakwimuBridge QDA** (`/qda/`), a qualitative data analysis tool: code KIIs, FGDs,
  interviews and open-ended responses into themes, then get frequencies, weights,
  comparisons, theme clouds and exports. Projects are saved to the researcher's account.

TakwimuBridge itself replaces an earlier static Quarto proof-of-concept (archived in
`../SITE-1`), which only supported an admin-curated, view-only catalog with no real
accounts. The site was then rebranded from a standalone "DataBridge" product into
this fuller SST organizational site, with TakwimuBridge as one product within it.

## Requirements

- Python 3.11+

## Setup

```bash
python -m venv ../databridge_venv        # or your preferred venv location
../databridge_venv/Scripts/activate      # Windows; use `source .../bin/activate` on macOS/Linux
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo_data          # creates 9 sample datasets + categories + NBS link
python manage.py seed_sst_placeholders   # creates placeholder stats/project/insights rows
python manage.py createsuperuser         # for /admin/ access
python manage.py runserver
```

Visit http://127.0.0.1:8000/

## Project layout

```
databridge/         Project settings, root urls
accounts/           Custom User model (extends AbstractUser with `institution`), signup/login (username or email),
                    password change/reset
datasets/           Category & Dataset models; TakwimuBridge's catalog search/filter, upload, download, "My Uploads"
core/                Home, About Us, Services, Products, Projects, Insights & Opportunities, Partners, Data Custodians, Guidelines & FAQ, Contact
qda/                 TakwimuBridge QDA: project models + admin, sync API, pages; front-end in qda/static/qda/js/
templates/           base.html + per-app templates, registration/ (login, signup)
static/              custom.css (SST brand palette: navy + green), images/ (logo + category icons)
seed_files/          Sample CSVs used by `seed_demo_data` for the 9 demo datasets
media/               Uploaded dataset files land here (gitignored)
```

## Key behavior

- Anyone can browse and search the TakwimuBridge catalog (`/datasets/`) without an account.
- Uploading (`/datasets/upload/`) and downloading a file both require login.
- Uploads are published immediately, there is no admin approval step.
- Users can edit/delete their own uploads via "My Uploads" in the account menu.
- Allowed upload file types: csv, xlsx, xls, json, dta, sav, zip, pdf, max 20MB.
- The Services page's office email is a placeholder ("coming soon"), update
  `templates/core/services.html` once a real address is ready.
- The Data Custodians page (`core.DataCustodian` model) is seeded with only the
  National Bureau of Statistics (NBS); add more via `/admin/` once you've
  confirmed their URLs.
- `core.SiteStat`, `core.Project`, `core.Partner`, and `core.Insight` back the new
  Projects/Insights/Partners/stats-strip sections and are seeded with a single
  obviously-placeholder row each via `python manage.py seed_sst_placeholders`
  (`Partner` is seeded empty). Replace/add real ones via `/admin/`. `Project`,
  `Partner`, and `Insight` images are static-path strings (like `Category.icon`,
  e.g. `images/projects/example.jpg`), not uploads, so add the actual image files
  under `static/` yourself and reference their path.

## TakwimuBridge QDA (`/qda/`)

Moved here from the static Quarto + Supabase version (`../TAKWIMUBRIDGE-QDA`,
live on Vercel), keeping its front-end: the coding and analysis run in the
browser (`qda/static/qda/js/`), and Django adds accounts, storage and the admin.

- **Its own website, or part of the SST website.** With `DJANGO_QDA_STANDALONE=True`
  (as on takwimubridge.pythonanywhere.com) the site is the tool alone: it opens at `/`,
  the SST pages and dataset catalogue are switched off, the sign-up and password pages
  take the tool's look, emails and page titles say "TakwimuBridge QDA", and the admin
  shows only users, QDA projects and feedback (`databridge/urls_qda.py`). Old `/qda/…`
  addresses redirect. `DJANGO_SST_WEBSITE_URL` adds a link to an SST website hosted
  elsewhere. Without the switch, the tool is at `/qda/` on the full SST website.

- **Opening page.** The tool opens on a sign-in page (`qda/views.py: welcome`). Signed-in
  users, and visitors who chose **Continue without an account** this browser session
  (a session cookie), can use the app pages; everyone else is sent to sign in and
  brought back afterwards. Guests' projects stay in their browser only. Switch guests
  off with `DJANGO_QDA_ALLOW_GUESTS=False`. The User Guide and About pages are public.
- **Accounts** are the site's accounts (on the SST website, one account works for the
  dataset catalogue and the QDA tool). People sign in with their username or email address
  (`accounts/backends.py`); new sign-ups need an email no other account uses.
- **Storage.** The browser keeps the working copy (fast, and it keeps working if the
  connection drops) and `cloud.js` uploads each change a moment later to
  `/qda/api/projects/` (`qda/api.py`). Each project is stored as rows — `Project`,
  `Analysis`, `Source` (transcripts), `Theme`, `Coding` (`qda/models.py`) — so the admin
  can browse everything; `qda/sync.py` converts between the app's project document and
  those rows without losing anything.
- **No silent overwrites.** Every upload names the revision it started from. If the same
  project changed on another computer meanwhile, the server refuses and the browser keeps
  its version as a separate "(conflicted copy)" project. An upload whose reply was lost
  (dropped mobile connection) can be resent safely. Large uploads are gzipped, and
  transcripts are only re-sent when they change.
- **Signing out** (sidebar or My Account) uploads what's left and removes the account's
  projects from that browser, which matters on shared computers. Logging out from the
  website's menu has the same effect the next time the tool is opened.
- **Admin** (`/admin/` → TakwimuBridge QDA): every researcher's projects, sources, themes
  and coded references, searchable. Project content is read-only there (the researchers'
  browsers own it). Actions: *Download backup (JSON)*, which anyone can restore in the
  tool with Projects → Restore; *Move to trash* / *Restore from trash* (deleting in the
  app also moves a project to the trash); and delete for good. Deactivate a person by
  unticking *Active* on their user account.
- **Feedback.** *Send feedback*, in the sidebar and on the sign-in page, lets anyone
  (signed in or not) tell the team about a problem, something hard to use, or an idea,
  with an optional email for a reply (`qda/feedback.py`, `static/qda/js/feedback.js`).
  Unless the sender unticks it, the message carries the page, browser, screen size and
  the last few script errors (the sender sees exactly what's included; never project
  content). Read it in the admin under *TakwimuBridge QDA → Feedback*, newest first, and
  mark each one *Being looked at* or *Resolved*, with notes. With email set up,
  `DJANGO_QDA_FEEDBACK_EMAILS` also sends each message to the team. Senders are limited
  to 10 messages per 10 minutes, and all signed-out senders together to 100 an hour.

Data protection: transcripts can contain personal information, and SST's administrators
can read every project stored here. Check that this fits the projects' consent forms
and Tanzania's Personal Data Protection Act.

## Running the tests

```bash
python manage.py test
```

Covers the QDA sync (document ↔ rows, revisions, conflicts, resends, gzip, size limits,
CSRF, one user never seeing another's projects), the sign-in page and its guest mode,
the admin actions, sign-in by username or email, sign-up and password change/reset,
feedback (validation, limits, emails, admin), and the tool running as its own website.

## Deployment (PythonAnywhere)

You can start on a free account and upgrade later without starting over (step 8).

- **Free account:** the database is a SQLite file in the project folder (leave
  `DATABASE_URL` empty). Limits: about 512 MB of disk; outgoing connections only to an
  allowlist of sites, so most email services can't be reached and password-reset links
  stay hidden; the site lives at your PythonAnywhere address; and the web app stops unless
  you click *Run until 3 months from today* on the *Web* tab at least every three months.
- **Paid account:** adds Postgres (bought on the *Databases* tab) and outgoing email.

Below, `<you>` is your PythonAnywhere username. Your site's address will be
`<you>.eu.pythonanywhere.com` on the EU site (eu.pythonanywhere.com, closer to Tanzania)
or `<you>.pythonanywhere.com` on the US site. Accounts can't move between the two later.

1. **Database (paid accounts only; skip on a free account).** On the *Databases* tab,
   buy Postgres, set its superuser password and note the host and port. In a *Bash console*:
   ```bash
   psql -h <host> -p <port> -U super
   CREATE DATABASE databridge;
   CREATE USER databridge WITH PASSWORD 'choose-a-long-password';
   ALTER DATABASE databridge OWNER TO databridge;
   \q
   ```
   (MySQL also works: add `mysqlclient` to `requirements.txt` and use a `mysql://`
   `DATABASE_URL`. Postgres is the better fit: proper full-text search later, and easy
   to move to another host.)
2. **Code and packages** (*Consoles* tab → *Bash*):
   ```bash
   git clone -b databridge-django https://github.com/RESEARCH-STD/SITE-1.git databridge
   cd databridge
   mkvirtualenv --python=python3.12 databridge-venv
   pip install --no-cache-dir -r requirements.txt
   ```
   `mkvirtualenv` switches the console into the new environment; in later consoles, run
   `workon databridge-venv` first. `--no-cache-dir` saves disk space.
3. **Settings.** Create `.env` from the example, with a new secret key:
   ```bash
   cp .env.example .env
   sed -i "s|^DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(50))')|" .env
   ```
   Then add your site's address (`$USER` is your username). On the EU site:
   ```bash
   sed -i "s|^DJANGO_ALLOWED_HOSTS=.*|DJANGO_ALLOWED_HOSTS=$USER.eu.pythonanywhere.com|" .env
   ```
   or on the US site:
   ```bash
   sed -i "s|^DJANGO_ALLOWED_HOSTS=.*|DJANGO_ALLOWED_HOSTS=$USER.pythonanywhere.com|" .env
   ```
   Check it with `grep ALLOWED_HOSTS .env`: it must match the address in your browser,
   without `https://`. If it doesn't, every page shows "Bad Request (400)".
   For the TakwimuBridge QDA site, make the tool the whole site:
   ```bash
   sed -i "s|^DJANGO_QDA_STANDALONE=.*|DJANGO_QDA_STANDALONE=True|" .env
   ```
   `DJANGO_DEBUG` is already `False` there. On a paid account, also set
   `DATABASE_URL=postgres://databridge:choose-a-long-password@<host>:<port>/databridge`,
   and the `DJANGO_EMAIL_*` lines once an email service is set up (the *Files* tab has an
   editor). Never commit `.env`; it holds the secret key and passwords.
4. **Prepare** (same console, inside `databridge/`):
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   python manage.py seed_demo_data && python manage.py seed_sst_placeholders   # optional, SST website only
   ```
5. **Web app.** *Web* tab → *Add a new web app* → *Manual configuration* → Python 3.12
   (the same version as the virtualenv). Then, on the *Web* tab:
   - *Virtualenv:* `/home/<you>/.virtualenvs/databridge-venv`
   - *WSGI configuration file:* open it, delete everything in it, and paste:
     ```python
     import os, sys
     path = "/home/<you>/databridge"
     if path not in sys.path:
         sys.path.insert(0, path)
     os.environ["DJANGO_SETTINGS_MODULE"] = "databridge.settings"
     from django.core.wsgi import get_wsgi_application
     application = get_wsgi_application()
     ```
   - *Static files:* URL `/static/`, directory `/home/<you>/databridge/staticfiles`. Don't
     add one for `/media/`: uploaded dataset files must only be reachable through the
     download page, which requires signing in.
   - *Force HTTPS:* on. Then click *Reload*.

   If pages keep redirecting to themselves, add `DJANGO_SECURE_SSL_REDIRECT=False` to
   `.env` and reload. If the site shows an error, the *Error log* link on the *Web* tab
   says why.
6. **Updating later** (Bash console), then *Reload* on the *Web* tab:
   ```bash
   workon databridge-venv && cd ~/databridge && git pull && pip install --no-cache-dir -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput
   ```
7. **Backups.** Add a daily job on the *Tasks* tab; it keeps two weeks of copies in
   `~/backups`. Run it once in a console first to check it works, and download a copy
   now and then.
   - Free account (SQLite):
     ```bash
     cd ~/databridge && mkdir -p ~/backups && ~/.virtualenvs/databridge-venv/bin/python -c "import sqlite3, datetime, pathlib; sqlite3.connect('db.sqlite3').backup(sqlite3.connect(str(pathlib.Path.home() / 'backups' / f'databridge-{datetime.date.today()}.sqlite3')))" && find ~/backups -name 'databridge-*' -mtime +14 -delete
     ```
   - Paid account (Postgres):
     ```bash
     cd ~/databridge && mkdir -p ~/backups && pg_dump "$(~/.virtualenvs/databridge-venv/bin/python -c 'from dotenv import dotenv_values; print(dotenv_values(".env")["DATABASE_URL"])')" | gzip > ~/backups/databridge-$(date +%F).sql.gz && find ~/backups -name 'databridge-*' -mtime +14 -delete
     ```
8. **Upgrading from free to paid** (moves everything from SQLite to Postgres). Do it at a
   quiet time: anything saved between steps 2 and 4 below isn't copied.
   1. Upgrade on the *Account* page, then do step 1 above.
   2. Copy the data out of SQLite (Bash console):
      ```bash
      workon databridge-venv && cd ~/databridge
      python manage.py dumpdata --natural-foreign --natural-primary --exclude contenttypes --exclude auth.permission --exclude admin.logentry --exclude sessions -o ~/data.json
      ```
   3. Put the Postgres `DATABASE_URL` in `.env`, then load the data into Postgres:
      ```bash
      python manage.py migrate
      python manage.py loaddata ~/data.json
      ```
   4. *Reload* on the *Web* tab. Accounts, QDA projects (transcripts, themes, coding)
      and datasets are all kept, and uploaded files stay where they are; everyone just
      has to sign in again. Switch the backup job to the Postgres one, and keep
      `db.sqlite3` until you've checked the site.

## Not yet built (follow-up work)

- Email verification on signup (password reset works once outgoing email is configured).
- TakwimuBridge QDA: team projects shared by several researchers, inter-coder
  reliability, and AI-suggested codes (the server can now hold an AI key safely).
- Content moderation / reporting workflow beyond deleting via Django admin.
