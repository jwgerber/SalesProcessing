#!/bin/bash

# Sales Processing App Startup Script
# This script starts both the backend and frontend servers

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}================================================${NC}"
echo -e "${BLUE}  Sales Processing App - Startup Script${NC}"
echo -e "${BLUE}================================================${NC}"
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if .env file exists
if [ ! -f "backend/.env" ]; then
    echo -e "${RED}Error: backend/.env file not found!${NC}"
    echo -e "${YELLOW}Please create backend/.env from backend/.env.example${NC}"
    exit 1
fi

echo -e "${GREEN}✓${NC} Found .env file"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: python3 is not installed${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Python 3 is installed"

# Check Node/npm
if ! command -v npm &> /dev/null; then
    echo -e "${RED}Error: npm is not installed${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Node.js/npm is installed"

# Check if backend dependencies are installed
echo ""
echo -e "${BLUE}Checking backend dependencies...${NC}"
if ! python3 -c "import flask" 2>/dev/null; then
    echo -e "${YELLOW}Installing backend dependencies...${NC}"
    cd backend
    pip3 install -r requirements.txt
    cd ..
else
    echo -e "${GREEN}✓${NC} Backend dependencies are installed"
fi

# Check if frontend dependencies are installed
echo ""
echo -e "${BLUE}Checking frontend dependencies...${NC}"
if [ ! -d "frontend/node_modules" ]; then
    echo -e "${YELLOW}Installing frontend dependencies...${NC}"
    cd frontend
    npm install
    cd ..
else
    echo -e "${GREEN}✓${NC} Frontend dependencies are installed"
fi

# Kill any existing processes on ports 5001 and 5173
echo ""
echo -e "${BLUE}Checking for processes on ports 5001 and 5173...${NC}"
if lsof -ti:5001 > /dev/null 2>&1; then
    echo -e "${YELLOW}Killing existing process on port 5001...${NC}"
    kill -9 $(lsof -ti:5001) 2>/dev/null || true
fi
if lsof -ti:5173 > /dev/null 2>&1; then
    echo -e "${YELLOW}Killing existing process on port 5173...${NC}"
    kill -9 $(lsof -ti:5173) 2>/dev/null || true
fi

# Start backend server
echo ""
echo -e "${BLUE}Starting backend server on port 5001...${NC}"
cd backend
python3 app.py > ../logs/backend.log 2>&1 &
BACKEND_PID=$!
cd ..

# Wait a moment for backend to start
sleep 2

# Check if backend started successfully
if ! ps -p $BACKEND_PID > /dev/null; then
    echo -e "${RED}✗ Backend failed to start${NC}"
    echo -e "${YELLOW}Check logs/backend.log for errors${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Backend server started (PID: $BACKEND_PID)"

# Start frontend dev server
echo ""
echo -e "${BLUE}Starting frontend dev server on port 5173...${NC}"
cd frontend
npm run dev > ../logs/frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..

# Wait a moment for frontend to start
sleep 3

# Check if frontend started successfully
if ! ps -p $FRONTEND_PID > /dev/null; then
    echo -e "${RED}✗ Frontend failed to start${NC}"
    echo -e "${YELLOW}Check logs/frontend.log for errors${NC}"
    kill $BACKEND_PID 2>/dev/null || true
    exit 1
fi
echo -e "${GREEN}✓${NC} Frontend dev server started (PID: $FRONTEND_PID)"

# Save PIDs to file for stop script
echo "$BACKEND_PID" > .backend.pid
echo "$FRONTEND_PID" > .frontend.pid

echo ""
echo -e "${GREEN}================================================${NC}"
echo -e "${GREEN}  🚀 Sales Processing App is running!${NC}"
echo -e "${GREEN}================================================${NC}"
echo ""
echo -e "  ${BLUE}Frontend:${NC} http://localhost:5173"
echo -e "  ${BLUE}Backend:${NC}  http://localhost:5001"
echo ""
echo -e "  ${BLUE}Backend logs:${NC}  tail -f logs/backend.log"
echo -e "  ${BLUE}Frontend logs:${NC} tail -f logs/frontend.log"
echo ""
echo -e "${YELLOW}To stop the servers, run:${NC} ./stop.sh"
echo ""
