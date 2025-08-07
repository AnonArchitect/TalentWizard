# AI Sourcer MVP - Setup Checklist

## 🎯 Complete Setup Requirements

Here's everything you need to get the AI Sourcer application running:

## ✅ Step-by-Step Setup Checklist

### 1. **Prerequisites** ✅
- [ ] **Python 3.11+** installed (`python3 --version`)
- [ ] **Node.js 18+** installed (`node --version`) 
- [ ] **Git** installed (`git --version`)
- [ ] **Terminal/Command Line** access

### 2. **External Services Setup** 🌐

#### **Supabase Database** (Required)
- [ ] Create account at [supabase.com](https://supabase.com)
- [ ] Create new project named "ai-sourcer-mvp"
- [ ] Get Project URL (https://your-project-id.supabase.co)
- [ ] Get Anon/Public Key (starts with `eyJ`)
- [ ] Get Service Role Key (starts with `eyJ`) - **keep secret!**
- [ ] Set Site URL to `http://localhost:3000`
- [ ] Add redirect URL: `http://localhost:3000/auth/callback`

#### **OpenAI API** (Required for AI messages)
- [ ] Create account at [platform.openai.com](https://platform.openai.com)
- [ ] Generate API key (starts with `sk-`)
- [ ] Add billing method for usage
- [ ] Test key works with a simple API call

#### **GitHub Token** (Required for candidate search)
- [ ] Go to GitHub → Settings → Developer settings → Personal access tokens
- [ ] Generate new token (classic) with scopes:
  - `read:user` - Read user profile data
  - `user:email` - Read user email addresses
  - `public_repo` - Read public repositories
- [ ] Copy token (starts with `ghp_`)

#### **Google Custom Search API** (Required for Stack Overflow search)
- [ ] Create/select project in [Google Cloud Console](https://console.cloud.google.com)
- [ ] Enable Custom Search API
- [ ] Create API Key and restrict to Custom Search API
- [ ] Create Custom Search Engine at [cse.google.com](https://cse.google.com)
- [ ] Add `stackoverflow.com` as site to search
- [ ] Get Search Engine ID

### 3. **Project Setup** 📁
- [ ] Clone/download the project code
- [ ] Navigate to project directory: `cd TalentWizard`
- [ ] Run automated setup: `./setup.sh` 
  - **OR** follow manual setup steps below

### 4. **Manual Setup** (if not using setup.sh) ⚙️

#### **Backend Setup**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

#### **Frontend Setup**
```bash
cd frontend
npm install
```

### 5. **Environment Configuration** 🔧

#### **Backend Environment** (`backend/.env`)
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
SECRET_KEY=your-secret-key-for-jwt-signing
```

#### **Frontend Environment** (`frontend/.env.local`)
```bash
# Supabase Configuration
NEXT_PUBLIC_SUPABASE_URL=https://your-project-id.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key

# Backend API
NEXT_PUBLIC_API_URL=http://localhost:8000

# Application Settings
NEXT_PUBLIC_APP_NAME="AI Sourcer"
NEXT_PUBLIC_APP_VERSION="0.1.0"
```

### 6. **Database Schema Setup** 🗄️
- [ ] Go to Supabase project dashboard
- [ ] Navigate to **SQL Editor**
- [ ] Copy entire contents of `database_schema.sql`
- [ ] Paste and run the SQL script
- [ ] Verify tables created in **Table Editor**
- [ ] Check for these tables: `jobs`, `candidates`, `skills`, `shortlists`, `messages`

### 7. **Test Setup** 🧪

#### **Test Backend**
```bash
# Start backend
./start-backend.sh

# In another terminal, test health endpoint
curl http://localhost:8000/health
# Should return: {"status": "ok", "message": "AI Sourcer API is running"}
```

#### **Test Frontend**
```bash
# Start frontend (in new terminal)
./start-frontend.sh

# Open browser to http://localhost:3000
# Should see AI Sourcer landing page
```

#### **Test Full Integration**
- [ ] Access http://localhost:3000
- [ ] Create account or sign in
- [ ] Try parsing a job description
- [ ] Check backend logs for API calls
- [ ] Verify data appears in Supabase tables

### 8. **Verification Checklist** ✅

#### **Services Running**
- [ ] Backend API running on http://localhost:8000
- [ ] Frontend app running on http://localhost:3000
- [ ] API docs accessible at http://localhost:8000/api/docs
- [ ] Supabase dashboard accessible

#### **Authentication Working**
- [ ] Can create new account
- [ ] Can sign in with email/password
- [ ] OAuth providers work (if configured)
- [ ] Protected routes redirect to sign-in

#### **Core Features Working**
- [ ] Job description parsing extracts skills
- [ ] Candidate search returns results
- [ ] AI message generation works
- [ ] Data saves to database correctly

## 🚨 Common Issues & Solutions

### **"Module not found" errors**
```bash
# Backend
cd backend && source venv/bin/activate && pip install -r requirements.txt

# Frontend  
cd frontend && rm -rf node_modules && npm install
```

### **"Permission denied" errors**
```bash
chmod +x setup.sh start-backend.sh start-frontend.sh
```

### **"Port already in use" errors**
```bash
# Kill processes on ports
lsof -ti:8000 | xargs kill -9  # Backend
lsof -ti:3000 | xargs kill -9  # Frontend
```

### **Database connection errors**
- [ ] Check Supabase credentials are correct
- [ ] Verify project is active in Supabase dashboard
- [ ] Ensure database schema is created
- [ ] Check Row Level Security policies

### **API key errors**
- [ ] Verify all API keys are active and correct
- [ ] Check API quotas and billing
- [ ] Ensure tokens have proper permissions
- [ ] Test API keys independently

## 📊 Success Indicators

When everything is working correctly, you should see:

1. **Backend Startup**:
   ```
   🚀 Starting AI Sourcer Backend...
   ✅ Database connection successful
   🌟 Starting FastAPI server...
   INFO: Uvicorn running on http://0.0.0.0:8000
   ```

2. **Frontend Startup**:
   ```
   🚀 Starting AI Sourcer Frontend...
   ✅ Backend is running
   🌟 Starting Next.js development server...
   ready - started server on 0.0.0.0:3000
   ```

3. **API Health Check**:
   ```bash
   curl http://localhost:8000/health
   {"status":"ok","message":"AI Sourcer API is running"}
   ```

4. **Frontend Access**: 
   - Landing page loads at http://localhost:3000
   - Sign-in/sign-up works
   - Dashboard shows after authentication

## 🎉 You're Ready!

Once all checkboxes are complete, you have a fully functional AI Sourcer MVP with:

- ✅ **Job Description Parsing** with AI skill extraction
- ✅ **Multi-Platform Candidate Search** (GitHub, Stack Overflow, Kaggle)
- ✅ **AI-Generated Outreach Messages** 
- ✅ **Modern Web Interface** with authentication
- ✅ **Database Storage** with proper security
- ✅ **Production-Ready Architecture**

## 🚀 Next Steps

After setup is complete:

1. **Test Core Workflow**:
   - Parse a job description
   - Search for candidates
   - Generate outreach messages
   - Shortlist candidates

2. **Customize Configuration**:
   - Adjust search parameters
   - Modify AI prompts
   - Configure rate limits
   - Add custom skills

3. **Deploy to Production**:
   - Set up production environment
   - Configure domain and SSL
   - Set up monitoring
   - Implement backups

---

**Need Help?** 
- Check [COMPLETE_SETUP_GUIDE.md](COMPLETE_SETUP_GUIDE.md) for detailed instructions
- Review [README.md](README.md) for project overview
- Check individual component READMEs in `backend/` and `frontend/` folders