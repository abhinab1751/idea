# GARUDA: Graph-Aware Vendor Cyber-Risk Simulation

GARUDA is an advanced, graph-aware vendor cyber-risk simulation workspace featuring an intelligent FastAPI backend, real-time threat intelligence agents, and a Next.js visualization console.

This document outlines the setup instructions required to run the full end-to-end stack locally, including the infrastructure, background intelligence agents, backend engines, and the frontend dashboard.

## Prerequisites

- Docker and Docker Compose
- Python 3.12+
- Node.js 18+ and `pnpm`
- API keys for intelligence providers (NewsAPI, OTX, NVD, AbuseIPDB, Groq, Gemini, Pinecone)

## Local Development Setup

Follow these instructions to run the entire system on your local machine.

### 1. Environment Variables

Copy the `.env.example` file to `.env` in the root directory:

```bash
cp .env.example .env
```

Ensure all API keys and environment variables are properly configured in your `.env` file. Do not include spaces around the `=` character (e.g., `NEWS_API_KEY=your_key_here`).

### 2. Infrastructure

The system requires PostgreSQL, Neo4j, and Kafka to be running locally. You can easily start these via Docker:

```bash
docker compose up -d
```

Verify that the containers are healthy. The Kafka UI will be available at `http://localhost:8080`.

### 3. Backend Setup

The project uses `uv` for lightning-fast Python dependency management.

```bash
# Sync dependencies
uv sync
```

The GARUDA backend is composed of three services. Open three separate terminal windows and run the following commands from the project root:

**Terminal 1: Propagation Engine (Port 8001)**  
Maintains the Neo4j graph state and performs physics/propagation simulations.
```bash
uv run python -m app.api.main
```

**Terminal 2: API Gateway & AI Engine (Port 8000)**  
Exposes the frontend API, handles WebSockets, and proxies simulations.
```bash
uv run python -m app.api.ai_engine.main
```

**Terminal 3: Streaming Intelligence Agents**  
Runs background consumer agents that poll OSINT sources and publish to Kafka.
```bash
export PYTHONPATH=$(pwd)
uv run python -m app.api.kafka_consumers.main
```

### 4. Frontend Setup

In a fourth terminal window, navigate to the web application directory, install dependencies, and start the development server:

```bash
cd app/web
pnpm install
pnpm dev
```

The UI dashboard will now be accessible at `http://localhost:3000`.

## Architecture Overview

- **Port 3000:** Next.js Frontend Dashboard
- **Port 8000:** AI Engine & API Gateway
- **Port 8001:** Propagation Physics Engine
- **Port 9092:** Kafka Message Broker
- **Port 8080:** Kafka UI Console
- **Port 7687:** Neo4j Database
- **Port 7474:** Neo4j Browser Console
