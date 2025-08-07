# AI Sourcer MVP - Complete Setup Guide

## 🚀 Quick Start Overview

To get the AI Sourcer application running, you need to set up:

1. **Database** - Supabase PostgreSQL database
2. **Environment Variables** - API keys and configuration
3. **Dependencies** - Python and Node.js packages
4. **Services** - External API accounts (OpenAI, GitHub, Google)
5. **Database Schema** - Create tables and relationships

## 📋 Prerequisites Checklist

### Required Accounts & Services
- [ ] **Supabase Account** (free tier available)
- [ ] **OpenAI API Key** (for AI message generation)
- [ ] **GitHub Personal Access Token** (for candidate search)
- [ ] **Google Custom Search API** (for Stack Overflow search)
- [ ] **Python 3.11+** installed locally
- [ ] **Node.js 18+** installed locally

### Development Environment
- [ ] **Git** for version control
- [ ] **VS Code** or preferred editor
- [ ] **Terminal/Command Line** access
- [ ] **Docker** (optional, for containerized deployment)

## 🗄️ Database Setup (Supabase)

### 1. Create Supabase Project
1. Go to [supabase.com](https://supabase.com) and sign up/sign in
2. Click "New Project"
3. Choose organization and enter project details:
   - **Name**: `ai-sourcer-mvp`
   - **Database Password**: Generate a strong password
   - **Region**: Choose closest to your location
4. Wait for project creation (2-3 minutes)

### 2. Get Supabase Credentials
From your Supabase dashboard:
1. Go to **Settings** → **API**
2. Copy the following:
   - **Project URL** (starts with `https://`)
   - **Anon/Public Key** (starts with `eyJ`)
   - **Service Role Key** (starts with `eyJ`) - keep this secret!
3. Go to **Settings** → **Database**
4. Copy the **Connection String** (for backend)

### 3. Set up Authentication
1. Go to **Authentication** → **Settings**
2. **Site URL**: Set to `http://localhost:3000` (development)
3. **Redirect URLs**: Add `http://localhost:3000/auth/callback`
4. **Enable OAuth Providers** (optional):
   - **Google**: Add OAuth credentials
   - **GitHub**: Add OAuth app credentials

### 4. Create Database Schema
1. Go to **SQL Editor** in your Supabase dashboard
2. Copy the entire contents of `database_schema.sql`
3. Paste and run the SQL script
4. Verify tables are created in the **Table Editor**

## 🔑 API Keys Setup

### 1. OpenAI API Key
1. Go to [platform.openai.com](https://platform.openai.com)
2. Sign up/sign in and go to **API Keys**
3. Create new secret key
4. Copy the key (starts with `sk-`)
5. **Important**: Add billing method for usage

### 2. GitHub Personal Access Token
1. Go to GitHub → **Settings** → **Developer settings** → **Personal access tokens**
2. Generate new token (classic)
3. Select scopes:
   - `read:user` - Read user profile data
   - `user:email` - Read user email addresses
   - `public_repo` - Read public repositories
4. Copy the token (starts with `ghp_`)

### 3. Google Custom Search API
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create new project or select existing
3. Enable **Custom Search API**
4. Go to **Credentials** → Create **API Key**
5. Restrict API key to Custom Search API
6. Create **Custom Search Engine**:
   - Go to [cse.google.com](https://cse.google.com)
   - Add `stackoverflow.com` as site to search
   - Get the **Search Engine ID**

## ⚡ Automated Setup (Recommended)

Run the automated setup script:

```bash
./setup.sh
```

This script will:
- ✅ Check prerequisites (Python, Node.js, npm, Git)
- ✅ Create environment files from templates
- ✅ Install backend Python dependencies
- ✅ Install frontend Node.js dependencies
- ✅ Download required spaCy language model
- ✅ Create startup scripts
- ✅ Set up Docker configuration (optional)

## 🔧 Manual Setup (Alternative)

### 1. Backend Setup
```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm

# Create environment file
cp .env.example .env
# Edit .env with your API keys
```

### 2. Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Create environment file
cp .env.example .env.local
# Edit .env.local with your Supabase credentials
```

## 📝 Environment Configuration

> **Note**: Template files are provided as `.env.example` (backend) and `.env.example` (frontend). Copy these to `.env` and `.env.local` respectively, then fill in your actual values.

### Backend Environment (`backend/.env`)
```bash
# Database Configuration
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_SERVICE_KEY=your-service-role-key
DATABASE_URL=postgresql://postgres:password@db.your-project.supabase.co:5432/postgres

# API Keys
OPENAI_API_KEY=sk-your-openai-key
GITHUB_TOKEN=ghp_your-github-token
GOOGLE_API_KEY=your-google-api-key
GOOGLE_CSE_ID=your-search-engine-id

# Application Settings
LOG_LEVEL=INFO
ENVIRONMENT=development
SECRET_KEY=your-secret-key-for-jwt

# Rate Limiting
GITHUB_RATE_LIMIT=5000
OPENAI_RATE_LIMIT=3000
GOOGLE_RATE_LIMIT=100
```

### Frontend Environment (`frontend/.env.local`)
```bash
# Supabase Configuration
NEXT_PUBLIC_SUPABASE_URL=https://your-project-id.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key

# Backend API
NEXT_PUBLIC_API_URL=http://localhost:8000

# Application Settings
NEXT_PUBLIC_APP_NAME="AI Sourcer"
NEXT_PUBLIC_APP_VERSION="0.1.0"
```

## 🚀 Running the Application

### Option 1: Using Startup Scripts (Recommended)
```bash
# Terminal 1 - Backend
./start-backend.sh

# Terminal 2 - Frontend
./start-frontend.sh
```

### Option 2: Manual Start
```bash
# Terminal 1 - Backend
cd backend
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 - Frontend
cd frontend
npm run dev
```

### Option 3: Docker (Optional)
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## 🌐 Accessing the Application

Once both services are running:

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/api/docs
- **Supabase Dashboard**: Your project URL

## 🧪 Testing the Setup

### 1. Backend Health Check
```bash
curl http://localhost:8000/health
```
Should return: `{"status": "ok", "message": "AI Sourcer API is running"}`

### 2. Frontend Access
1. Open http://localhost:3000
2. You should see the AI Sourcer landing page
3. Try creating an account or signing in

### 3. Database Connection
1. Go to your Supabase dashboard
2. Check **Table Editor** for created tables
3. Verify **Authentication** → **Users** shows registered users

### 4. API Integration
1. Sign in to the frontend
2. Try parsing a job description
3. Check backend logs for API calls
4. Verify data appears in Supabase tables

## 🔍 Troubleshooting

### Common Issues

#### Backend Won't Start
```bash
# Check Python version
python3 --version  # Should be 3.11+

# Check virtual environment
source backend/venv/bin/activate
pip list | grep fastapi

# Check environment variables
cat backend/.env
```

#### Frontend Won't Start
```bash
# Check Node.js version
node --version  # Should be 18+

# Clear npm cache
cd frontend
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

#### Database Connection Issues
1. Verify Supabase credentials in `.env` files
2. Check Supabase project status
3. Ensure database schema is created
4. Check Row Level Security policies

#### API Key Issues
1. Verify all API keys are correct and active
2. Check API quotas and billing
3. Ensure tokens have proper permissions
4. Test API keys independently

### Error Messages

#### "Module not found" errors
```bash
# Backend
cd backend
source venv/bin/activate
pip install -r requirements.txt

# Frontend
cd frontend
rm -rf node_modules
npm install
```

#### "Permission denied" errors
```bash
# Make scripts executable
chmod +x setup.sh
chmod +x start-backend.sh
chmod +x start-frontend.sh
```

#### "Port already in use" errors
```bash
# Find and kill processes
lsof -ti:8000 | xargs kill -9  # Backend
lsof -ti:3000 | xargs kill -9  # Frontend

# Or use different ports
# Backend: uvicorn app.main:app --port 8001
# Frontend: npm run dev -- --port 3001
```

## 📊 Monitoring and Logs

### Backend Logs
```bash
# Development logs
cd backend
source venv/bin/activate
uvicorn app.main:app --log-level debug

# Production logs
tail -f backend/logs/app.log
```

### Frontend Logs
```bash
# Development logs in browser console
# Or terminal output from npm run dev

# Build logs
cd frontend
npm run build
```

### Database Logs
- Check Supabase dashboard → **Logs**
- Monitor API usage and errors
- Review authentication events

## 🚀 Production Deployment

### Environment Preparation
1. **Update environment variables** for production
2. **Set secure secrets** and JWT keys
3. **Configure CORS** for production domains
4. **Set up SSL certificates**

### Deployment Options

#### Vercel (Frontend) + Railway (Backend)
```bash
# Frontend to Vercel
cd frontend
npm install -g vercel
vercel

# Backend to Railway
# Connect GitHub repo to Railway
# Set environment variables in Railway dashboard
```

#### Docker Deployment
```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Deploy to cloud provider
# (AWS ECS, Google Cloud Run, etc.)
```

#### VPS Deployment
```bash
# Use provided deployment scripts
# Configure nginx reverse proxy
# Set up SSL with Let's Encrypt
# Configure systemd services
```

## 📈 Performance Optimization

### Backend Optimization
- Enable Redis caching for API responses
- Configure database connection pooling
- Set up API rate limiting
- Monitor memory usage and CPU

### Frontend Optimization
- Enable Next.js production build
- Configure CDN for static assets
- Optimize images and fonts
- Monitor Core Web Vitals

### Database Optimization
- Monitor query performance
- Add indexes for frequent queries
- Set up connection pooling
- Configure backup and recovery

## 🔒 Security Checklist

### Environment Security
- [ ] All secrets in environment variables
- [ ] No hardcoded API keys in code
- [ ] Secure JWT secret generation
- [ ] HTTPS enabled in production

### Database Security
- [ ] Row Level Security enabled
- [ ] Proper authentication policies
- [ ] Regular backups configured
- [ ] Access logging enabled

### API Security
- [ ] Rate limiting implemented
- [ ] Input validation on all endpoints
- [ ] CORS properly configured
- [ ] Authentication required for protected routes

## 📚 Additional Resources

### Documentation
- [Backend API Documentation](backend/README.md)
- [Frontend Documentation](frontend/README.md)
- [Database Schema](database_schema.sql)
- [Project Overview](PROJECT_OVERVIEW.md)

### External Services
- [Supabase Documentation](https://supabase.com/docs)
- [OpenAI API Documentation](https://platform.openai.com/docs)
- [GitHub API Documentation](https://docs.github.com/en/rest)
- [Google Custom Search API](https://developers.google.com/custom-search)

### Development Tools
- [FastAPI Documentation](https://fastapi.tiangolo.com)
- [Next.js Documentation](https://nextjs.org/docs)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
- [TypeScript Documentation](https://www.typescriptlang.org/docs)

## 🎯 Next Steps

Once your application is running:

1. **Test Core Features**:
   - Job description parsing
   - Candidate searching
   - AI message generation
   - User authentication

2. **Customize Configuration**:
   - Adjust search parameters
   - Modify AI prompts
   - Configure rate limits
   - Add custom skills

3. **Scale and Extend**:
   - Add more search platforms
   - Implement advanced filtering
   - Add analytics and reporting
   - Integrate additional AI models

4. **Deploy to Production**:
   - Set up production environment
   - Configure monitoring
   - Set up backups
   - Implement CI/CD pipeline

---

**🎉 Congratulations!** You now have a complete AI-powered candidate sourcing platform ready for development and production use!