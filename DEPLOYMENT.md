# Production Deployment Checklist

## Security Configuration

### 1. JWT Secret Key
- [ ] Generate a cryptographically secure random key for `JWT_SECRET_KEY`
- [ ] Do NOT use the example value `your_super_secret_key_change_in_production`
- [ ] Recommended: Use `openssl rand -hex 32` to generate a secure key

### 2. MinIO Credentials
- [ ] Change default credentials `minioadmin/minioadmin`
- [ ] Set strong `MINIO_ACCESS_KEY` and `MINIO_SECRET_KEY`
- [ ] Enable TLS for MinIO in production (`MINIO_SECURE=true`)

### 3. Database
- [ ] Use strong passwords for PostgreSQL
- [ ] Enable TLS for database connections
- [ ] Set appropriate `DATABASE_POOL_SIZE` based on expected load

### 4. Redis
- [ ] Set `REDIS_PASSWORD` for authentication
- [ ] Enable TLS if Redis is accessed over network

### 5. Debug Mode
- [ ] Set `DEBUG=false` in production
- [ ] Set `ENVIRONMENT=production`

### 6. CORS Configuration
- [ ] Update `CORS_ORIGINS` to only include your frontend domain(s)
- [ ] Consider restricting `CORS_ALLOW_METHODS` and `CORS_ALLOW_HEADERS`

## Environment Variables

```bash
# Required - Generate secure values
JWT_SECRET_KEY=<secure-random-key>
ZHIPU_API_KEY=<your-zhipu-api-key>

# Database - Use secure credentials
DATABASE_URL=postgresql+asyncpg://<user>:<password>@<host>:5432/<database>

# MinIO - Change default credentials
MINIO_ACCESS_KEY=<secure-access-key>
MINIO_SECRET_KEY=<secure-secret-key>
MINIO_SECURE=true

# Redis - Enable authentication
REDIS_URL=redis://:<password>@<host>:6379/0
REDIS_PASSWORD=<redis-password>

# Security
DEBUG=false
ENVIRONMENT=production

# CORS - Restrict to your domains
CORS_ORIGINS=["https://your-domain.com"]
```

## Services

### Qdrant
- [ ] Enable API key authentication (`QDRANT_API_KEY`)
- [ ] Configure appropriate storage

### RabbitMQ
- [ ] Change default `guest/guest` credentials
- [ ] Configure appropriate user permissions

## Monitoring

- [ ] Set up logging aggregation
- [ ] Configure health check endpoints monitoring
- [ ] Set up alerts for critical errors

## Backup

- [ ] Configure PostgreSQL backups
- [ ] Configure Qdrant snapshots
- [ ] Set up MinIO backup strategy
