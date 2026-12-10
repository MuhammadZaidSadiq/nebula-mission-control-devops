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
├── .github/workflows/ci.yml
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
│   └── tests/test_app.py
├── database/init.sql
├── k8s/nebula.yaml
├── ansible/
│   ├── inventory.ini
│   └── playbook.yml
├── terraform/main.tf
├── selenium/
│   ├── requirements.txt
│   └── test_nebula.py
├── monitoring/
│   ├── docker-compose.yml
│   ├── prometheus.yml
│   └── grafana/
├── security/docker-compose.sonarqube.yml
├── docker-compose.yml
├── Jenkinsfile
├── sonar-project.properties
├── run_local.py
├── requirements-local.txt
├── .env.example
├── .gitignore
└── README.md
```

## DevOps implementation completed

- [x] Three-tier application
- [x] Git and GitHub repository
- [x] Docker Compose deployment on Amazon EC2
- [x] Docker images pushed to private Amazon ECR repositories
- [x] Jenkins CI/CD pipeline with GitHub webhook configuration
- [x] GitHub Actions CI workflow
- [x] Kubernetes single-node deployment with Minikube
- [x] Kubernetes multi-node deployment with a worker node
- [x] Ansible configuration automation with idempotency verification
- [x] Terraform infrastructure import, state, outputs and no-drift plan
- [x] Selenium end-to-end tests for Compose and Kubernetes deployments
- [x] Prometheus, Node Exporter and Grafana monitoring
- [x] SonarQube code analysis
- [x] Trivy image, filesystem and configuration scanning

## Service endpoints

Replace `<EC2_PUBLIC_IP>` with the current public IPv4 address of the EC2
instance.

| Service | Endpoint |
|---|---|
| Nebula Docker Compose | `http://<EC2_PUBLIC_IP>` |
| Nebula Kubernetes | `http://<EC2_PUBLIC_IP>:30080` |
| Jenkins | `http://<EC2_PUBLIC_IP>:8080` |
| Grafana | `http://<EC2_PUBLIC_IP>:3000` |
| Prometheus | `http://<EC2_PUBLIC_IP>:9090` |
| SonarQube | `http://<EC2_PUBLIC_IP>:9000` |

## Security scan summary

SonarQube analysis completed successfully for the Nebula project.

Trivy generated four reports:

- Backend image: 56 HIGH, 0 CRITICAL
- Frontend image: 75 HIGH, 3 CRITICAL
- Repository filesystem: vulnerability and secret scan completed
- Configuration scan: Docker, Kubernetes and Terraform findings reported

The main remediation items are updating base images, running containers as
non-root where supported, adding Kubernetes security contexts, enabling ECR
scan-on-push, and reviewing mutable ECR tags. Reports are generated under
`security/reports/` on the EC2 instance and are not committed by default.

## Operational notes

- Keep `.env`, `monitoring/.env`, `security/.env`, Terraform state, Jenkins
  credentials, Sonar tokens and EC2 key files private.
- MySQL port `3306` is not exposed publicly.
- Stop the EC2 instance when it is not being used to control cost. The public
  IP may change after a stop/start unless an Elastic IP is attached; update
  the Jenkins webhook and service URLs if it changes.
