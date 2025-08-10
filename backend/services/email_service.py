"""
Email Service (Mock)
In production, integrate with SendGrid, AWS SES, etc.
"""

from typing import List, Optional, Dict, Any
from loguru import logger


class EmailService:
    """Mock email service for development"""
    
    async def send_email(
        self,
        to: List[str],
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        """Send email (mock implementation)"""
        
        logger.info(f"[MOCK EMAIL] To: {', '.join(to)}")
        logger.info(f"[MOCK EMAIL] Subject: {subject}")
        logger.info(f"[MOCK EMAIL] Body preview: {body[:100]}...")
        
        if attachments:
            logger.info(f"[MOCK EMAIL] Attachments: {len(attachments)}")
        
        # In production, integrate with email service
        return True
    
    async def send_template_email(
        self,
        to: List[str],
        template_id: str,
        template_data: Dict[str, Any]
    ) -> bool:
        """Send templated email (mock implementation)"""
        
        logger.info(f"[MOCK EMAIL] Template email to: {', '.join(to)}")
        logger.info(f"[MOCK EMAIL] Template: {template_id}")
        logger.info(f"[MOCK EMAIL] Data: {template_data}")
        
        # In production, use email service templates
        return True