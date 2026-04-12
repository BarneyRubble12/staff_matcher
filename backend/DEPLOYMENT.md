# Deployment Guide

This guide covers deploying the Staffing Matcher API to production.

## Prerequisites

- Python 3.12+
- `uv` package manager
- Anthropic API key (for semantic scoring)
- Access to data sources (CRM, Engage, Workday)

## Environment Setup

### 1. Install Dependencies

```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone repository
git clone <repository-url>
cd staffing_matcher/backend

# Install dependencies
uv sync
```

### 2. Configure Environment Variables

Create a `.env` file:

```bash
# Required for semantic scoring
ANTHROPIC_API_KEY=your-api-key-here

# Optional: Override default config path
CONFIG_PATH=/path/to/config/settings.yaml
```

### 3. Configure Data Sources

Edit `config/settings.yaml`:

```yaml
data_sources:
  crm_file: "/path/to/production/crm_opportunities.json"
  engage_file: "/path/to/production/engage_consultant_profiles.json"
  workday_file: "/path/to/production/workday_hr_records.json"
```

## Production Deployment

### Option 1: Docker (Recommended)

Create `Dockerfile`:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install uv
RUN pip install uv

# Copy project files
COPY . .

# Install dependencies
RUN uv sync --no-dev

# Expose port
EXPOSE 8000

# Run application
CMD ["uv", "run", "uvicorn", "staffing_matcher.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:

```bash
docker build -t staffing-matcher .
docker run -p 8000:8000 -e ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY staffing-matcher
```

### Option 2: Systemd Service

Create `/etc/systemd/system/staffing-matcher.service`:

```ini
[Unit]
Description=Staffing Matcher API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/staffing_matcher
Environment="ANTHROPIC_API_KEY=your-key"
ExecStart=/usr/local/bin/uv run uvicorn staffing_matcher.api.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable staffing-matcher
sudo systemctl start staffing-matcher
sudo systemctl status staffing-matcher
```

### Option 3: Gunicorn + Nginx

Install Gunicorn:

```bash
uv add gunicorn
```

Run with Gunicorn:

```bash
uv run gunicorn staffing_matcher.api.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000
```

Configure Nginx as reverse proxy:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Monitoring

### Health Checks

The API provides a health endpoint:

```bash
curl http://localhost:8000/health
```

### Logging

Configure logging in production:

```python
# In api/main.py
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("/var/log/staffing-matcher/app.log"),
        logging.StreamHandler()
    ]
)
```

### Metrics

Consider adding:
- Prometheus metrics for API performance
- Request/response logging
- Error rate monitoring
- LLM API usage tracking

## Security

### API Key Management

- **Never commit API keys** to version control
- Use environment variables or secret management systems
- Rotate keys regularly

### CORS Configuration

Update `api/main.py` for production:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-frontend-domain.com"],  # Restrict origins
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

### Rate Limiting

Consider adding rate limiting middleware:

```bash
uv add slowapi
```

## Scaling

### Horizontal Scaling

- Deploy multiple instances behind a load balancer
- Use Redis for shared caching if needed
- Consider async processing for batch operations

### Database Integration

For production, replace JSON files with database connectors:

1. Implement new `DataSourceConnector` for your database
2. Update `api/dependencies.py` to use database connectors
3. Add connection pooling and retry logic

### LLM Optimization

- Implement caching for semantic scores
- Use batch processing for multiple consultants
- Consider fine-tuned models for faster inference

## Troubleshooting

### Common Issues

**Issue:** LLM scoring fails
- Check `ANTHROPIC_API_KEY` is set
- Verify API quota/limits
- System falls back to deterministic scoring

**Issue:** High latency
- Enable caching for repeated queries
- Reduce `max_results` parameter
- Use async processing for batch operations

**Issue:** Memory usage
- Limit concurrent requests
- Implement pagination for large result sets
- Monitor LangGraph state size

## Backup and Recovery

### Data Backup

```bash
# Backup configuration
cp config/settings.yaml config/settings.yaml.backup

# Backup data sources
tar -czf data-backup-$(date +%Y%m%d).tar.gz data/
```

### Disaster Recovery

1. Keep configuration in version control
2. Document data source locations
3. Test restore procedures regularly
4. Maintain API key backup in secure location
