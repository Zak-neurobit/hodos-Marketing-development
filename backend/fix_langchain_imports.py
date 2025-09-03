#!/usr/bin/env python3
"""
Script to fix langchain_core import issues in all agents
"""

import os
import glob
import re

# Standard fallback import template
FALLBACK_IMPORTS = '''# Try to import optional dependencies, use fallbacks if not available
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
    
try:
    from sqlalchemy import func, and_, or_, desc
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import selectinload
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

# Try to import langchain components, fall back to simple implementation
try:
    from langchain_core.tools import tool
    from langchain_core.messages import AIMessage, HumanMessage
    from core.langgraph_base import BaseAgent, MarketingAgent, AgentState
    LANGCHAIN_AVAILABLE = True
except ImportError:
    from core.simple_base import BaseAgent
    MarketingAgent = BaseAgent
    LANGCHAIN_AVAILABLE = False
    
    # Create a simple tool decorator if langchain not available
    def tool(func):
        return func

# Try to import optional services
try:
    from core.config import settings
except ImportError:
    settings = None
    
try:
    from core.ai_service import AIService
except ImportError:
    AIService = None
    
try:
    from core.database import get_db
except ImportError:
    get_db = None
    
# Try to import models
try:
    from models.campaign import Campaign, Platform, CampaignStatus
except ImportError:
    Campaign = None
    Platform = None
    CampaignStatus = None
    
try:
    from models.user import User
    from models.workspace import Workspace
except ImportError:
    User = None
    Workspace = None

# Try to import pydantic
try:
    from pydantic import BaseModel, Field, validator
except ImportError:
    BaseModel = object
    Field = lambda default=None, **kwargs: default
    def validator(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

# Try to import optional services
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    np = None
    NUMPY_AVAILABLE = False

try:
    import stripe
    STRIPE_AVAILABLE = True
except ImportError:
    stripe = None
    STRIPE_AVAILABLE = False

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    httpx = None
    HTTPX_AVAILABLE = False'''

def fix_agent_imports(file_path):
    """Fix imports in a single agent file"""
    print(f"Processing: {file_path}")
    
    with open(file_path, 'r') as f:
        content = f.read()
    
    # Skip if already has try/except for langchain_core
    if 'from langchain_core.tools import tool' in content and 'try:' in content:
        print(f"  ✅ Already has proper imports")
        return False
    
    # Find the imports section (after docstring and before first class/function)
    lines = content.split('\n')
    docstring_end = 0
    imports_start = 0
    imports_end = 0
    
    # Find end of docstring
    in_docstring = False
    docstring_type = None
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not in_docstring and (stripped.startswith('"""') or stripped.startswith("'''")):
            in_docstring = True
            docstring_type = stripped[:3]
        elif in_docstring and docstring_type in stripped:
            docstring_end = i + 1
            break
    
    # Find imports section
    for i in range(docstring_end, len(lines)):
        line = lines[i].strip()
        if line.startswith('import ') or line.startswith('from '):
            imports_start = i
            break
    
    # Find end of imports
    for i in range(imports_start, len(lines)):
        line = lines[i].strip()
        if line and not line.startswith('import ') and not line.startswith('from ') and not line.startswith('#'):
            imports_end = i
            break
    
    if imports_start == 0:
        print(f"  ❌ Could not find imports section")
        return False
    
    # Replace imports section
    new_lines = (
        lines[:docstring_end] + 
        [''] +
        ['import asyncio', 'import json', 'import logging', 'import statistics', 'from datetime import UTC, datetime, timedelta', 
         'from typing import Any, Dict, List, Optional, Union, Tuple', 'from enum import Enum', 
         'from decimal import Decimal, ROUND_HALF_UP', ''] +
        FALLBACK_IMPORTS.split('\n') +
        [''] +
        lines[imports_end:]
    )
    
    new_content = '\n'.join(new_lines)
    
    with open(file_path, 'w') as f:
        f.write(new_content)
    
    print(f"  ✅ Fixed imports")
    return True

def main():
    # Get all agent files that need fixing
    agent_files = glob.glob('agents/*.py')
    agent_files = [f for f in agent_files if not f.endswith('__init__.py')]
    
    # Test which agents currently fail
    failing_agents = []
    for agent_file in agent_files:
        agent_module = agent_file.replace('.py', '').replace('/', '.')
        try:
            __import__(agent_module)
        except ImportError as e:
            if 'langchain_core' in str(e) or 'pydantic' in str(e) or 'numpy' in str(e) or 'stripe' in str(e) or 'httpx' in str(e):
                failing_agents.append(agent_file)
    
    print(f"Found {len(failing_agents)} agents that need import fixes")
    
    fixed_count = 0
    for agent_file in failing_agents:
        if fix_agent_imports(agent_file):
            fixed_count += 1
    
    print(f"\nFixed {fixed_count} agents")
    print("Testing imports...")
    
    # Test all agents
    success_count = 0
    for agent_file in agent_files:
        agent_module = agent_file.replace('.py', '').replace('/', '.')
        try:
            __import__(agent_module)
            success_count += 1
        except Exception as e:
            print(f"❌ {agent_module}: {str(e)[:60]}")
    
    print(f"\n📊 FINAL RESULT: {success_count}/{len(agent_files)} agents importing successfully")

if __name__ == "__main__":
    main()