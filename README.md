# Foody Bubble

> A full-stack recipe sharing platform with AI-powered dietary adaptations. Built with FastAPI, React 19, PostgreSQL, and Docker.

**[Live Demo](https://foodybubble.maorlevin.dev/) | [Documentation](./documents/INDEX.md) | [GitHub](https://github.com/Maor-levin/recipe-app)**

---

## Why This Exists

Home cooks collect recipes from multiple platforms (Instagram, TikTok, websites) with no centralized way to organize them or adapt them for dietary needs. Manually modifying recipes often means repeatedly copying them into ChatGPT.

This platform centralizes recipe management, adds personal notes, and uses AI-powered transformations for things like vegan or gluten-free versions—backed by intelligent caching that reduces API costs by ~90%.

Built as a full-stack portfolio project showcasing production-ready architecture, scalability, and performance optimization.

---

## Technical Highlights

**Performance & Scalability:**
- **Cache-aside pattern** with normalized keys reducing AI API costs by ~90%
- PostgreSQL with JSONB for flexible data storage

**Architecture & Code Quality:**
- **Service layer pattern** separating business logic from routes
- **End-to-end type safety** using SQLModel with Pydantic validation
- **Comprehensive error handling** with structured logging (Loguru)
- **RESTful API** with 20+ endpoints and auto-generated documentation

**Key Features:**
- JWT authentication with bcrypt hashing
- AI-powered recipe variants (OpenRouter API)
- Block-based recipe editor
- Real-time search and filtering
- Image optimization via Cloudinary CDN
- Community features (comments)
- Personal organization (favorites, auto-saved notes per recipe)

---

## Tech Stack

**Backend:**  
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=flat&logo=postgresql&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)

FastAPI • PostgreSQL • SQLModel • OpenRouter AI • Cloudinary • Docker

**Frontend:**  
![React](https://img.shields.io/badge/React-20232A?style=flat&logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat&logo=vite&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=flat&logo=tailwind-css&logoColor=white)

React 19 • Vite • Tailwind CSS • Axios • React Router

---

## Quick Start

**Prerequisites:** Docker & Docker Compose

```bash
# Clone and setup
git clone https://github.com/Maor-levin/foodybubble
cd foodybubble

# Configure environment
cp backend/env.example backend/.env
cp frontend-v2/env.example frontend-v2/.env
cp postgres.env.example postgres.env
# Edit .env files with your values (API keys, URLs, credentials)

# Launch
docker-compose up --build

# Access at http://localhost:5173
```

The section below is the one to follow on WSL. It is the same stack, plus logs, stop, and rollback.

**Detailed Setup:** See [Installation Guide](./documents/INSTALL.md)

---

## Run it on WSL

Use a terminal inside the Linux distro (Ubuntu on WSL), with the repo on the Linux filesystem, for example `~/foodybubble`. Docker Desktop needs WSL integration turned on for that distro, or Docker Engine needs to be installed inside the distro. Check with `docker compose version`. If that command is missing, `docker-compose` is the older name for the same file.

Copy the three example env files once. They are gitignored. The database host in `DATABASE_URL` stays `db`, which is the Postgres service name on the Compose network.

```bash
cp backend/env.example backend/.env
cp frontend-v2/env.example frontend-v2/.env
cp postgres.env.example postgres.env
```

Put a real `SECRET_KEY` in `backend/.env` before anyone else can reach the machine (`python3 -c 'import secrets; print(secrets.token_hex(32))'`). The placeholder OpenRouter and Cloudinary values are enough to boot. Generating a dietary variant or uploading a photo needs real keys.

### Start

```bash
docker compose up --build
```

That builds the backend and frontend-v2 images (those Dockerfiles are already in the repo), then starts four containers: the React app, the FastAPI API, Postgres 17.5, and Adminer. Postgres has to pass its healthcheck before the API starts, and the API has to pass its healthcheck before the UI starts.

Leave this terminal open to watch the log. For a start that returns you to the shell:

```bash
docker compose up --build -d
```

Then open:

- App: http://localhost:5173
- API docs: http://localhost:8000/docs
- Adminer: http://localhost:8080 (server name `db`, credentials from `postgres.env`)

`docker compose ps` shows `healthy` next to each service once the checks pass.

### Logs

```bash
docker compose logs -f
```

One service only:

```bash
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f db
docker compose logs -f adminer
```

The API also writes `backend/logs/app.log` on the host, because the backend folder is mounted into the container. `logs/` is gitignored.

### Stop

Stop and keep the containers and the database volume:

```bash
docker compose stop
```

If the stack is in the foreground, Ctrl+C stops it the same way.

Remove the containers and keep every recipe in the `pgdata` volume:

```bash
docker compose down
```

`docker compose down -v` deletes `pgdata` and the accounts and recipes in it. Use the rollback steps below when you want the previous code with the same data.

Start again after a stop with `docker compose up -d` (add `--build` after you change code).

### Roll back to the previous version

Nothing is pushed to a registry, and this repo has no git tags. The version that is running is the git commit you last built.

Write the current commit down before you move:

```bash
git rev-parse HEAD
```

Check out the commit you want to return to. `HEAD~1` is the parent of the commit you have checked out now.

```bash
git checkout HEAD~1
docker compose up --build -d
```

`pgdata` stays in place, so users and recipes stay. The API still creates any missing tables when it starts. Columns the app already added (`quantity_map`, `content_hash`) stay in place. Those startup statements only add a column when it is missing.

To run the latest code on main again:

```bash
git checkout main
docker compose up --build -d
```

`docker compose ps` should show all four services healthy after either command.

---

## Project Structure

```
backend/
├── auth/          # JWT authentication
├── services/      # Business logic (AI, caching)
├── routes/        # API endpoints
├── db/models/     # SQLModel entities
└── core/          # Configuration

frontend-v2/
├── components/    # React components (UI, modals, recipe, comments)
├── pages/         # Route pages
└── utils/         # API client, helpers
```

**Architecture Details:** See [Architecture Overview](./documents/ARCHITECTURE.md)

---

## Key Metrics

- **6 Database Tables** - Normalized schema with CASCADE relationships
- **20+ API Endpoints** - RESTful design with Pydantic validation
- **20+ React Components** - Reusable, well-structured UI
- **~5,000 Lines of Code** - Clean, maintainable, production-ready

---

## What I Learned

- Designing efficient caching strategies for external API calls
- Implementing service-layer architecture for maintainable codebases
- End-to-end type safety across database, API, and frontend
- Production considerations: logging, error handling, security best practices
- Docker orchestration for consistent development and deployment

---

## Documentation

- **[Installation Guide](./documents/INSTALL.md)** - Detailed setup instructions
- **[Architecture Overview](./documents/ARCHITECTURE.md)** - System design, database schema, and patterns
- **[API Documentation](http://localhost:8000/docs)** - Interactive API docs (FastAPI auto-generated)

---

## Screenshots

### Home Page
![Home Page](./documents/images/home-page.png)
*Recipe feed with search and filtering*

### Recipe Detail View
![Recipe Detail](./documents/images/recipe-detail.png)
*Complete recipe display with ingredients, instructions, and images*

### AI-Powered Recipe Transformation
![AI Before and After](./documents/images/before_and_after.png)
*Generate dietary variants (vegan, gluten-free, etc.) with a single click - intelligent caching reduces repeated API calls by ~90%*

### Block-Based Recipe Editor
![Recipe Editor - Part 1](./documents/images/recipe-editor1.png)
![Recipe Editor - Part 2](./documents/images/recipe-editor2.png)
*Flexible JSONB-backed editor supporting multiple block types (ingredients, instructions, images, subtitles)*

### Community Features
![Comments](./documents/images/comments.png)
*User comments and engagement on recipes*

---

## About

**Built by Maor Levin** | 2025

Full-stack portfolio project demonstrating modern web development practices, clean architecture, and production-ready code.

**[GitHub](https://github.com/Maor-levin/recipe-app)**

---

© 2025 Maor Levin. All Rights Reserved.
