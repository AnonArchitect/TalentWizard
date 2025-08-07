# AI Sourcer MVP v0.1 - Backend API

A comprehensive AI-powered candidate sourcing and outreach platform built with FastAPI, PostgreSQL, and modern AI technologies.

## 🚀 Features

- **Job Description Parsing**: Extract skills and requirements using advanced NLP (spaCy)
- **Multi-Platform Sourcing**: Search candidates across GitHub, Stack Overflow, Kaggle, and web (X-Ray)
- **Intelligent Ranking**: Sophisticated algorithms to score and rank candidates
- **AI-Powered Outreach**: Generate personalized recruitment messages using OpenAI GPT
- **Authentication**: Secure JWT-based authentication via Supabase
- **Real-time Logging**: Structured JSON logging with loguru
- **Async Operations**: High-performance async/await architecture

## 🏗️ Architecture

```
backend/
├── app/
│   ├── main.py              # FastAPI application bootstrap
│   ├── config.py            # Environment configuration
│   ├── logging.py           # Structured logging setup
│   ├── db/
│   │   ├── database.py      # Database connection & session management
│   │   ├── models.py        # SQLAlchemy ORM models
│   │   └── schemas.py       # Pydantic request/response schemas
│   ├── services/
│   │   ├── nlp_parser.py    # Job description parsing with spaCy
│   │   ├── ranking.py       # Candidate ranking algorithms
│   │   ├── messaging.py     # AI message generation
│   │   └── sourcing/
│   │       ├── github_search.py      # GitHub candidate sourcing
│   │       ├── stackoverflow_search.py # Stack Overflow sourcing
│   │       ├── kaggle_search.py      # Kaggle sourcing
│   │       └── xray_search.py        # Google X-Ray search
│   └── routers/
│       ├── auth_dep.py      # Authentication dependencies
│       ├── parse_jd.py      # Job description endpoints
│       ├── candidates.py    # Candidate search endpoints
│       └── outreach.py      # Message generation endpoints
├── tests/                   # Test suite
├── requirements.txt         # Python dependencies
└── .env.example            # Environment configuration template
```

## 📋 Prerequisites

- **Python 3.11+**
- **PostgreSQL** (via Supabase)
- **API Keys** for external services:
  - GitHub Personal Access Token
  - Google Custom Search API
  - OpenAI API Key
  - Supabase Project Credentials

## 🛠️ Installation

1. **Clone and Setup**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Install spaCy Model**
   ```bash
   python -m spacy download en_core_web_sm
   ```

3. **Environment Configuration**
   ```bash
   cp .env.example .env
   # Edit .env with your actual API keys and database credentials
   ```

4. **Database Setup**
   ```bash
   # Tables are created automatically on startup
   # Ensure your Supabase PostgreSQL database is accessible
   ```

## 🚀 Running the Application

### Development Mode
```bash
python -m app.main
# or
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production Mode
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at:
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 🔧 Configuration

Key environment variables (see `.env.example` for complete list):

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | PostgreSQL connection string | ✅ |
| `SUPABASE_URL` | Supabase project URL | ✅ |
| `SUPABASE_SERVICE_KEY` | Supabase service role key | ✅ |
| `GITHUB_TOKEN` | GitHub personal access token | ✅ |
| `GOOGLE_API_KEY` | Google API key for Custom Search | ✅ |
| `GOOGLE_CSE_ID` | Google Custom Search Engine ID | ✅ |
| `OPENAI_API_KEY` | OpenAI API key | ✅ |
| `DEBUG` | Enable debug mode | ❌ |
| `LOG_LEVEL` | Logging level (DEBUG/INFO/WARNING/ERROR) | ❌ |

## 📚 API Usage Examples

### 1. Parse Job Description
```bash
curl -X POST "http://localhost:8000/api/v1/parse_jd/" \
  -H "Authorization: Bearer YOUR_SUPABASE_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "job_description": "We are looking for a Senior Python Developer with experience in FastAPI, PostgreSQL, and AWS. Must have 5+ years of experience in backend development.",
    "company_override": "TechCorp Inc"
  }'
```

### 2. Search for Candidates
```bash
curl -X POST "http://localhost:8000/api/v1/jobs/{job_id}/candidates" \
  -H "Authorization: Bearer YOUR_SUPABASE_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "skills": ["python", "fastapi", "postgresql"],
    "location": "San Francisco",
    "max_results": 50,
    "platforms": ["github", "stackoverflow", "kaggle", "xray"],
    "min_score": 10.0,
    "exclude_contacted": true
  }'
```

### 3. Generate Outreach Message
```bash
curl -X POST "http://localhost:8000/api/v1/jobs/{job_id}/candidates/{candidate_id}/outreach" \
  -H "Authorization: Bearer YOUR_SUPABASE_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "tone": "friendly",
    "extra_notes": "Mention our remote-first culture and competitive equity package",
    "personalization_level": "high",
    "include_company_info": true,
    "include_role_details": true,
    "include_skill_matches": true
  }'
```

### 4. Health Check
```bash
curl "http://localhost:8000/health"
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_nlp_parser.py -v
```

## 🔍 API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📊 Monitoring & Logging

The application uses structured JSON logging with loguru:

```json
{
  "timestamp": "2024-01-15T10:30:45.123Z",
  "level": "INFO",
  "message": "app/services/github_search.py: GitHub search completed",
  "module": "app.services.github_search",
  "function": "search_github",
  "line": 245,
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "candidates_found": 25,
  "search_duration": 2.34
}
```

## 🚦 Rate Limits

The application respects external API rate limits:

- **GitHub API**: 5,000 requests/hour (authenticated)
- **Google Custom Search**: 100 queries/day (free tier)
- **OpenAI API**: 60 requests/minute (varies by plan)
- **Stack Overflow**: Respectful scraping with delays

## 🔒 Security

- **JWT Authentication**: All endpoints require valid Supabase JWT tokens
- **Input Validation**: Comprehensive request validation with Pydantic
- **SQL Injection Prevention**: SQLAlchemy ORM with parameterized queries
- **Rate Limiting**: Built-in protection against API abuse
- **CORS Configuration**: Properly configured for frontend integration

## 🐛 Troubleshooting

### Common Issues

1. **spaCy Model Not Found**
   ```bash
   python -m spacy download en_core_web_sm
   ```

2. **Database Connection Failed**
   - Verify `DATABASE_URL` format: `postgresql+asyncpg://user:pass@host:port/db`
   - Check Supabase database is accessible
   - Ensure connection pooling is enabled

3. **External API Errors**
   - Verify API keys are valid and not expired
   - Check rate limits haven't been exceeded
   - Ensure network connectivity to external services

4. **Authentication Errors**
   - Verify Supabase JWT token is valid
   - Check token hasn't expired
   - Ensure `SUPABASE_SERVICE_KEY` is correct

### Debug Mode

Enable debug mode for detailed error information:
```bash
export DEBUG=true
export LOG_LEVEL=DEBUG
```

## 🤝 Development

### Code Style
- **Black** for code formatting
- **isort** for import sorting
- **flake8** for linting
- **mypy** for type checking

### Pre-commit Setup
```bash
pip install pre-commit
pre-commit install
```

## 📈 Performance

### Optimization Features
- **Async/Await**: Non-blocking I/O operations
- **Connection Pooling**: Efficient database connections
- **Concurrent Searches**: Parallel platform searches
- **Caching**: Strategic caching of NLP models and results
- **Rate Limiting**: Intelligent request throttling

### Scaling Considerations
- Horizontal scaling with multiple workers
- Redis for distributed caching
- Message queue for background tasks
- Load balancer for high availability

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

For issues and questions:
- Create an issue in the repository
- Check the troubleshooting section
- Review API documentation at `/docs`

---

**AI Sourcer MVP v0.1** - Intelligent Candidate Sourcing Platform