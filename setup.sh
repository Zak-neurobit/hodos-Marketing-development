#!/bin/bash

# HODOS Marketing Platform Setup Script
echo "🚀 Setting up HODOS Marketing Platform..."

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"

if ! command_exists python3; then
    echo -e "${RED}Python 3 is not installed. Please install Python 3.8+${NC}"
    exit 1
fi

if ! command_exists node; then
    echo -e "${RED}Node.js is not installed. Please install Node.js 18+${NC}"
    exit 1
fi

if ! command_exists npm; then
    echo -e "${RED}npm is not installed. Please install npm${NC}"
    exit 1
fi

# Backend setup
echo -e "${GREEN}Setting up backend...${NC}"
cd backend

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip setuptools wheel

# Install dependencies
echo "Installing backend dependencies..."
pip install -r requirements-core.txt
pip install openai==1.68.2 langchain==0.3.13 stripe

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}Creating .env file...${NC}"
    cp .env.example .env
    echo -e "${YELLOW}Please update .env with your API keys and configuration${NC}"
fi

# Initialize database
echo "Initializing database..."
alembic upgrade head

# Frontend setup
echo -e "${GREEN}Setting up frontend...${NC}"
cd ../frontend

# Install dependencies
echo "Installing frontend dependencies..."
npm install --legacy-peer-deps

# Create .env.local if it doesn't exist
if [ ! -f ".env.local" ]; then
    cat > .env.local << EOF
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_NAME=HODOS Marketing
NEXT_PUBLIC_APP_VERSION=1.0.0
EOF
fi

# Create run script
cd ..
cat > run.sh << 'EOF'
#!/bin/bash

# Start all services
echo "Starting HODOS Marketing Platform..."

# Function to cleanup on exit
cleanup() {
    echo "Shutting down services..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    exit 0
}

trap cleanup EXIT INT TERM

# Start backend
echo "Starting backend on http://localhost:8000..."
cd backend
source venv/bin/activate
python main_minimal.py &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Start frontend
echo "Starting frontend on http://localhost:3000..."
cd ../frontend
npm run dev &
FRONTEND_PID=$!

echo ""
echo "🚀 HODOS Marketing Platform is running!"
echo "   Frontend: http://localhost:3000"
echo "   Backend:  http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for processes
wait
EOF

chmod +x run.sh

# Create docker-compose for local services
cat > docker-compose.local.yml << 'EOF'
version: '3.9'

services:
  postgres:
    image: postgres:16-alpine
    container_name: hodos-postgres-local
    environment:
      POSTGRES_USER: hodos
      POSTGRES_PASSWORD: hodos123
      POSTGRES_DB: hodos_db
    ports:
      - "5432:5432"
    volumes:
      - postgres-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U hodos"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: hodos-redis-local
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  postgres-data:
  redis-data:
EOF

echo -e "${GREEN}✅ Setup complete!${NC}"
echo ""
echo "To start the platform:"
echo "  1. Start database services (optional):"
echo "     docker-compose -f docker-compose.local.yml up -d"
echo ""
echo "  2. Run the application:"
echo "     ./run.sh"
echo ""
echo "  3. Or run services separately:"
echo "     Backend:  cd backend && source venv/bin/activate && python main_minimal.py"
echo "     Frontend: cd frontend && npm run dev"
echo ""
echo -e "${YELLOW}Don't forget to update backend/.env with your API keys!${NC}"