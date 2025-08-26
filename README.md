# Containerize Python Application

This repository contains a multi-service Python application that demonstrates containerization with Docker. The application consists of a web service and a worker service that communicate through Redis and PostgreSQL.

## Project Structure

```
multi-service-app/
├── web/
│   ├── app.py          # Flask web application
│   ├── requirements.txt # Web service dependencies
│   └── Dockerfile      # Web service container
├── worker/
│   ├── worker.py       # Background task worker
│   ├── requirements.txt # Worker service dependencies
│   └── Dockerfile      # Worker service container
└── docker-compose.yml  # Multi-service orchestration
```

## Services

- **Web Service**: Flask-based REST API for handling HTTP requests
- **Worker Service**: Background task processor for long-running operations
- **Redis**: Message queue and caching layer
- **PostgreSQL**: Persistent data storage

## Features

- RESTful API endpoints for task management
- Background task processing with Redis queue
- Health monitoring for all services
- Caching with Redis
- Persistent data storage with PostgreSQL

## API Endpoints

### Web Service (Port 5000)

- `GET /` - Application status
- `GET /health` - Health check for all services
- `GET /cache/<key>` - Get cached value
- `POST /cache/<key>/<value>` - Set cached value
- `POST /tasks` - Create a new background task
- `GET /tasks` - List all tasks
- `GET /tasks/<id>` - Get task status and result

## Getting Started

1. Clone this repository
2. Navigate to the `multi-service-app` directory
3. Run `docker-compose up` to start all services

```bash
cd multi-service-app
docker-compose up -d
```

## Development

To run the application locally:

```bash
# Start the services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Testing the Application

1. **Check application status:**
   ```bash
   curl http://localhost:5000/
   ```

2. **Create a background task:**
   ```bash
   curl -X POST http://localhost:5000/tasks \
     -H "Content-Type: application/json" \
     -d '{"type": "email", "data": {"to": "user@example.com"}}'
   ```

3. **Check task status:**
   ```bash
   curl http://localhost:5000/tasks/1
   ```

4. **List all tasks:**
   ```bash
   curl http://localhost:5000/tasks
   ```

## Docker Commands

```bash
# Build and start all services
docker-compose up -d

# View logs for specific service
docker-compose logs web
docker-compose logs worker

# Rebuild and restart services
docker-compose up -d --build

# Stop all services
docker-compose down

# Remove volumes (will delete database data)
docker-compose down -v
```

## Environment Variables

The application uses the following environment variables:

- `REDIS_HOST` - Redis server hostname (default: localhost)
- `REDIS_PORT` - Redis server port (default: 6379)
- `DB_HOST` - PostgreSQL server hostname (default: localhost)
- `DB_NAME` - Database name (default: postgres)
- `DB_USER` - Database username (default: postgres)
- `DB_PASSWORD` - Database password (default: password)
