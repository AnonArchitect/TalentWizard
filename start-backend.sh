#!/bin/bash

# AI Sourcer Backend Startup Script
# Starts the FastAPI backend server with proper configuration

set -e

echo "🚀 Starting AI Sourcer Backend..."
echo "================================"

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Navigate to backend directory
cd backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${RED}❌ Virtual environment not found!${NC}"
    echo "Please run ./setup.sh first to set up the backend"
    exit 1
fi

# Activate virtual environment
echo -e "${GREEN}📦 Activating virtual environment...${NC}"
source venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo -e "${RED}❌ Backend .env file not found!${NC}"
    echo "Please create backend/.env with your configuration:"
    echo "  1. Copy from backend/.env.example"
    echo "  2. Add your API keys and database credentials"
    echo "  3. See COMPLETE_SETUP_GUIDE.md for details"
    exit 1
fi

# Load environment variables
echo -e "${GREEN}🔧 Loading environment variables...${NC}"
export $(grep -v '^#' .env | xargs)

# Check required environment variables
check_env_var() {
    if [ -z "${!1}" ]; then
        echo -e "${RED}❌ Missing required environment variable: $1${NC}"
        echo "Please add $1 to your backend/.env file"
        return 1
    fi
}

echo -e "${GREEN}✅ Checking required environment variables...${NC}"
check_env_var "SUPABASE_URL" || exit 1
check_env_var "SUPABASE_SERVICE_KEY" || exit 1
check_env_var "OPENAI_API_KEY" || exit 1

# Check if spaCy model is downloaded
echo -e "${GREEN}📚 Checking spaCy language model...${NC}"
python -c "import spacy; spacy.load('en_core_web_sm')" 2>/dev/null || {
    echo -e "${YELLOW}⚠️ spaCy model not found. Downloading...${NC}"
    python -m spacy download en_core_web_sm
}

# Check database connection
echo -e "${GREEN}🗄️ Testing database connection...${NC}"
python -c "
import asyncio
from app.db.database import test_connection

async def test():
    try:
        await test_connection()
        print('✅ Database connection successful')
    except Exception as e:
        print(f'❌ Database connection failed: {e}')
        exit(1)

asyncio.run(test())
" || {
    echo -e "${RED}❌ Database connection failed!${NC}"
    echo "Please check your Supabase credentials in backend/.env"
    echo "Make sure your database schema is set up (run database_schema.sql)"
    exit 1
}

# Start the server
echo -e "${GREEN}🌟 Starting FastAPI server...${NC}"
echo ""
echo "Backend will be available at:"
echo "  • API: http://localhost:8000"
echo "  • Documentation: http://localhost:8000/api/docs"
echo "  • Interactive API: http://localhost:8000/api/redoc"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start uvicorn with hot reload
uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --reload \
    --reload-dir app \
    --log-level info \
    --access-log