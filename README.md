# Nebula Mission Control

**Nebula Mission Control** is a deep-space operations platform built as the
application for a complete DevOps project on one Amazon EC2 instance.

Operators can launch spacecraft missions, assign commanders and destinations,
track progress and priority, search the mission fleet, and monitor calculated
signal strength and risk from a live operations dashboard.

## Three-tier architecture

```text
Browser
   |
   v
Tier 1: Nginx frontend
   |  /api requests
   v
Tier 2: Python Flask backend
   |  SQL queries
   v
Tier 3: MySQL database
```

| Tier | Technology | Responsibility |
|---|---|---|
| Frontend | HTML, CSS, JavaScript, Nginx | Mission dashboard and user interaction |
| Backend | Python, Flask, Gunicorn | REST API, validation, telemetry and metrics |
| Database | MySQL 8.4 | Persistent mission records |

## Features

- Launch a mission with spacecraft, destination, commander, objective,
  priority and launch date
- Four seeded demonstration missions
- Search and status filtering
- Mission progress advancement and completion
- Delete missions
- Live totals for active, completed and critical missions
- Backend-calculated signal strength and risk level
- Health endpoint for Docker, Kubernetes and CI/CD checks
- Prometheus-compatible `/metrics` endpoint
- Backend unit tests
- Responsive space-themed dashboard

## Run directly on a PC without Docker

Local mode uses the same frontend and Flask backend, with a local SQLite
database file instead of MySQL. It is for checking the application on a PC;
the EC2 deployment uses Nginx, Flask and MySQL in Docker.

On Windows, from the project folder:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.venv\Scripts\python.exe run_local.py
```

Open `http://127.0.0.1:5000`. Press `Ctrl+C` in the terminal to stop.
Local missions are stored in `nebula-local.db`.

## Run with Docker Compose

Requirements: Docker with the Compose plugin.

```bash
cp .env.example .env
# Edit .env and replace both example passwords.
docker compose up -d --build
docker compose ps
```

Open:

```text
http://localhost
```

If port 80 is already in use, change `FRONTEND_PORT` in `.env`, for example:

```text
FRONTEND_PORT=8081
```

Then open `http://localhost:8081`.

Stop the application without deleting mission data:

```bash
docker compose down
```

Delete the containers and the database volume:

```bash
docker compose down -v
```

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Backend and database health |
| `GET` | `/api/missions` | List, search and filter missions |
| `POST` | `/api/missions` | Create a mission |
| `PATCH` | `/api/missions/<id>` | Update progress or status |
| `DELETE` | `/api/missions/<id>` | Delete a mission |
| `GET` | `/api/stats` | Dashboard statistics |
| `GET` | `/metrics` | Prometheus metrics |

Example mission:

```json
{
  "name": "Scarlet Comet",
  "spacecraft": "NSV Comet",
  "destination": "Mars",
  "commander": "Commander Ayesha Khan",
  "objective": "Survey a landing corridor for the next crew mission.",
  "priority": "High",
  "launch_date": "2027-01-15"
}
```

## Run backend tests

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest
pytest -q
```

The tests use a temporary SQLite database. Docker and Kubernetes deployments
use MySQL.

## Project structure

```text
Nebula-Mission-Control/
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── backend/
│   ├── Dockerfile
│   ├── app.py
│   ├── requirements.txt
│   └── tests/
│       └── test_app.py
├── database/
│   └── init.sql
├── docker-compose.yml
├── run_local.py
├── requirements-local.txt
├── .env.example
├── .gitignore
└── README.md
```

## DevOps roadmap

- [x] Three-tier application
- [ ] GitHub repository
- [ ] Docker images pushed to Amazon ECR
- [ ] Jenkins CI/CD pipeline
- [ ] GitHub Actions workflow
- [ ] SonarQube code analysis
- [ ] Trivy image scanning
- [ ] Selenium browser test
- [ ] Kubernetes single-node deployment
- [ ] Kubernetes multi-node deployment
- [ ] Ansible configuration automation
- [ ] Terraform infrastructure automation
- [ ] Prometheus and Grafana monitoring
