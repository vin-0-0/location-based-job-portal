from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class JobCreate(BaseModel):
    company_id: UUID
    title: str = Field(min_length=1, max_length=250)
    description: str | None = None

    employment_type: str | None = None
    work_mode: str | None = None

    external_url: str
    application_url: str | None = None
    posted_at: datetime | None = None

    salary_min: Decimal | None = Field(default=None, ge=0)
    salary_max: Decimal | None = Field(default=None, ge=0)
    salary_currency: str | None = Field(default=None, min_length=3, max_length=3)

    branch_ids: list[UUID] = Field(default_factory=list)
    tag_ids: list[UUID] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_salary_range(self):
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            raise ValueError("salary_min cannot exceed salary_max")
        return self


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=250)
    description: str | None = None
    employment_type: str | None = None
    work_mode: str | None = None
    external_url: str | None = None
    application_url: str | None = None
    posted_at: datetime | None = None
    salary_min: Decimal | None = Field(default=None, ge=0)
    salary_max: Decimal | None = Field(default=None, ge=0)


class JobTagAssignment(BaseModel):
    tag_ids: list[UUID] = Field(default_factory=list)