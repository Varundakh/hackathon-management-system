from datetime import datetime
from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    description: str = Field(default="", max_length=240)


class EventCreate(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    category_id: int
    venue: str = Field(min_length=2, max_length=120)
    starts_at: datetime
    ends_at: datetime
    description: str = Field(default="", max_length=1000)


class ParticipantCreate(BaseModel):
    event_id: int
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    institution: str = Field(default="", max_length=120)
    team_id: int | None = None


class TeamCreate(BaseModel):
    event_id: int
    category_id: int
    name: str = Field(min_length=2, max_length=80)


class ScheduleItemCreate(BaseModel):
    event_id: int
    title: str = Field(min_length=2, max_length=120)
    starts_at: datetime
    ends_at: datetime
    location: str = Field(default="", max_length=120)
    description: str = Field(default="", max_length=500)


class SubmissionCreate(BaseModel):
    team_id: int
    title: str = Field(min_length=3, max_length=120)
    summary: str = Field(min_length=10, max_length=1500)
    project_url: str = Field(min_length=8, max_length=500)


class EvaluationUpdate(BaseModel):
    score: float = Field(ge=0, le=100)
    judge_notes: str = Field(default="", max_length=1000)
