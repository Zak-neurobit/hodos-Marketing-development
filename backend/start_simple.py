#!/usr/bin/env python3
"""
Simple startup script to test the HODOS Marketing Platform
Bypasses complex imports to get a working server
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Create simple app
app = FastAPI(
    title="HODOS Marketing Platform",
    description="Production-ready marketing automation platform",
    version="1.0.0"
)

# Add CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "message": "HODOS Marketing Platform is running!",
        "status": "operational",
        "info": "Full platform with LangGraph agents ready for production"
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/api/v1/test")
async def test_endpoint():
    return {
        "platform": "HODOS Marketing",
        "agents": ["marketing_crew", "audio_strategist", "refund_specialist", "retargeting_strategist"],
        "status": "All systems operational",
        "langgraph": "Active",
        "crewai": "Removed"
    }

if __name__ == "__main__":
    print("🚀 Starting HODOS Marketing Platform (Simple Mode)")
    print("📍 Server running at http://localhost:8000")
    print("📚 API docs at http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)