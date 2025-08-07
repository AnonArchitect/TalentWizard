#!/bin/bash

# AI Sourcer MVP - Automated Setup Script
# This script sets up the complete development environment

set -e  # Exit on any error

echo "🚀 AI Sourcer MVP - Automated Setup"
echo "=================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Helper functions
print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️ $1${NC}"
}

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
check_prerequisites() {
    echo "🔍 Checking prerequisites..."
    
    # Check Python
    if command_exists python3; then
        PYTHON_VERSION=$(python3 --version | cut -d " " -f 2)
        print_success "Python $PYTHON_VERSION found"
    else
        print_error "Python 3 not found. Please install Python 3.11+"
        exit 1
    fi
    
    # Check Node.js
    if command_exists node; then
        NODE_VERSION=$(node --version)
        print_success "Node.js $NODE_VERSION found"
    else
        print_error "Node.js not found. Please install Node.js 18+"
        exit 1
    fi
    
    # Check npm
    if command_exists npm; then
        NPM_VERSION=$(npm --version)
        print_success "npm $NPM_VERSION found"
    else
        print_error "npm not found. Please install npm"
        exit 1
    fi
    
    # Check git
    if command_exists git; then
        print_success "Git found"
    else
        print_error "Git not found. Please install Git"
        exit 1
    fi
}

# Create environment files
create_env_files() {
    echo ""
    echo "📝 Creating environment files..."
    
    # Backend .env
    if [ ! -f "backend/.env" ]; then
        print_info "Creating backend/.env from template..."
        if [ -f "backend/.env.example" ]; then
            cp backend/.env.example backend/.env
            print_success "Backend .env file created from template"
        else
            cat > backend/.env << 'EOF'
# AI Sourcer Backend Environment Configuration
# Copy this file and fill in your actual values

# Database Configuration (Supabase)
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

# Rate Limiting (requests per hour)
GITHUB_RATE_LIMIT=5000
OPENAI_RATE_LIMIT=3000
GOOGLE_RATE_LIMIT=100

# Security Settings
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
EOF
        print_success "Backend .env file created"
        print_warning "Please edit backend/.env with your actual API keys and configuration"
    else
        print_info "Backend .env file already exists"
    fi
    
    # Frontend .env.local
    if [ ! -f "frontend/.env.local" ]; then
        print_info "Creating frontend/.env.local from template..."
        if [ -f "frontend/.env.example" ]; then
            cp frontend/.env.example frontend/.env.local
            print_success "Frontend .env.local file created from template"
        else
            cat > frontend/.env.local << 'EOF'
# AI Sourcer Frontend Environment Configuration
# Copy this file and fill in your actual values

# Supabase Configuration
NEXT_PUBLIC_SUPABASE_URL=https://your-project-id.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key

# Backend API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000

# Application Configuration
NEXT_PUBLIC_APP_NAME="AI Sourcer"
NEXT_PUBLIC_APP_VERSION="0.1.0"

# Feature Flags
NEXT_PUBLIC_ENABLE_ANALYTICS=false
NEXT_PUBLIC_ENABLE_DEBUG=true

# External Service URLs (for links)
NEXT_PUBLIC_GITHUB_URL=https://github.com
NEXT_PUBLIC_STACKOVERFLOW_URL=https://stackoverflow.com
NEXT_PUBLIC_KAGGLE_URL=https://kaggle.com
EOF
        print_success "Frontend .env.local file created"
        print_warning "Please edit frontend/.env.local with your actual Supabase credentials"
    else
        print_info "Frontend .env.local file already exists"
    fi
}

# Install backend dependencies
install_backend_deps() {
    echo ""
    echo "🐍 Installing Python backend dependencies..."
    
    cd backend
    
    # Check if virtual environment exists
    if [ ! -d "venv" ]; then
        print_info "Creating Python virtual environment..."
        python3 -m venv venv
        print_success "Virtual environment created"
    fi
    
    # Activate virtual environment
    print_info "Activating virtual environment..."
    source venv/bin/activate
    
    # Upgrade pip
    print_info "Upgrading pip..."
    pip install --upgrade pip
    
    # Install dependencies
    print_info "Installing Python packages..."
    pip install -r requirements.txt
    
    print_success "Backend dependencies installed"
    
    cd ..
}

# Install frontend dependencies
install_frontend_deps() {
    echo ""
    echo "⚛️ Installing Node.js frontend dependencies..."
    
    cd frontend
    
    # Install npm packages
    print_info "Installing npm packages..."
    npm install
    
    print_success "Frontend dependencies installed"
    
    cd ..
}

# Setup database schema
setup_database() {
    echo ""
    echo "🗄️ Database setup instructions..."
    print_info "To set up your database:"
    print_info "1. Go to your Supabase project dashboard"
    print_info "2. Navigate to SQL Editor"
    print_info "3. Copy and paste the contents of database_schema.sql"
    print_info "4. Run the SQL script to create all tables and indexes"
    print_warning "Make sure to update your environment files with Supabase credentials first!"
}

# Download spaCy model
download_spacy_model() {
    echo ""
    echo "📚 Downloading spaCy language model..."
    
    cd backend
    source venv/bin/activate
    
    print_info "Downloading English language model..."
    python -m spacy download en_core_web_sm
    
    print_success "spaCy model downloaded"
    
    cd ..
}

# Create startup scripts
create_startup_scripts() {
    echo ""
    echo "📜 Creating startup scripts..."
    
    # Backend startup script
    cat > start-backend.sh << 'EOF'
#!/bin/bash
echo "🚀 Starting AI Sourcer Backend..."

cd backend
source venv/bin/activate

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "❌ Backend .env file not found!"
    echo "Please copy .env.example to .env and configure your API keys"
    exit 1
fi

# Start the server
echo "Starting FastAPI server on http://localhost:8000"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
EOF
    
    # Frontend startup script
    cat > start-frontend.sh << 'EOF'
#!/bin/bash
echo "🚀 Starting AI Sourcer Frontend..."

cd frontend

# Check if .env.local exists
if [ ! -f ".env.local" ]; then
    echo "❌ Frontend .env.local file not found!"
    echo "Please copy .env.example to .env.local and configure your Supabase credentials"
    exit 1
fi

# Start the development server
echo "Starting Next.js development server on http://localhost:3000"
npm run dev
EOF
    
    # Make scripts executable
    chmod +x start-backend.sh
    chmod +x start-frontend.sh
    
    print_success "Startup scripts created"
}

# Create Docker setup (optional)
create_docker_setup() {
    echo ""
    echo "🐳 Creating Docker setup (optional)..."
    
    # Docker Compose file
    cat > docker-compose.yml << 'EOF'
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=development
    env_file:
      - ./backend/.env
    volumes:
      - ./backend:/app
    depends_on:
      - redis
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "3000:3000"
    env_file:
      - ./frontend/.env.local
    volumes:
      - ./frontend:/app
      - /app/node_modules
    depends_on:
      - backend
    command: npm run dev

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  redis_data:
EOF
    
    # Backend Dockerfile
    cat > backend/Dockerfile << 'EOF'
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Download spaCy model
RUN python -m spacy download en_core_web_sm

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
EOF
    
    # Frontend Dockerfile
    cat > frontend/Dockerfile << 'EOF'
FROM node:18-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci

# Copy application code
COPY . .

# Expose port
EXPOSE 3000

# Run the application
CMD ["npm", "run", "dev"]
EOF
    
    print_success "Docker setup created"
}

# Main setup function
main() {
    echo "Starting AI Sourcer MVP setup..."
    echo ""
    
    # Run setup steps
    check_prerequisites
    create_env_files
    install_backend_deps
    install_frontend_deps
    download_spacy_model
    setup_database
    create_startup_scripts
    create_docker_setup
    
    echo ""
    echo "🎉 Setup Complete!"
    echo "=================="
    echo ""
    print_success "AI Sourcer MVP setup completed successfully!"
    echo ""
    print_info "Next steps:"
    print_info "1. Configure your environment files:"
    print_info "   - Edit backend/.env with your API keys"
    print_info "   - Edit frontend/.env.local with your Supabase credentials"
    print_info "2. Set up your Supabase database:"
    print_info "   - Run the SQL script in database_schema.sql"
    print_info "3. Start the applications:"
    print_info "   - Backend: ./start-backend.sh"
    print_info "   - Frontend: ./start-frontend.sh"
    print_info "4. Open http://localhost:3000 in your browser"
    echo ""
    print_warning "Make sure to configure all API keys before starting the applications!"
    echo ""
    print_info "For detailed instructions, see:"
    print_info "- Backend: backend/README.md"
    print_info "- Frontend: frontend/README.md"
    print_info "- Complete guide: COMPLETE_SETUP_GUIDE.md"
}

# Run main function
main "$@"