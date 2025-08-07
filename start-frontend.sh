#!/bin/bash

# AI Sourcer Frontend Startup Script
# Starts the Next.js development server

set -e

echo "🚀 Starting AI Sourcer Frontend..."
echo "================================="

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Navigate to frontend directory
cd frontend

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo -e "${RED}❌ Node modules not found!${NC}"
    echo "Please run ./setup.sh first to install frontend dependencies"
    exit 1
fi

# Check if .env.local file exists
if [ ! -f ".env.local" ]; then
    echo -e "${RED}❌ Frontend .env.local file not found!${NC}"
    echo "Please create frontend/.env.local with your configuration:"
    echo "  1. Copy from frontend/.env.example"
    echo "  2. Add your Supabase credentials"
    echo "  3. Set NEXT_PUBLIC_API_URL=http://localhost:8000"
    echo "  4. See COMPLETE_SETUP_GUIDE.md for details"
    exit 1
fi

# Check required environment variables
echo -e "${GREEN}✅ Checking environment configuration...${NC}"
if ! grep -q "NEXT_PUBLIC_SUPABASE_URL" .env.local || ! grep -q "NEXT_PUBLIC_SUPABASE_ANON_KEY" .env.local; then
    echo -e "${YELLOW}⚠️ Missing Supabase configuration in .env.local${NC}"
    echo "Please add your Supabase URL and anon key"
fi

# Check if backend is running
echo -e "${GREEN}🔗 Checking backend connection...${NC}"
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Backend is running${NC}"
else
    echo -e "${YELLOW}⚠️ Backend not detected at http://localhost:8000${NC}"
    echo "Make sure to start the backend first with: ./start-backend.sh"
    echo "Frontend will still start, but API calls will fail until backend is running"
fi

# Check TypeScript configuration
echo -e "${GREEN}🔧 Checking TypeScript configuration...${NC}"
npx tsc --noEmit --skipLibCheck || {
    echo -e "${YELLOW}⚠️ TypeScript errors detected${NC}"
    echo "The development server will still start, but you may see errors"
}

# Start the development server
echo -e "${GREEN}🌟 Starting Next.js development server...${NC}"
echo ""
echo "Frontend will be available at:"
echo "  • Application: http://localhost:3000"
echo "  • Development: Hot reload enabled"
echo ""
echo "Make sure the backend is running at http://localhost:8000"
echo "Press Ctrl+C to stop the server"
echo ""

# Start Next.js development server
npm run dev