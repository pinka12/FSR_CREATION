# ReportSaarthi - Runbook (Local + AWS)

## Local Run (Dev)

### 1) Environment
Create `.env` in repo root:

```
OPENAI_API_KEY=...
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DATABASE=insurance_claims
JWT_SECRET=change-me

# Cloudinary (optional for direct upload)
CLOUDINARY_CLOUD_NAME=...
CLOUDINARY_API_KEY=...
CLOUDINARY_API_SECRET=...

# Razorpay
RAZORPAY_KEY_ID=...
RAZORPAY_KEY_SECRET=...
RAZORPAY_WEBHOOK_SECRET=...

# Redis / rate limiting
REDIS_URL=redis://localhost:6379/0
RATE_LIMIT_PER_MINUTE=60
MAX_UPLOAD_MB=20

# Celery retries
CELERY_MAX_RETRIES=3
```

### 2) Start Redis
```
redis-server
```

### 3) Start API
```
cd backend
python -m uvicorn app.main:app --reload
```

### 4) Start Celery Worker
```
cd backend
celery -A app.worker worker --loglevel=info
```

### 5) Frontend
```
cd frontend
npm install
npm run dev
```

---

## Production (AWS)

### Recommended Architecture
- **API Layer**: ECS/Fargate or EC2 Auto Scaling group
- **Workers**: separate ECS service for Celery workers
- **Redis**: ElastiCache Redis
- **MongoDB**: Atlas or self-managed
- **Storage**: Cloudinary now, S3 later (presigned URLs)

### Gunicorn (API)
Use multiple workers per CPU:
```
cd backend
gunicorn -c gunicorn_conf.py app.main:app
```

### Celery Workers (horizontal scaling)
Run multiple replicas:
```
cd backend
celery -A app.worker worker --loglevel=info --concurrency=8
```
Scale replicas in ECS/ASG based on queue length.

### Autoscaling Guidance
- API: scale on CPU > 60% or latency > 300ms
- Workers: scale on queue depth (Redis list length)
- Redis: enable cluster if high throughput

### Load Balancer
- AWS ALB in front of API
- Enable sticky sessions **not required** (JWT stateless)

### Cloudinary ? S3 migration
- Replace `/cloudinary/signature` with `/s3/presign`
- Store `s3_key`, `bucket`, and `url`
- OCR uses URLs only — no logic change needed

---

## Monitoring & Resilience
- Jobs stored in `jobs` collection
- Dead-letter jobs stored in `dead_letter_jobs`
- Rate limit uses Redis (per-user, per-minute)
- Retries use exponential backoff (Celery)