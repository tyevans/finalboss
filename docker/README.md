# Docker Infrastructure

This directory contains the modularized Docker Compose configuration for the Final Boss application.

## Architecture

The infrastructure is split into modular compose files:

- `compose.yml` - Main compose file that includes all modules
- `compose.database.yml` - PostgreSQL database and Adminer
- `compose.cache.yml` - Redis cache service
- `compose.keycloak.yml` - Keycloak authentication service
- `compose.app.yml` - React application service

## Services

### Application (`app`)
- **Port**: 3000
- **Description**: React development server with hot reload
- **Dependencies**: database, redis, keycloak

### Database (`db`)
- **Port**: 5432
- **Description**: PostgreSQL 15 with databases for both the app (`finalboss`) and Keycloak (`keycloak`)
- **Credentials**: 
  - Username: `finalboss`
  - Password: `finalboss_password`
  - Databases: `finalboss`, `keycloak`

### Cache (`redis`)
- **Port**: 6379
- **Description**: Redis for caching and session storage

### Authentication (`keycloak`)
- **Port**: 8080
- **Description**: Keycloak identity and access management
- **Admin Credentials**:
  - Username: `admin`
  - Password: `admin`
- **Realm**: `finalboss`
- **Client**: `finalboss-client`

### Database Admin (`adminer`)
- **Port**: 9081
- **Description**: Web-based database administration tool

## Quick Start

### Using Docker Compose directly:
```bash
# Start all services
docker-compose -f docker/compose.yml up -d

# View logs
docker-compose -f docker/compose.yml logs -f

# Stop all services
docker-compose -f docker/compose.yml down
```

### Using the management script:
```bash
# Start all services in background
./docker-manage.sh up -d

# View logs
./docker-manage.sh logs -f

# Stop all services
./docker-manage.sh down

# Open Keycloak admin console
./docker-manage.sh keycloak

# Open database admin interface
./docker-manage.sh adminer

# Clean up everything
./docker-manage.sh clean
```

## Access URLs

- **Application**: http://localhost:3000
- **Keycloak Admin**: http://localhost:8080
- **Database Admin**: http://localhost:9081
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

## Environment Variables

The React app is configured with the following Keycloak environment variables:

- `REACT_APP_KEYCLOAK_URL=http://localhost:8080`
- `REACT_APP_KEYCLOAK_REALM=finalboss`
- `REACT_APP_KEYCLOAK_CLIENT_ID=finalboss-client`

## Database Setup

The PostgreSQL container automatically creates two databases:
- `finalboss` - For the main application
- `keycloak` - For Keycloak's data

This is handled by the `init-database.sh` script that runs on first startup.

## Keycloak Configuration

The Keycloak service comes pre-configured with:
- A realm called `finalboss`
- A public client `finalboss-client` configured for the React app
- Proper CORS settings for local development
- Registration enabled for new users

## Development Notes

- The React app uses polling for file watching to work properly in Docker
- All services are on the same Docker network for internal communication
- Volumes are used for persistent data (database, redis, node_modules)
- The database initialization script only runs on first startup

## Troubleshooting

### Services won't start
```bash
# Check service status
./docker-manage.sh status

# View logs for specific service
./docker-manage.sh logs keycloak

# Rebuild and restart
./docker-manage.sh down
./docker-manage.sh build
./docker-manage.sh up -d
```

### Database connection issues
```bash
# Check if database is ready
docker-compose -f docker/compose.yml exec db pg_isready -U finalboss

# Connect to database directly
docker-compose -f docker/compose.yml exec db psql -U finalboss -d finalboss
```

### Keycloak not accessible
- Wait for Keycloak to fully start (can take 1-2 minutes)
- Check health: `curl http://localhost:8080/health/ready`
- Verify database connection in Keycloak logs
