# Apprentice Buddy

A Flask web application for degree apprentices to log off-the-job training, link each
activity to Knowledge/Skill/Behaviour (KSB) outcomes, and receive mentor reviews.
Built for VH5024 Software Engineering & Agile. All data is fictional.

## Roles
| Role | Can do |
|---|---|
| Apprentice | Register, add/view/edit/delete own log entries, filter and search, export CSV, see KSB coverage and reviews |
| Mentor | See assigned mentees, view their logs, write reviews |
| Admin | List users, change roles, assign mentors, delete users (last admin protected) |

## Run locally
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python run.py
```
Open http://127.0.0.1:5000. The database is created and filled with demo data on first start.

## Demo accounts (fictional)
| Role | Name | Email | Password |
|---|---|---|---|
| Admin | Alex Morgan | admin@apprenticebuddy.test | Admin123! |
| Mentor | Priya Shah | priya.mentor@apprenticebuddy.test | Mentor123! |
| Mentor | Daniel Okafor | daniel.mentor@apprenticebuddy.test | Mentor123! |
| Apprentice (mentor: Priya) | Luke Bennett | luke@apprenticebuddy.test | Apprentice123! |
| Apprentice (mentor: Priya) | Aisha Khan | aisha@apprenticebuddy.test | Apprentice123! |
| Apprentice (mentor: Daniel) | Michael Reyes | michael@apprenticebuddy.test | Apprentice123! |
| Apprentice (mentor: Daniel) | Sam Carter | sam@apprenticebuddy.test | Apprentice123! |
| Apprentice (no mentor) | Jordan Blake | jordan@apprenticebuddy.test | Apprentice123! |

## Run the tests
```bash
python -m unittest discover -s tests -t . -v
```

## Project structure
```
app/
  __init__.py        application factory, error handlers, CLI commands
  config.py          settings from environment variables
  db.py  schema.sql  SQLite connection and table definitions
  validators.py      pure validation functions
  security.py        CSRF, login_required, role_required
  logging_config.py  rotating file log + console
  repositories/      all SQL (one class per table group)
  services/          business rules and permissions
  routes/            thin Flask blueprints
  templates/ static/ Jinja2 pages and CSS
tests/               validator, service and route tests
```
Layers: routes -> services -> repositories -> database. Services receive repositories
through their constructors, so they can be tested without Flask.

## Deploy to Render
1. Push this folder to a GitHub repository.
2. On render.com choose New > Web Service, connect the repo.
3. Build command: `pip install -r requirements.txt`
   Start command: `gunicorn "app:create_app()" --bind 0.0.0.0:$PORT --workers 2`
4. Environment variables: `SECRET_KEY` (long random string), `SESSION_COOKIE_SECURE=1`.
5. Free web services use temporary storage, so the SQLite file resets when the service
   restarts or redeploys. The app re-seeds demo data automatically (`AUTO_SEED=1`),
   which is fine for marking. Check Render's current free-tier terms before submitting.

## Configuration
`SECRET_KEY`, `DATABASE_PATH`, `LOG_DIR`, `LOG_TO_FILE`, `AUTO_SEED`, `OTJ_TARGET_HOURS`
(demo target, default 120), `SESSION_COOKIE_SECURE`.
