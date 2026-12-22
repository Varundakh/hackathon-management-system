import re
import sqlite3
from contextlib import asynccontextmanager
from datetime import timezone
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import connect, initialize_database
from app.schemas import (
    CategoryCreate,
    EvaluationUpdate,
    EventCreate,
    ParticipantCreate,
    ScheduleItemCreate,
    SubmissionCreate,
    TeamCreate,
)


ROOT = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    initialize_database()
    yield


app = FastAPI(
    title="Hackathon Management System",
    description="Manage hackathon events, tracks, participants, teams, submissions, and judging.",
    version="1.0.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def rows_as_dicts(rows: list[sqlite3.Row]) -> list[dict]:
    return [dict(row) for row in rows]


def parse_datetime(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


@app.get("/api/categories")
def list_categories() -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    return rows_as_dicts(rows)


@app.post("/api/categories", status_code=201)
def create_category(payload: CategoryCreate) -> dict:
    try:
        with connect() as db:
            cursor = db.execute(
                "INSERT INTO categories (name, description) VALUES (?, ?)",
                (payload.name.strip(), payload.description.strip()),
            )
            row = db.execute(
                "SELECT * FROM categories WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
    except sqlite3.IntegrityError as error:
        raise HTTPException(status_code=409, detail="A category with that name already exists.") from error
    return dict(row)


@app.get("/api/events")
def list_events() -> list[dict]:
    with connect() as db:
        rows = db.execute(
            """
            SELECT e.*, c.name AS category_name,
                   (SELECT COUNT(*) FROM participants p WHERE p.event_id = e.id) AS participant_count,
                   (SELECT COUNT(*) FROM teams t WHERE t.event_id = e.id) AS team_count
            FROM events e JOIN categories c ON c.id = e.category_id
            ORDER BY e.starts_at ASC
            """
        ).fetchall()
    return rows_as_dicts(rows)


@app.post("/api/events", status_code=201)
def create_event(payload: EventCreate) -> dict:
    starts_at = parse_datetime(payload.starts_at)
    ends_at = parse_datetime(payload.ends_at)
    if ends_at <= starts_at:
        raise HTTPException(status_code=422, detail="Event end time must be after its start time.")
    try:
        with connect() as db:
            cursor = db.execute(
                """INSERT INTO events (name, category_id, venue, starts_at, ends_at, description)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    payload.name.strip(),
                    payload.category_id,
                    payload.venue.strip(),
                    starts_at.isoformat(),
                    ends_at.isoformat(),
                    payload.description.strip(),
                ),
            )
            row = db.execute(
                """SELECT e.*, c.name AS category_name FROM events e
                   JOIN categories c ON c.id = e.category_id WHERE e.id = ?""",
                (cursor.lastrowid,),
            ).fetchone()
    except sqlite3.IntegrityError as error:
        raise HTTPException(status_code=404, detail="The selected category does not exist.") from error
    return dict(row)


@app.get("/api/participants")
def list_participants(event_id: int | None = Query(default=None)) -> list[dict]:
    query = """
        SELECT p.*, e.name AS event_name, t.name AS team_name
        FROM participants p JOIN events e ON e.id = p.event_id
        LEFT JOIN teams t ON t.id = p.team_id
    """
    params = ()
    if event_id is not None:
        query += " WHERE p.event_id = ?"
        params = (event_id,)
    query += " ORDER BY p.created_at DESC"
    with connect() as db:
        rows = db.execute(query, params).fetchall()
    return rows_as_dicts(rows)


@app.post("/api/participants", status_code=201)
def register_participant(payload: ParticipantCreate) -> dict:
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", payload.email.strip()):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    with connect() as db:
        if payload.team_id is not None:
            team = db.execute(
                "SELECT event_id FROM teams WHERE id = ?", (payload.team_id,)
            ).fetchone()
            if team is None or team["event_id"] != payload.event_id:
                raise HTTPException(status_code=422, detail="The selected team must belong to this event.")
        try:
            cursor = db.execute(
                """INSERT INTO participants (event_id, team_id, full_name, email, institution)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    payload.event_id,
                    payload.team_id,
                    payload.full_name.strip(),
                    payload.email.strip().lower(),
                    payload.institution.strip(),
                ),
            )
        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409, detail="This email is already registered for the event."
            ) from error
        row = db.execute(
            """SELECT p.*, e.name AS event_name, t.name AS team_name
               FROM participants p JOIN events e ON e.id = p.event_id
               LEFT JOIN teams t ON t.id = p.team_id WHERE p.id = ?""",
            (cursor.lastrowid,),
        ).fetchone()
    return dict(row)


@app.get("/api/teams")
def list_teams(event_id: int | None = Query(default=None)) -> list[dict]:
    query = """
        SELECT t.*, e.name AS event_name, c.name AS category_name,
               (SELECT COUNT(*) FROM participants p WHERE p.team_id = t.id) AS member_count,
               s.id AS submission_id, s.title AS submission_title, s.score AS submission_score
        FROM teams t JOIN events e ON e.id = t.event_id
        JOIN categories c ON c.id = t.category_id
        LEFT JOIN submissions s ON s.team_id = t.id
    """
    params = ()
    if event_id is not None:
        query += " WHERE t.event_id = ?"
        params = (event_id,)
    query += " ORDER BY t.created_at DESC"
    with connect() as db:
        rows = db.execute(query, params).fetchall()
    return rows_as_dicts(rows)


@app.post("/api/teams", status_code=201)
def create_team(payload: TeamCreate) -> dict:
    try:
        with connect() as db:
            cursor = db.execute(
                "INSERT INTO teams (event_id, category_id, name) VALUES (?, ?, ?)",
                (payload.event_id, payload.category_id, payload.name.strip()),
            )
            row = db.execute(
                """SELECT t.*, e.name AS event_name, c.name AS category_name
                   FROM teams t JOIN events e ON e.id = t.event_id
                   JOIN categories c ON c.id = t.category_id WHERE t.id = ?""",
                (cursor.lastrowid,),
            ).fetchone()
    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409, detail="Check the event and track, and use a unique team name per event."
        ) from error
    return dict(row)


@app.get("/api/schedule")
def list_schedule(event_id: int | None = Query(default=None)) -> list[dict]:
    query = """SELECT s.*, e.name AS event_name FROM schedule_items s
               JOIN events e ON e.id = s.event_id"""
    params = ()
    if event_id is not None:
        query += " WHERE s.event_id = ?"
        params = (event_id,)
    query += " ORDER BY s.starts_at"
    with connect() as db:
        rows = db.execute(query, params).fetchall()
    return rows_as_dicts(rows)


@app.post("/api/schedule", status_code=201)
def create_schedule_item(payload: ScheduleItemCreate) -> dict:
    starts_at = parse_datetime(payload.starts_at)
    ends_at = parse_datetime(payload.ends_at)
    if ends_at <= starts_at:
        raise HTTPException(status_code=422, detail="Schedule item end time must be after its start time.")
    with connect() as db:
        if db.execute("SELECT 1 FROM events WHERE id = ?", (payload.event_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Event not found.")
        cursor = db.execute(
            """INSERT INTO schedule_items (event_id, title, starts_at, ends_at, location, description)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                payload.event_id,
                payload.title.strip(),
                starts_at.isoformat(),
                ends_at.isoformat(),
                payload.location.strip(),
                payload.description.strip(),
            ),
        )
        row = db.execute(
            """SELECT s.*, e.name AS event_name FROM schedule_items s
               JOIN events e ON e.id = s.event_id WHERE s.id = ?""",
            (cursor.lastrowid,),
        ).fetchone()
    return dict(row)


@app.get("/api/submissions")
def list_submissions() -> list[dict]:
    with connect() as db:
        rows = db.execute(
            """SELECT s.*, t.name AS team_name, e.name AS event_name, c.name AS category_name
               FROM submissions s JOIN teams t ON t.id = s.team_id
               JOIN events e ON e.id = t.event_id
               JOIN categories c ON c.id = t.category_id
               ORDER BY s.submitted_at DESC"""
        ).fetchall()
    return rows_as_dicts(rows)


@app.post("/api/submissions", status_code=201)
def create_submission(payload: SubmissionCreate) -> dict:
    if not payload.project_url.startswith(("https://", "http://")):
        raise HTTPException(status_code=422, detail="Project URL must start with http:// or https://.")
    try:
        with connect() as db:
            cursor = db.execute(
                """INSERT INTO submissions (team_id, title, summary, project_url)
                   VALUES (?, ?, ?, ?)""",
                (
                    payload.team_id,
                    payload.title.strip(),
                    payload.summary.strip(),
                    payload.project_url.strip(),
                ),
            )
            row = db.execute(
                """SELECT s.*, t.name AS team_name FROM submissions s
                   JOIN teams t ON t.id = s.team_id WHERE s.id = ?""",
                (cursor.lastrowid,),
            ).fetchone()
    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409, detail="The team does not exist or has already submitted a project."
        ) from error
    return dict(row)


@app.patch("/api/submissions/{submission_id}/evaluation")
def evaluate_submission(submission_id: int, payload: EvaluationUpdate) -> dict:
    with connect() as db:
        result = db.execute(
            "UPDATE submissions SET score = ?, judge_notes = ? WHERE id = ?",
            (payload.score, payload.judge_notes.strip(), submission_id),
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Submission not found.")
        row = db.execute(
            "SELECT * FROM submissions WHERE id = ?", (submission_id,)
        ).fetchone()
    return dict(row)


@app.get("/api/dashboard")
def dashboard() -> dict:
    with connect() as db:
        counts = db.execute(
            """SELECT
                (SELECT COUNT(*) FROM events) AS events,
                (SELECT COUNT(*) FROM participants) AS participants,
                (SELECT COUNT(*) FROM teams) AS teams,
                (SELECT COUNT(*) FROM submissions) AS submissions"""
        ).fetchone()
        upcoming = db.execute(
            """SELECT e.id, e.name, e.venue, e.starts_at, c.name AS category_name
               FROM events e JOIN categories c ON c.id = e.category_id
               WHERE julianday(e.ends_at) >= julianday('now') ORDER BY e.starts_at LIMIT 4"""
        ).fetchall()
        winners = db.execute(
            """SELECT s.title, s.score, t.name AS team_name, c.name AS category_name
               FROM submissions s JOIN teams t ON t.id = s.team_id
               JOIN categories c ON c.id = t.category_id
               WHERE s.score IS NOT NULL ORDER BY s.score DESC LIMIT 5"""
        ).fetchall()
    return {"counts": dict(counts), "upcoming_events": rows_as_dicts(upcoming), "leaderboard": rows_as_dicts(winners)}
