#!/usr/bin/env python3
"""
Launch the AI Agent Monitoring Interface

This script starts the Gradio interface for monitoring and controlling
the AI marketing agents.
"""

import os
import sys
from pathlib import Path

# Add the backend directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

# Set environment variables
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./hodos_dev.db")
os.environ.setdefault("OPENAI_API_KEY", "your-openai-key-here")

from agents.monitoring_interface import launch_monitoring_interface


def main():
    print("🤖 Starting HODOS AI Agent Monitoring Interface")
    print("=" * 50)
    print("📊 Access the interface at: http://localhost:7860")
    print("=" * 50)
    
    try:
        # Launch the Gradio interface
        launch_monitoring_interface()
    except KeyboardInterrupt:
        print("\n👋 Shutting down monitoring interface...")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()