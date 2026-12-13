# Local Development Environment Setup

## Prerequisites

Install Python 3.12+, Docker Desktop, and Node.js 20 LTS. Run 'make bootstrap' in the monorepo root to seed local Postgres and Redis.

## Running Tests

Execute 'pytest -q' for unit tests. Integration tests require Docker containers running via 'docker compose up -d'.
