# Environment Configuration Guide

## 🔑 Why Environment Variables Matter

You asked a great question about `.env` files! Here's why I created `.env.example` templates instead of actual `.env` files:

### 🛡️ **Security Best Practices**
- **`.env` files contain secrets** (API keys, database passwords, tokens)
- **Never commit secrets to version control** - they should be in `.gitignore`
- **`.env.example` files are safe templates** that show the required structure
- **Each developer/deployment creates their own `.env`** with real values

### 📁 **File Structure Explained**
```
backend/
├── .env.example          ← Safe template (committed to git)
├── .env                  ← Your real secrets (ignored by git)
└── .gitignore           ← Contains .env to prevent accidental commits

frontend/
├── .env.example          ← Safe template (committed to git)  
├── .env.local            ← Your real secrets (ignored by git)
└── .gitignore           ← Contains .env.local
```

## 🚀 **How to Use the Templates**

### **Method 1: Automated (Recommended)**
```bash
# The setup script automatically copies templates
./setup.sh

# This creates:
# backend/.env from backend/.env.example
# frontend/.env.local from frontend/.env.example
```

### **Method 2: Manual Copy**
```bash
# Backend
cp backend/.env.example backend/.env
# Then edit backend/.env with your real API keys

# Frontend
cp frontend/.env.example frontend/.env.local
# Then edit frontend/.env.local with your real Supabase credentials
```

## 📝 **Template Files Created**

### **Backend Template** (`backend/.env.example`)
```bash
# Database
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_SERVICE_KEY=your-service-role-key-starts-with-eyJ

# API Keys
OPENAI_API_KEY=sk-your-openai-key-here
GITHUB_TOKEN=ghp_your-github-token-here
GOOGLE_API_KEY=your-google-api-key-here
GOOGLE_CSE_ID=your-search-engine-id-here

# Application Settings
LOG_LEVEL=INFO
ENVIRONMENT=development
SECRET_KEY=your-secret-key-for-jwt-signing
```

### **Frontend Template** (`frontend/.env.example`)
```bash
# Supabase
NEXT_PUBLIC_SUPABASE_URL=https://your-project-id.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key-starts-with-eyJ

# Backend API
NEXT_PUBLIC_API_URL=http://localhost:8000

# Application Settings
NEXT_PUBLIC_APP_NAME="AI Sourcer"
NEXT_PUBLIC_APP_VERSION="0.1.0"
```

## 🔧 **Complete Setup Process**

### 1. **Copy Templates**
```bash
# Backend
cp backend/.env.example backend/.env

# Frontend  
cp frontend/.env.example frontend/.env.local
```

### 2. **Get Your API Keys**

#### **Supabase** (Database & Auth)
1. Go to [supabase.com](https://supabase.com) → Create project
2. Settings → API → Copy:
   - Project URL → `SUPABASE_URL`
   - anon/public key → `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - service_role key → `SUPABASE_SERVICE_KEY`

#### **OpenAI** (AI Messages)
1. Go to [platform.openai.com](https://platform.openai.com)
2. API Keys → Create new key → Copy to `OPENAI_API_KEY`

#### **GitHub** (Candidate Search)
1. GitHub → Settings → Developer settings → Personal access tokens
2. Generate token with scopes: `read:user`, `user:email`, `public_repo`
3. Copy to `GITHUB_TOKEN`

#### **Google Custom Search** (Stack Overflow)
1. [Google Cloud Console](https://console.cloud.google.com) → Enable Custom Search API
2. Create API key → Copy to `GOOGLE_API_KEY`
3. [cse.google.com](https://cse.google.com) → Create search engine for stackoverflow.com
4. Copy Search Engine ID → `GOOGLE_CSE_ID`

### 3. **Edit Your Environment Files**
```bash
# Edit with your favorite editor
code backend/.env          # VS Code
nano backend/.env          # Terminal editor
vim backend/.env           # Vim

code frontend/.env.local    # VS Code
nano frontend/.env.local    # Terminal editor
vim frontend/.env.local     # Vim
```

### 4. **Generate Secure Secret Key**
```bash
# Generate a secure JWT secret key
python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(64))"

# Copy the output to your backend/.env file
```

## ✅ **Verification**

### **Check Files Exist**
```bash
ls -la backend/.env         # Should exist with your secrets
ls -la frontend/.env.local  # Should exist with your secrets
ls -la backend/.env.example # Template (safe to commit)
ls -la frontend/.env.example # Template (safe to commit)
```

### **Check Git Ignore**
```bash
# These should NOT appear in git status (they're ignored)
git status | grep -E "\\.env$|\\.env\\.local$"  # Should return nothing

# These SHOULD appear (templates are tracked)
git status | grep -E "\\.env\\.example$"  # Should show if modified
```

## 🚨 **Security Warnings**

### **Never Do This:**
- ❌ `git add backend/.env` - Don't commit real secrets
- ❌ `git add frontend/.env.local` - Don't commit real secrets  
- ❌ Share your `.env` files via email/Slack/etc.
- ❌ Hardcode API keys in your source code

### **Always Do This:**
- ✅ Use `.env.example` templates for documentation
- ✅ Keep real `.env` files in `.gitignore`
- ✅ Use environment variables in production deployments
- ✅ Rotate API keys regularly
- ✅ Use different keys for development/staging/production

## 🚀 **Deployment Considerations**

### **Development**
- Use `.env` files for local development
- Each developer has their own keys
- Use development/sandbox API keys when possible

### **Production**
- **Don't use `.env` files in production**
- Use your platform's environment variable system:
  - **Vercel**: Environment Variables in dashboard
  - **Railway**: Environment Variables in project settings
  - **AWS**: Systems Manager Parameter Store
  - **Docker**: Environment variables in compose/k8s

### **Example Production Setup**
```bash
# Vercel deployment
vercel env add OPENAI_API_KEY
vercel env add SUPABASE_URL
# etc...

# Railway deployment  
# Set in Railway dashboard under Variables tab

# Docker deployment
docker run -e OPENAI_API_KEY=sk-real-key-here ...
```

## 🎯 **Why This Approach is Better**

### **Template Benefits:**
1. **Documentation** - Shows exactly what variables are needed
2. **Onboarding** - New developers know what to configure
3. **Validation** - Easy to check if all required variables are set
4. **Security** - No risk of accidentally committing secrets
5. **Flexibility** - Each environment can have different values

### **Industry Standard:**
This is the standard approach used by:
- Laravel (`.env.example`)
- Ruby on Rails (`.env.example`) 
- Node.js projects (`.env.example`)
- Django (`.env.example`)
- Most open-source projects

## 🛠️ **Troubleshooting**

### **"Environment variable not found" errors:**
```bash
# Check if .env file exists
ls -la backend/.env frontend/.env.local

# Check if variables are set correctly
grep -v '^#' backend/.env | grep -v '^$'
```

### **"Invalid API key" errors:**
1. Verify the key format matches the expected pattern
2. Check if the key is active in the provider's dashboard
3. Ensure proper permissions/scopes are set
4. Try regenerating the key

### **"Database connection failed" errors:**
1. Verify Supabase project is active
2. Check if the URL and service key are correct
3. Ensure database schema is set up
4. Test connection from Supabase dashboard

---

**Great question!** Environment variable security is crucial for production applications. The template approach ensures both security and ease of setup. 🔐