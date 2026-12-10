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

## Database config
1. Add the PostgreSQL database URL in .env.example and save as .env
## Running the project
- activate the env
```bash
.venv\Scripts\activate.bat
   ```
- then run the fastapi server and streamlit server

- streamlit server
- ```bash
streamlit run public_app.py
```
- fastapi
```bash
uvicorn app.main:app --reload
```
