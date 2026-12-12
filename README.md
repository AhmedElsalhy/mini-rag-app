# Mini-RAG App

A Python-based Retrieval-Augmented Generation (RAG) application for building document-grounded AI workflows. The project combines an API layer, embedding and language-model integrations, vector search, background processing, and monitoring in a containerized environment.

## Overview

The application is designed around a modular backend that supports document ingestion and indexing workflows, then uses retrieved context to support LLM-powered responses.

### Key Technologies

- **API:** FastAPI
- **Language and data layer:** Python, Pydantic, SQLAlchemy
- **LLM and embedding integrations:** provider-based integrations for services such as OpenAI and Cohere
- **Vector storage:** Qdrant and PostgreSQL with pgvector
- **Background jobs:** Celery
- **Messaging and task infrastructure:** RabbitMQ and Redis
- **Infrastructure:** Docker Compose and Nginx
- **Observability:** Prometheus, Grafana, Node Exporter, and PostgreSQL Exporter

## Architecture

The Docker environment brings together the main application and its supporting services:

| Component | Responsibility |
|---|---|
| FastAPI | HTTP API and application workflows |
| PostgreSQL + pgvector | Relational and vector storage |
| Qdrant | Vector similarity search |
| Celery worker | Asynchronous processing |
| Celery Beat | Scheduled background tasks |
| RabbitMQ | Celery message broker |
| Redis | Cache and task-result backend |
| Nginx | Reverse proxy |
| Prometheus and Grafana | Metrics collection and dashboards |
| Node Exporter and PostgreSQL Exporter | Infrastructure and database metrics |
| Flower | Celery task monitoring |

## Run with Docker Compose

### 1. Configure environment files

From the repository root:

```bash
cd docker/env

cp .env.example.app .env.app
cp .env.example.postgres .env.postgres
cp .env.example.grafana .env.grafana
cp .env.example.postgres-exporter .env.postgres-exporter
```

Configure the values in the generated files. Review the Docker setup documentation for any additional environment files required by the Compose configuration.

### 2. Configure Alembic

```bash
cd ../minirag
cp alembic.example.ini alembic.ini
```

Update the database connection settings for your environment.

### 3. Start the services

From the repository root:

```bash
cd docker
docker compose up --build -d
```

Check service status and logs:

```bash
docker compose ps
docker compose logs -f fastapi
```

## Local Service Endpoints

When running the provided Compose configuration locally:

| Service | URL |
|---|---|
| FastAPI | http://localhost:8000 |
| FastAPI Swagger UI | http://localhost:8000/docs |
| Nginx | http://localhost |
| Flower | http://localhost:5555 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |
| Qdrant Dashboard | http://localhost:6333/dashboard |

## Deployment

The application has also been deployed to an AWS Lightsail Linux instance using Docker Compose, with Nginx in front of the API and monitoring services for operational visibility.

## Notes

- Keep API keys, database passwords, and other secrets in local environment files. Do not commit populated `.env` files.
- Review the Docker configuration and environment examples before starting the full stack.
- For detailed container configuration and troubleshooting, see [docker/README.md](docker/README.md).

## Author

**Ahmed Salem** — [GitHub](https://github.com/AhmedElsalhy)
