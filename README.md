# Job Map Platform — Phase 1

A small, manually curated job-discovery platform. The public UI will show published jobs on a map and link to the original external posting/application page. It is not an applicant-tracking or recruitment-processing system.

## Phase 1 scope

- PostgreSQL schema and SQLAlchemy 2.x models
- Company logo URL
- Original external job posting date (`posted_at`) and database timestamps (`created_at`, `updated_at`)
- Job-to-branch and job-to-tag many-to-many relationships
- Job source attribution
- Archive records for removed jobs, including a JSON snapshot of related company, branch, tag, and source information
- Alembic initial migration and metadata tests

## Requirements

- Python 3.11+
- PostgreSQL 14+

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create a PostgreSQL database named `job_map`.
4. Copy `.env.example` to `.env` and update the connection string.
5. Export the environment variable (or use your shell's dotenv support):

   Linux/macOS:
   ```bash
   set -a && source .env && set +a
   ```

   PowerShell:
   ```powershell
   Get-Content .env | ForEach-Object {
     if ($_ -match '^([^#][^=]*)=(.*)$') {
       [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process')
     }
   }
   ```

6. Run the initial migration:

   ```bash
   alembic upgrade head
   ```

7. Run the schema metadata tests:

   ```bash
   pytest
   ```

## Important design decisions

- `companies.logo_url` stores a URL or path to a logo. We are not storing binary image data in PostgreSQL.
- `jobs.posted_at` means the original posting date from the external site. `created_at` means when the record was added to this platform.
- `jobs.is_published` is a simple admin-controlled visibility flag; there is no complex approval lifecycle.
- When a job is removed, the application should archive a full snapshot and delete the live job in one database transaction. The archive table is intentionally not connected to the live job through a cascading foreign key, so archived history remains available.
- The database schema is a foundation. The archive-copy-and-delete service and admin UI will be implemented in later steps.



running the project
-activate the env
penv\Scripts\activate.bat 
then run the fastapi server the the streamlit server

streamlit server
streamlit run public_app.py

fastapi
uvicorn app.main:app --reload



go through the job_map_platform_complete_documentation.md which contains complete details about the project files , and before comiting any changes to the project file we will go throught some changes to the proejct, and plan for the next step and design for the 