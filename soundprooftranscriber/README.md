# SoundProof Transcriber API

Production-ready audio transcription service with Whisper and semantic intent detection.

## Features

- Audio transcription via OpenAI's Whisper model
- Semantic intent detection using multilingual embeddings
- Production-ready: structured logging, request tracking, health checks
- Jenkins/Superplane deployment ready: liveness/readiness probes, version endpoint
- Comprehensive input validation and error handling

## Quick Start

### Development

```bash
# Install dependencies
pip install -r requirements.txt

# Configure environment (optional, has sensible defaults)
cp .env.example .env

# Run server
python -m app.main
```

Server runs on `http://localhost:5000`

### Docker

```bash
# Build
docker build -t soundproof-transcriber .

# Run
docker run -p 5000:5000 \
  -e LOG_LEVEL=INFO \
  -e VERSION=1.0.0 \
  soundproof-transcriber
```

## API Endpoints

### Health & Deployment

#### `GET /healthz`
Liveness probe - indicates if service is running.

```bash
curl http://localhost:5000/healthz
# {"status": "ok"}
```

#### `GET /readyz`
Readiness probe - indicates if service is ready to handle requests.

```bash
curl http://localhost:5000/readyz
# {"status": "ready"}
```

Returns `503 Service Unavailable` during model initialization.

#### `GET /version`
Get application version.

```bash
curl http://localhost:5000/version
# {"version": "1.0.0"}
```

### Business Logic

#### `POST /transcribe`
Transcribe audio and extract intent.

**Request:**
```bash
curl -X POST -F "file=@audio.wav" http://localhost:5000/transcribe
```

**Response:**
```json
{
  "transcript": "Transcript text here...",
  "intent": "USER_ASKING_CREDIT",
  "request_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Validation:**
- Supported formats: `.wav`, `.mp3`, `.m4a`, `.ogg`, `.flac`, `.webm`
- Max file size: 50 MB (configurable via `UPLOAD_MAX_MB`)
- Returns `400` for validation errors
- Returns `413` for oversized files

## Configuration

Configure via environment variables or `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `5000` | Server port |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `CORS_ORIGINS` | `http://localhost:3000` | Comma-separated CORS allowed origins |
| `UPLOAD_MAX_MB` | `50` | Maximum upload file size in MB |
| `TEMP_DIR` | `/tmp` | Temporary file storage directory |
| `VERSION` | `1.0.0` | Application version |
| `DEBUG` | `false` | Debug mode (development only) |

## Logging

Logs are structured JSON for easy parsing by monitoring systems.

```json
{
  "timestamp": "2024-03-28T10:15:30.123456Z",
  "level": "INFO",
  "logger": "soundproof",
  "message": "Request completed: POST /transcribe 200",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "method": "POST",
  "path": "/transcribe",
  "status": 200
}
```

Every request includes a unique `X-Request-ID` header for request correlation.

## Testing

### Unit Tests

```bash
# Install test dependencies
pip install pytest pytest-flask

# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_health.py -v

# Run with coverage
pytest tests/ --cov=app
```

### Smoke Test (Post-Deployment)

```bash
# Test against running service
./smoke_test.sh http://localhost:5000 30

# Default (localhost:5000)
./smoke_test.sh
```

The smoke test verifies:
- ✓ `/healthz` responds with 200
- ✓ `/readyz` responds with 200 or 503
- ✓ `/version` returns version info
- ✓ `/` welcome endpoint works
- ✓ Request ID header present
- ✓ `/transcribe` validation works

## Operations & CI/CD

### Jenkins Integration

**Declarative Pipeline Example:**

```groovy
pipeline {
    agent any
    
    stages {
        stage('Build') {
            steps {
                sh 'docker build -t soundproof:${BUILD_NUMBER} .'
            }
        }
        
        stage('Test') {
            steps {
                sh 'docker run --rm soundproof:${BUILD_NUMBER} pytest tests/'
            }
        }
        
        stage('Deploy') {
            steps {
                sh 'docker tag soundproof:${BUILD_NUMBER} soundproof:latest'
                sh 'docker push myregistry.azurecr.io/soundproof:latest'
                sh 'kubectl set image deployment/soundproof soundproof=myregistry.azurecr.io/soundproof:latest'
            }
        }
        
        stage('Smoke Test') {
            steps {
                sh 'sleep 10'  // Wait for rollout
                sh './smoke_test.sh http://soundproof-service:5000 30'
            }
        }
    }
}
```

### Superplane Integration

Configure in your Superplane deployment manifest:

```yaml
containers:
  - name: soundproof
    image: soundproof:latest
    ports:
      - containerPort: 5000
    env:
      - name: LOG_LEVEL
        value: "INFO"
      - name: VERSION
        value: "1.0.0"
    livenessProbe:
      httpGet:
        path: /healthz
        port: 5000
      initialDelaySeconds: 30
      periodSeconds: 10
    readinessProbe:
      httpGet:
        path: /readyz
        port: 5000
      initialDelaySeconds: 40
      periodSeconds: 5
```

### Monitoring & Logging

**Request Tracking:**
- Every response includes `X-Request-ID` header
- Use this ID to correlate logs across services
- Structured JSON logging for easy aggregation

**Health Monitoring:**
- Monitor `/healthz` for liveness (basic connectivity)
- Monitor `/readyz` for readiness (model initialization complete)
- Set up alerts on 503 responses from `/readyz`

### Deployment Checklist

- [ ] Build Docker image: `docker build -t soundproof:VERSION .`
- [ ] Run tests: `pytest tests/`
- [ ] Deploy to cluster
- [ ] Wait 40+ seconds for model initialization
- [ ] Run smoke tests: `./smoke_test.sh http://SERVICE_URL 30`
- [ ] Check logs for errors
- [ ] Verify request IDs appear in responses

## Project Structure

```
soundprooftranscriber/
├── app/
│   ├── __init__.py
│   ├── main.py           # Flask application, endpoints
│   ├── config.py         # Configuration management
│   ├── logging_config.py # Structured logging setup
│   ├── model.py          # Whisper transcription model
│   └── intent.py         # Semantic intent extraction
├── tests/
│   ├── __init__.py
│   ├── conftest.py       # Pytest fixtures
│   ├── test_health.py    # Health/readiness/version tests
│   └── test_transcribe.py # Upload validation tests
├── Dockerfile            # Production container image
├── requirements.txt      # Python dependencies
├── .env.example         # Environment configuration template
├── smoke_test.sh        # Post-deployment verification
└── README.md            # This file
```

## Performance & Tuning

### Gunicorn Workers

Default: 4 workers (tunable in Dockerfile)

For CPU-bound Whisper transcription:
- `workers = 2 * CPU_CORES + 1` is a common heuristic
- But Whisper is memory-heavy; reduce if needed
- Monitor memory usage during load tests

### Timeouts

- Gunicorn worker timeout: 120 seconds (configurable)
- Adjust if transcription takes longer than 2 minutes
- Larger audio files may need more time

### Memory

- Whisper model: ~1 GB (CPU mode)
- Sentence Transformers model: ~500 MB
- Total: ~1.5-2 GB recommended per worker
- For 4 workers: 6-8 GB total

## Troubleshooting

### `/readyz` returns 503

**Cause:** Model initialization not complete.

**Solution:** Wait 40-60 seconds, then retry. Check logs for errors.

### Request ID not appearing

**Solution:** Ensure you're running gunicorn (not flask dev server). Check `Dockerfile` CMD.

### Logs not JSON formatted

**Solution:** Verify `LOG_LEVEL` is set in environment. Check that you're not in DEBUG mode.

### Slow transcription

**Solution:** 
- Check CPU usage (Whisper is CPU-intensive)
- Increase worker timeout in `Dockerfile`
- Consider smaller Whisper model in `app/model.py`

## Development

### Adding New Endpoints

1. Add route to `app/main.py`
2. Use `logger.info()` for important events
3. Include request ID in context
4. Add test to `tests/` directory
5. Update smoke test if critical path

### Updating Configuration

1. Add env variable to `app/config.py`
2. Document in `.env.example`
3. Document in this README

### Release Checklist

- [ ] Update `VERSION` in `.env.example`
- [ ] Run full test suite
- [ ] Update `Dockerfile` comments/args if needed
- [ ] Test with `./smoke_test.sh`
- [ ] Create git tag: `git tag -a v1.0.1 -m "Release 1.0.1"`

## License

[Your License Here]

## Support

For issues or questions:
- Check logs: `docker logs <container_id>`
- Run smoke test: `./smoke_test.sh`
- Review API response `request_id` for tracing
