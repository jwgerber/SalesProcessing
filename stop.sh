#!/bin/bash

# Sales Processing App Stop Script
# This script stops both the backend and frontend servers

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}================================================${NC}"
echo -e "${BLUE}  Sales Processing App - Stopping Servers${NC}"
echo -e "${BLUE}================================================${NC}"
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

STOPPED=false

# Stop backend server
if [ -f ".backend.pid" ]; then
    BACKEND_PID=$(cat .backend.pid)
    if ps -p $BACKEND_PID > /dev/null 2>&1; then
        echo -e "${YELLOW}Stopping backend server (PID: $BACKEND_PID)...${NC}"
        kill $BACKEND_PID 2>/dev/null || true
        sleep 1
        # Force kill if still running
        if ps -p $BACKEND_PID > /dev/null 2>&1; then
            kill -9 $BACKEND_PID 2>/dev/null || true
        fi
        echo -e "${GREEN}✓${NC} Backend server stopped"
        STOPPED=true
    fi
    rm -f .backend.pid
fi

# Stop frontend server
if [ -f ".frontend.pid" ]; then
    FRONTEND_PID=$(cat .frontend.pid)
    if ps -p $FRONTEND_PID > /dev/null 2>&1; then
        echo -e "${YELLOW}Stopping frontend dev server (PID: $FRONTEND_PID)...${NC}"
        kill $FRONTEND_PID 2>/dev/null || true
        sleep 1
        # Force kill if still running
        if ps -p $FRONTEND_PID > /dev/null 2>&1; then
            kill -9 $FRONTEND_PID 2>/dev/null || true
        fi
        echo -e "${GREEN}✓${NC} Frontend dev server stopped"
        STOPPED=true
    fi
    rm -f .frontend.pid
fi

# Also kill any processes on the ports as backup
if lsof -ti:5001 > /dev/null 2>&1; then
    echo -e "${YELLOW}Cleaning up process on port 5001...${NC}"
    kill -9 $(lsof -ti:5001) 2>/dev/null || true
    STOPPED=true
fi

if lsof -ti:5173 > /dev/null 2>&1; then
    echo -e "${YELLOW}Cleaning up process on port 5173...${NC}"
    kill -9 $(lsof -ti:5173) 2>/dev/null || true
    STOPPED=true
fi

if [ "$STOPPED" = true ]; then
    echo ""
    echo -e "${GREEN}All servers stopped successfully!${NC}"
else
    echo -e "${YELLOW}No running servers found.${NC}"
fi

echo ""
