# TalentWizard

> **Intelligent Candidate Sourcing Platform** - AI-powered recruitment tool that searches multiple platforms, extracts candidate profiles, and generates personalized outreach messages.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Node.js](https://img.shields.io/badge/Node.js-18+-green.svg)](https://nodejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-red.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/AnonArchitect/TalentWizard?style=social)](https://github.com/AnonArchitect/TalentWizard/stargazers)
[![GitHub Forks](https://img.shields.io/github/forks/AnonArchitect/TalentWizard?style=social)](https://github.com/AnonArchitect/TalentWizard/network/members)

## 🎯 Overview

TalentWizard is a comprehensive recruitment automation platform that helps recruiters:

- **Parse Job Descriptions** with AI-powered skill extraction
- **Search Multiple Platforms** (GitHub, Stack Overflow, Kaggle, Google X-Ray)
- **Rank Candidates** using intelligent scoring algorithms
- **Generate Personalized Outreach** with AI-crafted messages
- **Manage Recruitment Pipeline** with shortlisting and tracking

## ✨ Key Features

### 🤖 **AI-Powered Job Analysis**
- Extract skills, requirements, and experience levels from job descriptions
- Classify requirements as "must-have" vs "nice-to-have"
- Auto-detect company, location, and remote work options

### 🔍 **Multi-Platform Candidate Search**
- **GitHub**: Search by skills, location, and repository activity
- **Stack Overflow**: Find developers by expertise and reputation
- **Kaggle**: Discover data scientists and ML engineers
- **Google X-Ray**: Advanced search across professional platforms

### 📊 **Intelligent Candidate Ranking**
- Skill matching algorithms with relevance scoring
- Experience level assessment
- Platform-specific metrics integration
- Customizable ranking criteria

### ✉️ **AI-Generated Outreach**
- Personalized messages using OpenAI GPT models
- Multiple tone options (friendly, formal, casual)
- Company and role-specific customization
- Bulk message generation capabilities

### 📱 **Modern Web Interface**
- Responsive React/Next.js frontend
- Real-time search progress tracking
- Candidate management and shortlisting
- Dashboard with recruitment analytics

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │    Backend      │    │   Database      │
│   (Next.js)     │◄──►│   (FastAPI)     │◄──►│  (Supabase)     │
│                 │    │                 │    │                 │
│ • React 18      │    │ • Python 3.11   │    │ • PostgreSQL    │
│ • TypeScript    │    │ • Async/Await   │    │ • Row Level     │
│ • Tailwind CSS  │    │ • Pydantic      │    │   Security      │
│ • Supabase Auth │    │ • SQLAlchemy    │    │ • Real-time     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │  External APIs  │
                    │                 │
                    │ • OpenAI GPT    │
                    │ • GitHub API    │
                    │ • Google CSE    │
                    │ • Web Scraping  │
                    └─────────────────┘
```

## 🚀 Quick Start

### 1. **Automated Setup** (Recommended)
```bash
git clone https://github.com/AnonArchitect/TalentWizard.git
cd TalentWizard
./setup.sh
```

### 2. **Configure Environment**
```bash
# Copy template files and add your API keys
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local

# Edit the files with your actual credentials
# See ENV_SETUP_GUIDE.md for detailed instructions
```

### 3. **Start Applications**
```bash
# Terminal 1 - Backend
./start-backend.sh

# Terminal 2 - Frontend  
./start-frontend.sh
```

### 4. **Access Application**
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000/api/docs

## 📋 Prerequisites

### Required Services
- [Supabase Account](https://supabase.com) (Database & Auth)
- [OpenAI API Key](https://platform.openai.com) (AI Messages)
- [GitHub Token](https://github.com/settings/tokens) (Candidate Search)
- [Google CSE API](https://console.cloud.google.com) (Stack Overflow Search)

### Development Environment
- **Python 3.11+**
- **Node.js 18+**
- **Git**

## 📁 Project Structure

```
TalentWizard/
├── backend/                    # Python FastAPI backend
│   ├── app/
│   │   ├── main.py            # FastAPI application
│   │   ├── config.py          # Configuration management
│   │   ├── db/                # Database models & schemas
│   │   ├── services/          # Business logic
│   │   │   ├── nlp_parser.py  # Job description parsing
│   │   │   ├── sourcing/      # Platform search modules
│   │   │   ├── ranking.py     # Candidate ranking
│   │   │   └── messaging.py   # AI message generation
│   │   └── routers/           # API endpoints
│   ├── requirements.txt       # Python dependencies
│   └── README.md             # Backend documentation
├── frontend/                  # Next.js React frontend
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── pages/            # Next.js pages
│   │   ├── lib/              # API client & utilities
│   │   ├── hooks/            # Custom React hooks
│   │   └── types/            # TypeScript definitions
│   ├── package.json          # Node.js dependencies
│   └── README.md            # Frontend documentation
├── database_schema.sql       # Database setup script
├── setup.sh                 # Automated setup script
├── COMPLETE_SETUP_GUIDE.md  # Detailed setup instructions
└── README.md                # This file
```

## 🔧 Configuration

### Backend Configuration (`backend/.env`)
```bash
# Database
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your-service-role-key

# API Keys
OPENAI_API_KEY=sk-your-openai-key
GITHUB_TOKEN=ghp_your-github-token
GOOGLE_API_KEY=your-google-api-key
GOOGLE_CSE_ID=your-search-engine-id

# Settings
LOG_LEVEL=INFO
ENVIRONMENT=development
```

### Frontend Configuration (`frontend/.env.local`)
```bash
# Supabase
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key

# Backend API
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 🎮 Usage Examples

### 1. **Parse Job Description**
```python
# API call
POST /api/v1/parse_jd/
{
  "job_description": "Senior Python Developer with 5+ years experience...",
  "company_override": "TechCorp Inc",
  "location_override": "San Francisco, CA"
}

# Response
{
  "job_id": "uuid",
  "title": "Senior Python Developer",
  "skills": ["Python", "FastAPI", "PostgreSQL"],
  "must_have": ["Python", "5+ years experience"],
  "nice_to_have": ["Docker", "AWS"],
  "confidence_score": 0.89
}
```

### 2. **Search Candidates**
```python
# API call
POST /api/v1/jobs/{job_id}/candidates
{
  "skills": ["Python", "FastAPI"],
  "location": "San Francisco",
  "max_results": 50,
  "platforms": ["github", "stackoverflow"]
}

# Response
{
  "candidates": [
    {
      "name": "John Doe",
      "score": 85,
      "skill_matches": ["Python", "FastAPI"],
      "sources": ["github"],
      "source_urls": {"github": "https://github.com/johndoe"}
    }
  ],
  "total_found": 42
}
```

### 3. **Generate Outreach Message**
```python
# API call
POST /api/v1/jobs/{job_id}/candidates/{candidate_id}/outreach
{
  "tone": "friendly",
  "include_company_info": true,
  "personalization_level": "high"
}

# Response
{
  "content": "Hi John! I came across your impressive Python work on GitHub...",
  "subject": "Exciting Python Opportunity at TechCorp",
  "confidence_score": 0.92
}
```

## 🧪 Testing

### Backend Tests
```bash
cd backend
source venv/bin/activate
pytest tests/ -v --cov=app
```

### Frontend Tests
```bash
cd frontend
npm test
npm run test:coverage
```

### Integration Tests
```bash
# Start both services
./start-backend.sh &
./start-frontend.sh &

# Run end-to-end tests
npm run test:e2e
```

## 🚀 Deployment

### Production Environment
```bash
# Set production environment variables
export ENVIRONMENT=production
export LOG_LEVEL=WARNING

# Build and deploy
docker-compose -f docker-compose.prod.yml up -d
```

### Deployment Options
- **Vercel** (Frontend) + **Railway** (Backend)
- **AWS ECS** with Docker containers
- **Google Cloud Run** serverless deployment
- **Traditional VPS** with nginx reverse proxy

## 📊 Performance

### Backend Performance
- **Response Time**: < 200ms for API calls
- **Concurrent Users**: 100+ with async processing
- **Search Speed**: 10-50 candidates per platform in 5-15 seconds
- **Message Generation**: 1-3 seconds per message

### Frontend Performance
- **Lighthouse Score**: 90+ across all metrics
- **First Contentful Paint**: < 1.5s
- **Time to Interactive**: < 3s
- **Bundle Size**: < 500KB (gzipped)

## 🔒 Security

### Authentication & Authorization
- **Supabase Auth** with JWT tokens
- **Row Level Security** for data isolation
- **OAuth Integration** (Google, GitHub)
- **Role-based Access Control**

### API Security
- **Rate Limiting** on all endpoints
- **Input Validation** with Pydantic
- **CORS Configuration** for production
- **Secure Headers** and HTTPS enforcement

### Data Protection
- **Environment Variables** for all secrets
- **Database Encryption** at rest and in transit
- **API Key Rotation** support
- **Audit Logging** for sensitive operations

## 🤝 Contributing

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Commit changes**: `git commit -m 'Add amazing feature'`
4. **Push to branch**: `git push origin feature/amazing-feature`
5. **Open a Pull Request**

### Development Guidelines
- Follow **Python PEP 8** and **TypeScript ESLint** rules
- Write **comprehensive tests** for new features
- Update **documentation** for API changes
- Use **conventional commits** for commit messages

## 📈 Roadmap

### Phase 1 (Current) - MVP
- ✅ Job description parsing
- ✅ Multi-platform candidate search
- ✅ AI-powered message generation
- ✅ Web interface and authentication

### Phase 2 - Enhanced Features
- [ ] Advanced candidate filtering
- [ ] Bulk operations and workflows
- [ ] Email integration and tracking
- [ ] Advanced analytics dashboard

### Phase 3 - Enterprise Features
- [ ] Team collaboration tools
- [ ] Custom AI model fine-tuning
- [ ] API rate optimization
- [ ] Advanced reporting and insights

### Phase 4 - Scale & Integrations
- [ ] ATS integrations (Greenhouse, Lever)
- [ ] LinkedIn integration
- [ ] Mobile application
- [ ] Enterprise SSO support

## 📄 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

## 🙋‍♂️ Support

### Documentation
- [Complete Setup Guide](COMPLETE_SETUP_GUIDE.md)
- [Environment Setup Guide](ENV_SETUP_GUIDE.md)
- [Backend Documentation](backend/README.md)
- [Frontend Documentation](frontend/README.md)
- [API Documentation](http://localhost:8000/api/docs)

### Getting Help
- **Issues**: [GitHub Issues](https://github.com/AnonArchitect/TalentWizard/issues)
- **Discussions**: [GitHub Discussions](https://github.com/AnonArchitect/TalentWizard/discussions)

---

**🚀 TalentWizard** - *Revolutionizing recruitment through artificial intelligence and automation.*

Built with ❤️ by [AnonArchitect](https://github.com/AnonArchitect)