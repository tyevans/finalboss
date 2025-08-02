# Final Boss API Backend

FastAPI backend server for the Final Boss Agent Management & Orchestration Platform.

## Features

- 🔐 **Keycloak Integration**: Secure authentication and authorization
- 🚀 **FastAPI**: Modern, fast Python web framework
- 📡 **RESTful API**: Well-documented REST endpoints
- 🔒 **JWT Authentication**: Token-based security
- 🐳 **Docker Support**: Containerized deployment
- 📊 **Health Checks**: Built-in health monitoring

## Quick Start

### Local Development

1. **Create and activate virtual environment:**
   ```bash
   cd backend
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create environment file:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Run the development server:**
   ```bash
   # Using the development script
   ./run_dev.sh
   
   # Or manually
   uvicorn main:app --host 0.0.0.0 --port 3001 --reload
   ```

5. **Access the API:**
   - API Server: http://localhost:3001
   - Interactive Docs: http://localhost:3001/docs
   - ReDoc: http://localhost:3001/redoc

### Docker Development

1. **Start all services:**
   ```bash
   cd docker
   docker-compose up -d
   ```

2. **View logs:**
   ```bash
   docker-compose logs -f api
   ```

## API Endpoints

### Public Endpoints

- `GET /health` - Health check
- `GET /api/echo` - Echo test endpoint

### Protected Endpoints (Require Authentication)

- `GET /api/protected-echo` - Protected echo test
- `GET /api/user/me` - Get current user information

### Authentication

The API uses JWT tokens from Keycloak for authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

## Configuration

Environment variables (set in `.env` file):

```bash
# API Configuration
API_HOST=0.0.0.0
API_PORT=3001
DEBUG=true

# Keycloak Configuration
KEYCLOAK_URL=http://localhost:8080
KEYCLOAK_REALM=finalboss
KEYCLOAK_CLIENT_ID=finalboss-client

# Database Configuration
DATABASE_URL=postgresql://finalboss:finalboss_password@localhost:5432/finalboss

# Redis Configuration
REDIS_URL=redis://localhost:6379

# Security
SECRET_KEY=your-secret-key-change-in-production
```

## Development

### Project Structure

```
backend/
├── main.py              # FastAPI application entry point
├── config.py            # Configuration settings
├── requirements.txt     # Python dependencies
├── Dockerfile          # Docker image definition
├── .env.example        # Environment variables template
├── run_dev.sh          # Development script
└── README.md           # This file
```

### Adding New Endpoints

1. Add your endpoint to `main.py`
2. Use `Depends(verify_token)` for protected endpoints
3. Document your endpoint with proper type hints and docstrings

Example:
```python
@app.get("/api/my-endpoint")
async def my_endpoint(token_info: dict = Depends(verify_token)):
    """My new endpoint that requires authentication"""
    return {"message": "Hello authenticated user!"}
```

### Testing the API

1. **Health Check:**
   ```bash
   curl http://localhost:3001/health
   ```

2. **Public Echo:**
   ```bash
   curl "http://localhost:3001/api/echo?message=Hello"
   ```

3. **Protected Echo (requires token):**
   ```bash
   curl -H "Authorization: Bearer YOUR_TOKEN" \
        "http://localhost:3001/api/protected-echo?message=Hello"
   ```

## Integration with React App

The React app includes an API client (`src/apiClient.js`) that automatically:
- Handles authentication tokens
- Refreshes expired tokens
- Redirects to login when needed

Example usage in React:
```javascript
import { apiClient } from './apiClient';

// Test connectivity
const health = await apiClient.healthCheck();

// Call protected endpoint
const userInfo = await apiClient.getUserInfo();
```

## Deployment

### Production Environment

1. Update `.env` with production values
2. Set `DEBUG=false`
3. Use a strong `SECRET_KEY`
4. Configure proper database and Redis URLs
5. Set up proper SSL certificates

### Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose -f docker/compose.yml up -d

# Scale the API service
docker-compose -f docker/compose.yml up -d --scale api=3
```

## Troubleshooting

### Common Issues

1. **Keycloak Connection Failed**
   - Ensure Keycloak is running on port 8080
   - Check `KEYCLOAK_URL` in environment variables
   - Verify realm and client configuration

2. **Token Verification Failed**
   - Check if Keycloak realm export is imported correctly
   - Verify client ID matches the configuration
   - Ensure token is not expired

3. **Database Connection Failed**
   - Check PostgreSQL is running
   - Verify database URL and credentials
   - Ensure database exists

### Logs

View API logs:
```bash
# Docker
docker-compose logs -f api

# Local development
# Logs are printed to console when running uvicorn
```

## Contributing

1. Follow Python PEP 8 style guidelines
2. Add type hints to all functions
3. Write docstrings for all endpoints
4. Test your changes locally before committing
5. Update this README if you add new features
