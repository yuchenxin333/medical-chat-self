#!/bin/bash
cd "$(dirname "$0")/backend"
lsof -ti:8000 | xargs kill -9 2>/dev/null
.venv/bin/python -m uvicorn app.main:app --reload --port 8000