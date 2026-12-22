# Hackathon Management System

A lightweight full-stack workspace for organizing hackathons from event setup through project judging. The Python API and SQLite database power a responsive browser dashboard for organizers.

## Features

- Create events with dates, venue, descriptions, and a selected track.
- Manage hackathon tracks (categories), including starter tracks for AI & Machine Learning, Climate & Sustainability, HealthTech, FinTech, and Open Innovation.
- Register participants, avoid duplicate event registrations, and optionally assign a team.
- Create event teams and connect each team to a project track.
- Build an event program with timed sessions, locations, and notes.
- Collect one project submission per team and score it from 0 to 100.
- View event, participant, team, and submission totals alongside upcoming events and a score-ranked leaderboard.
- Persist data in a local SQLite database.

## Run locally

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Varundakh/hackathon-management-system.git
cd hackathon-management-system
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) for the dashboard. Interactive API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). The database is created at `data/hackathon.db` on first launch. Set `DATABASE_PATH` to store it elsewhere.

## API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET`, `POST` | `/api/categories` | List and add hackathon tracks |
| `GET`, `POST` | `/api/events` | List and create events |
| `GET`, `POST` | `/api/participants` | List and register participants; optionally filter by `event_id` |
| `GET`, `POST` | `/api/teams` | List and create teams; optionally filter by `event_id` |
| `GET`, `POST` | `/api/schedule` | List sessions and add schedule items; optionally filter by `event_id` |
| `GET`, `POST` | `/api/submissions` | List and submit team projects |
| `PATCH` | `/api/submissions/{id}/evaluation` | Save a judge score and notes |
| `GET` | `/api/dashboard` | Dashboard totals, upcoming events, and leaderboard |
| `GET` | `/api/health` | Service health check |

All write endpoints validate their input and return a useful HTTP error when a category, event, team, or submission conflicts with existing data.

## Development

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

The current dashboard is intended for a trusted local organizer. Add authentication, authorization, and deployment-specific protections before exposing organizer write endpoints to the public internet.
