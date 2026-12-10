from app.db.base import Base
from app import models


def test_expected_tables_are_registered():
    expected = {
        "companies",
        "company_branches",
        "jobs",
        "job_branch_assignments",
        "tags",
        "job_tags",
        "job_sources",
        "jobs_archive",
    }
    assert expected.issubset(set(Base.metadata.tables))


def test_company_has_logo_url():
    assert "logo_url" in Base.metadata.tables["companies"].columns


def test_job_has_external_posted_date_and_created_date():
    columns = Base.metadata.tables["jobs"].columns
    assert "posted_at" in columns
    assert "created_at" in columns


def test_archive_has_snapshot_and_archive_metadata():
    columns = Base.metadata.tables["jobs_archive"].columns
    assert "snapshot" in columns
    assert "archived_at" in columns
    assert "archive_reason" in columns


def test_live_jobs_are_admin_publishable():
    assert "is_published" in Base.metadata.tables["jobs"].columns
