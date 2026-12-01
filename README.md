# Public Infrastructure Issue Resolution System

UCS503P-Project is a Django web application for reporting and managing public
infrastructure issues. It supports a role-based workflow that takes a complaint
from citizen submission through review, field inspection, assigned repair work,
and resolution.

## Features

- **Citizen accounts:** Register, sign in, report issues with a category,
  location, description, and optional media, and track submitted complaints.
- **Complaint routing:** Supervisors review complaints, set priority, and
  assign inspectors. Complaint assignments are recorded so reassignment history
  is retained.
- **Inspection and field work:** Inspectors record inspection results, assign
  workers, and review submitted work and evidence. Workers can view assigned
  tasks and submit completion reports.
- **Role-based access:** The application provides Citizen, Supervisor, Worker,
  Inspector, and Administrator roles, with department-aware user and complaint
  records.
- **Administration and analytics:** Django Admin can be used to manage users,
  roles, departments, categories, complaints, and work records. Administrators
  can view complaint analytics.
- **Location lookup:** The issue-reporting form can look up an address from
  coordinates using the OpenStreetMap Nominatim reverse-geocoding service.

## Technology

- Python and Django
- Django REST Framework
- SQLite for local development
- Django templates and static CSS

## Repository layout

The Django project is in the `code/` directory:

```text
code/
├── apps/
│   ├── accounts/       # Users, roles, authentication, dashboards
│   ├── complaints/     # Departments, categories, complaint workflow
│   └── inspections/    # Inspections, work assignments, submissions
├── config/             # Django settings and URL configuration
├── static/             # CSS and other static assets
├── templates/          # Shared application templates
├── manage.py
└── requirements.txt
```

## Getting started

### Prerequisites

- Python 3 and pip
- Internet access if you want to use address lookup

### Install and run

From the repository root, enter the Django project directory:

```bash
cd code
```

Create and activate a virtual environment.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project's runtime packages and initialize the local database:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py create_roles
```

Create an administrator account and start the development server:

```bash
python manage.py createsuperuser
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in a browser. The root
URL redirects to the login page. The Django administration site is available at
[http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/).

### Prepare application data

1. Sign in to Django Admin with the superuser created above.
2. Add departments and issue categories. Categories are associated with a
   department and are needed when citizens report complaints.
3. Use **Users** in Django Admin to assign the appropriate role and department
   to supervisor, inspector, and worker accounts. Citizens can register from
   the application.

## Run tests

From the `code/` directory, run the Django test suite:

```bash
python manage.py test
```

## Development and deployment notes

- The checked-in settings use SQLite, `DEBUG = True`, local-only allowed hosts,
  and a development-only Django secret key. These defaults are for local
  development, **not production**. Production requires a private
  `DJANGO_SECRET_KEY` and a persistent PostgreSQL `DATABASE_URL`.
- Uploaded complaint, inspection, and work evidence is stored under the
  project's media directory during local development.
- Reverse geocoding requires an internet connection and is subject to the
  OpenStreetMap Nominatim usage policy.

### Deploy to Vercel

1. Push this repository to GitHub and import it in Vercel. Set the Vercel
   **Root Directory** to `code` so Vercel can find `manage.py`,
   `requirements.txt`, and `vercel.json`.
2. Create a persistent PostgreSQL database (for example, Neon or Supabase) and
   add these Vercel environment variables for Production:
   - `DJANGO_SECRET_KEY`: a newly generated, private Django secret.
   - `DATABASE_URL`: Neon’s pooled PostgreSQL connection URL for the Vercel
     app. Use Neon’s direct connection URL when running migrations.
   - `DJANGO_ALLOWED_HOSTS`: any custom domain hostnames, comma-separated.
   - `DJANGO_CSRF_TRUSTED_ORIGINS`: full HTTPS origins for custom domains,
     comma-separated (for example, `https://example.com`).
3. Deploy from the Vercel dashboard. Vercel detects the Django WSGI app and
   collects static files during the build.
4. To import the current local records, open the Django app directory (`code`
   inside the repository) and export them while using the local SQLite
   settings:

   ```powershell
   python manage.py dumpdata --natural-foreign --natural-primary `
     --exclude contenttypes --exclude auth.permission --exclude sessions `
     --exclude admin.logentry `
     --indent 2 --output ..\deployment-data.json
   ```

   Configure the production `DATABASE_URL` in the shell, then run
   `python manage.py migrate`, `python manage.py loaddata
   ..\deployment-data.json`, and `python manage.py create_roles`. Verify the
   imported records before deleting the local export. `deployment-data.json`
   is ignored by Git because it contains application data.
5. To persist uploaded evidence, configure an S3-compatible object-storage
   bucket and set `OBJECT_STORAGE_BUCKET`, `OBJECT_STORAGE_ACCESS_KEY`,
   `OBJECT_STORAGE_SECRET_KEY`, `OBJECT_STORAGE_ENDPOINT_URL`, and
   `OBJECT_STORAGE_REGION` in Vercel. For AWS S3, use the bucket's region and
   an IAM access key limited to that bucket. Leave
   `OBJECT_STORAGE_ENDPOINT_URL` unset for standard AWS S3. Configure AWS CLI
   credentials locally without putting them in Git, then from the Django app
   directory upload the existing media using
   `aws s3 sync ..\\media\\ s3://YOUR_BUCKET_NAME/`. This preserves the
   `complaints/`, `inspections/`, and `work_submissions/` object keys stored in
   the database; database export alone does not transfer file contents.

Vercel's local filesystem is not persistent. Do not use the SQLite database for
production, and configure external object storage before relying on uploaded
complaint or work evidence.
