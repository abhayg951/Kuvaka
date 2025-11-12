# AI Notes & Translation Microservice

A scalable Django-based backend microservice that allows users to upload text-based notes, automatically translate them into multiple languages, and manage translations with comprehensive analytics.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Django](https://img.shields.io/badge/Django-4.2-green)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)
![Redis](https://img.shields.io/badge/Redis-7-red)
![Docker](https://img.shields.io/badge/Docker-Enabled-blue)

## 🚀 Features

- ✅ **CRUD Operations** for notes with title, text, and language
- ✅ **Automatic Translation** to multiple languages (10+ languages supported)
- ✅ **Redis Caching** for improved performance on repeated translations
- ✅ **Celery Background Tasks** for asynchronous translation processing
- ✅ **JWT Authentication** for secure API access
- ✅ **Analytics Endpoint** with comprehensive statistics
- ✅ **RESTful API** with Django REST Framework
- ✅ **PostgreSQL Database** for reliable data storage
- ✅ **Docker & Docker Compose** for containerization
- ✅ **Prometheus Metrics** for monitoring

## 📋 Table of Contents

- [Tech Stack](#-tech-stack)
- [Architecture](#-architecture)
- [Setup Instructions](#-setup-instructions)
- [API Documentation](#-api-documentation)
- [Docker Deployment](#-docker-deployment)
- [AWS Deployment](#-aws-deployment)
- [Testing](#-testing)
- [Design Decisions](#-design-decisions)
- [Future Enhancements](#-future-enhancements)

## 🛠️ Tech Stack

### Backend
- **Python 3.11+**
- **Django 4.2** - Web framework
- **Django REST Framework** - REST API
- **PostgreSQL 15** - Primary database
- **Redis 7** - Caching and message broker

### Async Processing
- **Celery** - Distributed task queue
- **Celery Beat** - Periodic task scheduler

### Authentication
- **JWT (djangorestframework-simplejwt)** - Token-based authentication

### Translation
- **deep-translator** - Translation service (Google Translate backend)

### DevOps
- **Docker & Docker Compose** - Containerization
- **Gunicorn** - WSGI server
- **Prometheus** - Monitoring (optional)

## 🏗️ Architecture

### High-Level Design (HLD)

```
┌─────────────┐
│   Client    │
│ (Postman/   │
│  Frontend)  │
└──────┬──────┘
       │ HTTPS
       │
┌──────▼────────────────────────────────┐
│     AWS Load Balancer (ALB)           │
└──────┬────────────────────────────────┘
       │
┌──────▼────────────────────────────────┐
│   Django REST API (Gunicorn)          │
│   - JWT Authentication                │
│   - Notes CRUD                        │
│   - Translation Endpoint              │
│   - Analytics                         │
└─┬────────┬──────────┬─────────────────┘
  │        │          │
  │        │          │
┌─▼──────┐ │          │
│ Redis  │ │          │
│ Cache  │ │          │
└────────┘ │          │
           │          │
    ┌──────▼─────┐ ┌──▼──────────┐
    │ PostgreSQL │ │   Celery    │
    │  Database  │ │   Workers   │
    └────────────┘ └─────────────┘
```

### Low-Level Design (LLD)

#### Database Schema

**Note Model**
```
┌─────────────────┐
│      Note       │
├─────────────────┤
│ id (PK)         │
│ user_id (FK)    │
│ title           │
│ text            │
│ language        │
│ created_at      │
│ updated_at      │
└─────────────────┘
```

**Translation Model**
```
┌─────────────────┐
│   Translation   │
├─────────────────┤
│ id (PK)         │
│ note_id (FK)    │
│ translated_text │
│ target_language │
│ translated_at   │
│ method          │
└─────────────────┘
```

#### API Flow - Translation

```
1. Client Request → POST /api/notes/1/translate/
2. JWT Validation
3. Check Redis Cache (key: translation:en:hi:hash)
   ├─ Cache Hit → Return cached translation
   └─ Cache Miss ↓
4. Check Database for existing translation
   ├─ Found → Return from DB
   └─ Not Found ↓
5. If async=True → Queue Celery Task
   └─ Return 202 Accepted
6. If async=False ↓
7. Call Translation Service (deep-translator)
8. Save to Database
9. Cache Result in Redis (TTL: 1 hour)
10. Return Response
```

## 🚀 Setup Instructions

### Prerequisites

- Python 3.11+
- PostgreSQL 15 (or Docker)
- Redis 7 (or Docker)
- Docker & Docker Compose (for containerized deployment)

### Local Setup (Without Docker)

1. **Clone the repository**
```bash
git clone <repository-url>
cd Kunaka
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Setup environment variables**
```bash
cp .env.example .env
# Edit .env with your configurations
```

5. **Run migrations**
```bash
python manage.py migrate
```

6. **Create superuser**
```bash
python manage.py createsuperuser
```

7. **Run Redis and PostgreSQL**
```bash
# Install and start PostgreSQL and Redis on your system
# Or use Docker:
docker run -d -p 6379:6379 redis:7-alpine
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=kunaka_password postgres:15-alpine
```

8. **Start Celery worker** (in separate terminal)
```bash
celery -A core worker --loglevel=info
```

9. **Start Django server**
```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000/`

## 🐳 Docker Deployment

### Development Environment

```bash
# Start all services
docker-compose -f docker-compose.dev.yml up --build

# The API will be available at http://localhost:8000/
```

### Production Environment

```bash
# Start all services
docker-compose up --build -d

# Check logs
docker-compose logs -f

# Stop all services
docker-compose down
```

### Services Running

- **Django Web**: http://localhost:8000
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379
- **Celery Worker**: Background service
- **Celery Beat**: Background scheduler

## 📚 API Documentation

### Authentication

All endpoints require JWT authentication except token generation.

#### Get Access Token
```bash
POST /api/token/
Content-Type: application/json

{
  "username": "your_username",
  "password": "your_password"
}

Response:
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

#### Refresh Token
```bash
POST /api/token/refresh/
Content-Type: application/json

{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Notes Endpoints

#### Create Note
```bash
POST /api/notes/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "title": "My First Note",
  "text": "Hello, this is a sample note.",
  "language": "en"
}

Response: 201 Created
{
  "id": 1,
  "user": {...},
  "title": "My First Note",
  "text": "Hello, this is a sample note.",
  "language": "en",
  "created_at": "2025-11-12T10:30:00Z",
  "updated_at": "2025-11-12T10:30:00Z",
  "translations": [],
  "translation_count": 0
}
```

#### List All Notes
```bash
GET /api/notes/
Authorization: Bearer <access_token>

Response: 200 OK
{
  "count": 10,
  "next": null,
  "previous": null,
  "results": [...]
}
```

#### Get Single Note
```bash
GET /api/notes/1/
Authorization: Bearer <access_token>

Response: 200 OK
```

#### Update Note
```bash
PUT /api/notes/1/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "title": "Updated Title",
  "text": "Updated text",
  "language": "en"
}
```

#### Delete Note
```bash
DELETE /api/notes/1/
Authorization: Bearer <access_token>

Response: 204 No Content
```

### Translation Endpoints

#### Translate Note (Synchronous)
```bash
POST /api/notes/1/translate/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "target_language": "hi",
  "async_processing": false
}

Response: 201 Created
{
  "note_id": 1,
  "original_text": "Hello, this is a sample note.",
  "original_language": "en",
  "translated_text": "नमस्ते, यह एक नमूना नोट है।",
  "target_language": "hi",
  "translation_id": 1,
  "cached": false,
  "processing_async": false
}
```

#### Translate Note (Asynchronous)
```bash
POST /api/notes/1/translate/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "target_language": "hi",
  "async_processing": true
}

Response: 202 Accepted
{
  "message": "Translation queued for processing",
  "task_id": "abc123-def456",
  "note_id": 1,
  "processing_async": true
}
```

#### Get Note Translations
```bash
GET /api/notes/1/translations/
Authorization: Bearer <access_token>

Response: 200 OK
[
  {
    "id": 1,
    "note": 1,
    "translated_text": "नमस्ते, यह एक नमूना नोट है।",
    "target_language": "hi",
    "translated_at": "2025-11-12T10:35:00Z",
    "translation_method": "deep-translator"
  }
]
```

### Analytics Endpoints

#### Get User Statistics
```bash
GET /api/stats/
Authorization: Bearer <access_token>

Response: 200 OK
{
  "total_notes": 15,
  "total_translations": 30,
  "notes_by_language": [
    {"language": "en", "count": 10},
    {"language": "hi", "count": 5}
  ],
  "translations_by_language": [
    {"target_language": "hi", "count": 15},
    {"target_language": "es", "count": 10},
    {"target_language": "fr", "count": 5}
  ],
  "most_translated_notes": [
    {"id": 1, "title": "My Note", "translation_count": 5}
  ],
  "cached": false
}
```

#### Get Global Statistics (Admin Only)
```bash
GET /api/stats/global/
Authorization: Bearer <admin_access_token>

Response: 200 OK
{
  "total_notes": 150,
  "total_translations": 450,
  "total_users": 10,
  "average_translations_per_note": 3.0
}
```

### Supported Languages

- `en` - English
- `hi` - Hindi
- `es` - Spanish
- `fr` - French
- `de` - German
- `zh` - Chinese
- `ar` - Arabic
- `ja` - Japanese
- `pt` - Portuguese
- `ru` - Russian

## ☁️ AWS Deployment

### EC2 Deployment

1. **Launch EC2 Instance**
   - Amazon Linux 2 or Ubuntu 20.04+
   - t2.medium or larger
   - Open ports: 22, 80, 443, 8000

2. **Install Docker**
```bash
sudo yum update -y
sudo yum install docker -y
sudo service docker start
sudo usermod -a -G docker ec2-user
```

3. **Install Docker Compose**
```bash
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

4. **Deploy Application**
```bash
git clone <repository-url>
cd Kunaka
docker-compose up -d
```

5. **Setup Nginx Reverse Proxy** (Optional)
```bash
sudo yum install nginx -y
# Configure nginx to proxy to localhost:8000
```

## 🧪 Testing

### Run Tests
```bash
python manage.py test
```

### API Testing with cURL

**Create User and Get Token:**
```bash
# Create superuser first via manage.py createsuperuser

# Get token
curl -X POST http://localhost:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# Export token
export TOKEN="<access_token>"
```

**Create Note:**
```bash
curl -X POST http://localhost:8000/api/notes/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test Note","text":"This is a test","language":"en"}'
```

**Translate Note:**
```bash
curl -X POST http://localhost:8000/api/notes/1/translate/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"target_language":"hi","async_processing":false}'
```

**Get Stats:**
```bash
curl -X GET http://localhost:8000/api/stats/ \
  -H "Authorization: Bearer $TOKEN"
```

## 🎯 Design Decisions

### Why PostgreSQL?
- **ACID Compliance**: Ensures data integrity for notes and translations
- **Relational Data**: Natural fit for user-note-translation relationships
- **Scalability**: Proven track record with large datasets
- **JSON Support**: Flexible for future schema changes
- **AWS RDS**: Easy managed service on AWS

### Why Redis?
- **Fast In-Memory Cache**: Dramatically reduces translation API calls
- **Simple Key-Value Store**: Perfect for caching translations
- **Celery Broker**: Dual purpose as message broker
- **TTL Support**: Automatic cache expiration

### Why Celery?
- **Asynchronous Processing**: Non-blocking translation for better UX
- **Scalability**: Can add more workers as load increases
- **Reliability**: Automatic retry and error handling
- **Task Scheduling**: Support for periodic tasks (Celery Beat)

### Caching Strategy
- **Cache Key**: `translation:<source_lang>:<target_lang>:<text_hash>`
- **TTL**: 1 hour (3600 seconds)
- **Cache Hit**: Return immediately from Redis
- **Cache Miss**: Translate → Save to DB → Cache in Redis
- **Invalidation**: Automatic via TTL

### Translation Service Choice
- **deep-translator**: Free, open-source, no API key required
- **Google Translate Backend**: High-quality translations
- **Easy to Replace**: Service layer abstraction allows swapping providers

### Authentication
- **JWT**: Stateless, scalable, mobile-friendly
- **Short Access Token**: 1 hour expiry for security
- **Refresh Token**: 1 day expiry for convenience

## 🔄 CI/CD Pipeline

See `.github/workflows/ci-cd.yml` for GitHub Actions configuration.

**Pipeline Stages:**
1. Lint & Code Quality Check
2. Run Tests
3. Build Docker Image
4. Push to Container Registry

## 📊 Monitoring

### Prometheus Metrics

Access metrics at: `http://localhost:8000/metrics`

**Key Metrics:**
- Request count and latency
- Database query performance
- Cache hit/miss ratio
- Celery task duration

### CloudWatch (AWS)

- Container insights for EKS
- RDS performance metrics
- ElastiCache Redis metrics
- Application logs

## 🔒 Security Considerations

- ✅ JWT authentication with token expiry
- ✅ Environment variables for secrets
- ✅ Database password encryption
- ✅ CORS configuration
- ✅ SQL injection protection (Django ORM)
- ✅ XSS protection (Django middleware)

## 🚀 Future Enhancements

- [ ] GraphQL endpoint for flexible queries
- [ ] WebSocket support for real-time translation updates
- [ ] File upload support (.txt, .docx, .pdf)
- [ ] OCR integration for image-based text
- [ ] Multi-tenancy support
- [ ] Rate limiting and throttling
- [ ] Advanced analytics dashboard
- [ ] Export notes as PDF
- [ ] Collaboration features (shared notes)
- [ ] AI-powered translation quality scoring

## 📝 Known Limitations

- Translation quality depends on Google Translate backend
- No support for very long texts (>5000 characters)
- Limited to 10 languages currently
- No real-time collaborative editing
- Cache doesn't sync across multiple Redis instances

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Write tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 👨‍💻 Author

Developed for SDE 2 Backend Dev (Python & Django) Assignment

---

**Built with ❤️ using Django, PostgreSQL, Redis, and Celery**
