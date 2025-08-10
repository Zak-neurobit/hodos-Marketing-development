"""
Marketing Automation Service
Revolutionary AI-powered automation that exceeds all competitors
"""

import asyncio
import httpx
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import json
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from openai import AsyncOpenAI
import uuid

from models.marketing_automation import (
    Workflow, WorkflowTrigger, WorkflowAction, WorkflowBranch,
    WorkflowEnrollment, ActionExecution, Contact, ContactList,
    ListMembership, ContactActivity, WorkflowTemplate,
    WorkflowStatus, TriggerType, ActionType, EnrollmentStatus
)
from models import Workspace, BusinessProfile
from services.ai_content_service import AIContentService
from services.email_service import EmailService
from services.messaging_service import MessagingService
from core.config import settings


class MarketingAutomationService:
    """Revolutionary marketing automation with AI superpowers"""
    
    def __init__(self):
        self.ai_service = AIContentService()
        self.email_service = EmailService()
        self.messaging_service = MessagingService()
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
    # Workflow Creation & Management
    
    async def create_workflow(
        self,
        workspace_id: str,
        workflow_data: Dict[str, Any],
        db: AsyncSession
    ) -> Workflow:
        """Create AI-optimized workflow"""
        
        # Get business context
        result = await db.execute(
            select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
        )
        profile = result.scalar_one_or_none()
        
        # Create workflow
        workflow = Workflow(
            workspace_id=workspace_id,
            name=workflow_data['name'],
            description=workflow_data.get('description'),
            category=workflow_data.get('category', 'general'),
            goal=workflow_data.get('goal'),
            ai_optimized=workflow_data.get('ai_optimized', True),
            ai_personalization_enabled=workflow_data.get('ai_personalization', True),
            ai_timing_optimization=workflow_data.get('ai_timing', True),
            status=WorkflowStatus.DRAFT
        )
        
        db.add(workflow)
        await db.flush()
        
        # Add triggers
        for trigger_data in workflow_data.get('triggers', []):
            trigger = await self._create_trigger(workflow.id, trigger_data, db)
            workflow.triggers.append(trigger)
        
        # Add actions
        for i, action_data in enumerate(workflow_data.get('actions', [])):
            action = await self._create_action(
                workflow.id, 
                action_data, 
                position=i,
                db=db
            )
            workflow.actions.append(action)
        
        # Generate AI recommendations
        if workflow.ai_optimized and profile:
            recommendations = await self._generate_workflow_recommendations(
                workflow,
                profile.__dict__ if profile else {}
            )
            workflow.ai_recommendations = recommendations
        
        await db.commit()
        return workflow
    
    async def _create_trigger(
        self,
        workflow_id: str,
        trigger_data: Dict[str, Any],
        db: AsyncSession
    ) -> WorkflowTrigger:
        """Create workflow trigger"""
        
        trigger = WorkflowTrigger(
            workflow_id=workflow_id,
            trigger_type=trigger_data['type'],
            trigger_name=trigger_data.get('name'),
            criteria=trigger_data.get('criteria', {}),
            allow_re_trigger=trigger_data.get('allow_re_trigger', False),
            segment_filters=trigger_data.get('filters', {}),
            ai_predicted_trigger=trigger_data.get('ai_predicted', False),
            prediction_threshold=trigger_data.get('prediction_threshold', 0.8)
        )
        
        db.add(trigger)
        return trigger
    
    async def _create_action(
        self,
        workflow_id: str,
        action_data: Dict[str, Any],
        position: int,
        db: AsyncSession
    ) -> WorkflowAction:
        """Create workflow action"""
        
        action = WorkflowAction(
            workflow_id=workflow_id,
            action_type=action_data['type'],
            action_name=action_data.get('name'),
            position=position,
            config=action_data.get('config', {}),
            delay_minutes=action_data.get('delay_minutes', 0),
            conditions=action_data.get('conditions', {}),
            ai_personalization=action_data.get('ai_personalization', True),
            ai_timing_optimization=action_data.get('ai_timing', True)
        )
        
        db.add(action)
        return action
    
    async def _generate_workflow_recommendations(
        self,
        workflow: Workflow,
        business_profile: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate AI recommendations for workflow optimization"""
        
        prompt = f"""
        Analyze this marketing automation workflow and provide optimization recommendations:
        
        Business: {business_profile.get('business_name', 'Unknown')}
        Industry: {business_profile.get('industry', 'general')}
        
        Workflow: {workflow.name}
        Goal: {workflow.goal}
        Category: {workflow.category}
        
        Provide specific recommendations for:
        1. Additional triggers to consider
        2. Actions that could improve conversion
        3. Optimal timing and delays
        4. Personalization opportunities
        5. Branch conditions for segmentation
        
        Format as JSON array of recommendations.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a marketing automation expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        try:
            recommendations = json.loads(response.choices[0].message.content)
            return recommendations if isinstance(recommendations, list) else []
        except:
            return []
    
    # Workflow Execution
    
    async def enroll_contact(
        self,
        workflow_id: str,
        contact_id: str,
        trigger_data: Dict[str, Any],
        db: AsyncSession
    ) -> WorkflowEnrollment:
        """Enroll contact in workflow"""
        
        # Check if already enrolled
        result = await db.execute(
            select(WorkflowEnrollment).where(
                and_(
                    WorkflowEnrollment.workflow_id == workflow_id,
                    WorkflowEnrollment.contact_id == contact_id,
                    WorkflowEnrollment.status == EnrollmentStatus.ACTIVE
                )
            )
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            # Check re-enrollment rules
            workflow_result = await db.execute(
                select(Workflow).where(Workflow.id == workflow_id)
            )
            workflow = workflow_result.scalar_one_or_none()
            
            if not workflow or not workflow.allow_re_enrollment:
                return existing
        
        # Create enrollment
        enrollment = WorkflowEnrollment(
            workflow_id=workflow_id,
            contact_id=contact_id,
            trigger_type=trigger_data.get('type'),
            trigger_data=trigger_data,
            status=EnrollmentStatus.ACTIVE
        )
        
        db.add(enrollment)
        
        # Get contact for AI insights
        contact_result = await db.execute(
            select(Contact).where(Contact.id == contact_id)
        )
        contact = contact_result.scalar_one_or_none()
        
        if contact:
            # Calculate likelihood to convert
            enrollment.likelihood_to_convert = await self._predict_conversion_likelihood(
                contact,
                workflow_id,
                db
            )
            
            # Get recommended path
            enrollment.recommended_path = await self._recommend_workflow_path(
                contact,
                workflow_id,
                db
            )
        
        # Update workflow stats
        workflow_result = await db.execute(
            select(Workflow).where(Workflow.id == workflow_id)
        )
        workflow = workflow_result.scalar_one_or_none()
        if workflow:
            workflow.total_enrolled += 1
            workflow.currently_active += 1
        
        await db.commit()
        
        # Start execution
        await self.execute_workflow_step(enrollment.id, db)
        
        return enrollment
    
    async def execute_workflow_step(
        self,
        enrollment_id: str,
        db: AsyncSession
    ) -> None:
        """Execute next workflow step for enrollment"""
        
        # Get enrollment
        result = await db.execute(
            select(WorkflowEnrollment).where(WorkflowEnrollment.id == enrollment_id)
        )
        enrollment = result.scalar_one_or_none()
        
        if not enrollment or enrollment.status != EnrollmentStatus.ACTIVE:
            return
        
        # Get workflow and actions
        workflow_result = await db.execute(
            select(Workflow).where(Workflow.id == enrollment.workflow_id)
        )
        workflow = workflow_result.scalar_one_or_none()
        
        if not workflow or workflow.status != WorkflowStatus.ACTIVE:
            return
        
        # Get next action
        next_action = await self._get_next_action(enrollment, workflow, db)
        
        if not next_action:
            # Workflow completed
            await self._complete_enrollment(enrollment, db)
            return
        
        # Check conditions
        if not await self._should_execute_action(next_action, enrollment, db):
            # Skip to next action
            enrollment.current_step += 1
            await db.commit()
            await self.execute_workflow_step(enrollment_id, db)
            return
        
        # Execute action
        execution = await self._execute_action(next_action, enrollment, db)
        
        # Update enrollment
        enrollment.current_action_id = next_action.id
        enrollment.current_step += 1
        enrollment.actions_completed += 1
        
        # Schedule next step if needed
        if execution.status == 'success':
            next_delay = await self._get_next_delay(next_action, enrollment, db)
            if next_delay > 0:
                # Schedule for later
                # In production, use task queue
                await asyncio.sleep(next_delay * 60)
            
            await self.execute_workflow_step(enrollment_id, db)
    
    async def _get_next_action(
        self,
        enrollment: WorkflowEnrollment,
        workflow: Workflow,
        db: AsyncSession
    ) -> Optional[WorkflowAction]:
        """Get next action to execute"""
        
        # Get all actions ordered by position
        result = await db.execute(
            select(WorkflowAction)
            .where(WorkflowAction.workflow_id == workflow.id)
            .order_by(WorkflowAction.position)
        )
        actions = result.scalars().all()
        
        if enrollment.current_step >= len(actions):
            return None
        
        current_action = actions[enrollment.current_step]
        
        # Check for branches
        if current_action.branch_id:
            # Evaluate branch condition
            branch_result = await db.execute(
                select(WorkflowBranch).where(WorkflowBranch.id == current_action.branch_id)
            )
            branch = branch_result.scalar_one_or_none()
            
            if branch and branch.ai_powered:
                # Use AI to determine branch
                next_action_id = await self._ai_branch_decision(
                    branch,
                    enrollment,
                    db
                )
                
                # Find action by ID
                for action in actions:
                    if str(action.id) == str(next_action_id):
                        return action
        
        return current_action
    
    async def _execute_action(
        self,
        action: WorkflowAction,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> ActionExecution:
        """Execute a workflow action"""
        
        execution = ActionExecution(
            enrollment_id=enrollment.id,
            action_id=action.id,
            status='pending'
        )
        
        try:
            # Get contact
            contact_result = await db.execute(
                select(Contact).where(Contact.id == enrollment.contact_id)
            )
            contact = contact_result.scalar_one_or_none()
            
            if not contact:
                raise ValueError("Contact not found")
            
            # Execute based on action type
            if action.action_type == ActionType.SEND_EMAIL:
                result = await self._execute_email_action(action, contact, enrollment, db)
            elif action.action_type == ActionType.SEND_SMS:
                result = await self._execute_sms_action(action, contact, enrollment, db)
            elif action.action_type == ActionType.WAIT:
                result = {'status': 'success', 'waited': action.config.get('wait_minutes', 0)}
            elif action.action_type == ActionType.UPDATE_PROPERTY:
                result = await self._execute_property_update(action, contact, enrollment, db)
            elif action.action_type == ActionType.AI_DECISION:
                result = await self._execute_ai_decision(action, contact, enrollment, db)
            else:
                result = {'status': 'success', 'message': f'Action {action.action_type} executed'}
            
            execution.status = 'success'
            execution.result_data = result
            
            # Update action stats
            action.times_executed += 1
            action.success_count += 1
            
        except Exception as e:
            logger.error(f"Error executing action {action.id}: {str(e)}")
            execution.status = 'error'
            execution.error_message = str(e)
            action.error_count += 1
        
        db.add(execution)
        await db.commit()
        
        return execution
    
    async def _execute_email_action(
        self,
        action: WorkflowAction,
        contact: Contact,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Execute email sending action"""
        
        config = action.config
        
        # Get email template or generate content
        if config.get('template_id'):
            # Use existing template
            email_content = await self._get_email_template(config['template_id'], db)
        else:
            # Generate with AI
            email_content = await self._generate_email_content(
                contact,
                config,
                enrollment,
                db
            )
        
        # Apply personalization
        if action.ai_personalization:
            email_content = await self._personalize_email(
                email_content,
                contact,
                enrollment
            )
        
        # Optimize send time
        if action.ai_timing_optimization:
            optimal_time = await self._get_optimal_send_time(contact)
            # In production, schedule for optimal time
        
        # Send email (simplified - would use email service)
        result = {
            'email_id': str(uuid.uuid4()),
            'sent_to': contact.email,
            'subject': email_content['subject'],
            'personalized': action.ai_personalization
        }
        
        # Update enrollment stats
        enrollment.emails_sent += 1
        
        # Update contact stats
        contact.total_emails_sent += 1
        contact.last_activity_at = datetime.utcnow()
        
        # Log activity
        activity = ContactActivity(
            contact_id=contact.id,
            activity_type='email_sent',
            activity_data=result,
            source='workflow',
            source_id=action.id
        )
        db.add(activity)
        
        return result
    
    async def _generate_email_content(
        self,
        contact: Contact,
        config: Dict[str, Any],
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Generate email content with AI"""
        
        prompt = f"""
        Generate a personalized email for this marketing automation workflow:
        
        Recipient: {contact.first_name} {contact.last_name}
        Lifecycle Stage: {contact.lifecycle_stage}
        Interests: {', '.join(contact.interests) if contact.interests else 'Unknown'}
        
        Email Goal: {config.get('goal', 'Nurture lead')}
        Tone: {config.get('tone', 'Professional and friendly')}
        Call to Action: {config.get('cta', 'Learn more')}
        
        Context: Contact is in step {enrollment.current_step} of the workflow.
        Engagement Score: {contact.engagement_score}/100
        
        Generate:
        1. Subject line (compelling, personalized)
        2. Preview text
        3. Email body (HTML)
        4. Plain text version
        
        Make it highly relevant and engaging.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are an expert email marketer."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=1000
        )
        
        # Parse response (simplified)
        content = response.choices[0].message.content
        
        return {
            'subject': 'Personalized subject line',
            'preview': 'Preview text',
            'html_body': content,
            'text_body': content
        }
    
    # Contact Management
    
    async def create_or_update_contact(
        self,
        workspace_id: str,
        contact_data: Dict[str, Any],
        db: AsyncSession
    ) -> Contact:
        """Create or update contact with AI enrichment"""
        
        # Try to find existing contact
        email = contact_data.get('email')
        if email:
            result = await db.execute(
                select(Contact).where(
                    and_(
                        Contact.workspace_id == workspace_id,
                        Contact.email == email
                    )
                )
            )
            contact = result.scalar_one_or_none()
        else:
            contact = None
        
        if not contact:
            # Create new contact
            contact = Contact(
                workspace_id=workspace_id,
                email=email,
                phone=contact_data.get('phone'),
                first_name=contact_data.get('first_name'),
                last_name=contact_data.get('last_name'),
                source=contact_data.get('source', 'manual'),
                properties=contact_data.get('properties', {}),
                lifecycle_stage=contact_data.get('lifecycle_stage', 'subscriber')
            )
            db.add(contact)
        else:
            # Update existing
            for key, value in contact_data.items():
                if hasattr(contact, key) and value is not None:
                    setattr(contact, key, value)
            
            # Merge properties
            if 'properties' in contact_data:
                contact.properties = {**contact.properties, **contact_data['properties']}
        
        # AI enrichment
        contact = await self._enrich_contact(contact, db)
        
        # Calculate scores
        contact.lead_score = await self._calculate_lead_score(contact, db)
        contact.engagement_score = await self._calculate_engagement_score(contact, db)
        
        await db.commit()
        return contact
    
    async def _enrich_contact(
        self,
        contact: Contact,
        db: AsyncSession
    ) -> Contact:
        """Enrich contact with AI insights"""
        
        # Predict propensity to buy
        contact.propensity_to_buy = await self._predict_propensity(contact, db)
        
        # Predict lifetime value
        contact.predicted_ltv = await self._predict_ltv(contact, db)
        
        # Determine best channel
        contact.best_channel = await self._determine_best_channel(contact, db)
        
        # Calculate best send time
        contact.best_send_time = await self._calculate_best_send_time(contact, db)
        
        # Extract interests from activities
        contact.interests = await self._extract_interests(contact, db)
        
        return contact
    
    async def _calculate_lead_score(
        self,
        contact: Contact,
        db: AsyncSession
    ) -> int:
        """Calculate lead score based on behavior and attributes"""
        
        score = 0
        
        # Demographic scoring
        if contact.email:
            score += 10
        if contact.phone:
            score += 5
        if contact.properties.get('company'):
            score += 15
        if contact.properties.get('job_title'):
            score += 10
        
        # Behavioral scoring
        if contact.total_emails_opened > 5:
            score += 20
        if contact.total_emails_clicked > 2:
            score += 25
        
        # Engagement recency
        if contact.last_activity_at:
            days_since_activity = (datetime.utcnow() - contact.last_activity_at).days
            if days_since_activity < 7:
                score += 15
            elif days_since_activity < 30:
                score += 5
        
        # Revenue indicators
        if contact.total_revenue > 0:
            score += 30
        
        return min(100, score)
    
    # List Management
    
    async def create_dynamic_list(
        self,
        workspace_id: str,
        list_data: Dict[str, Any],
        db: AsyncSession
    ) -> ContactList:
        """Create dynamic list with AI segmentation"""
        
        contact_list = ContactList(
            workspace_id=workspace_id,
            name=list_data['name'],
            description=list_data.get('description'),
            is_dynamic=True,
            criteria=list_data.get('criteria', {}),
            ai_segmentation=list_data.get('ai_segmentation', False)
        )
        
        if contact_list.ai_segmentation:
            # Generate AI-based criteria
            ai_criteria = await self._generate_ai_segmentation(
                list_data.get('goal', ''),
                workspace_id,
                db
            )
            contact_list.criteria = {**contact_list.criteria, **ai_criteria}
        
        db.add(contact_list)
        
        # Calculate initial membership
        await self._update_list_membership(contact_list, db)
        
        await db.commit()
        return contact_list
    
    async def _generate_ai_segmentation(
        self,
        goal: str,
        workspace_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Generate AI-based segmentation criteria"""
        
        # Analyze existing contacts
        result = await db.execute(
            select(Contact)
            .where(Contact.workspace_id == workspace_id)
            .limit(100)
        )
        sample_contacts = result.scalars().all()
        
        # Get patterns
        contact_patterns = {
            'high_value': [c for c in sample_contacts if c.total_revenue > 1000],
            'engaged': [c for c in sample_contacts if c.engagement_score > 70],
            'at_risk': [c for c in sample_contacts if c.churn_risk > 60]
        }
        
        prompt = f"""
        Create segmentation criteria for a dynamic contact list:
        
        Goal: {goal}
        
        Sample patterns found:
        - High value contacts: {len(contact_patterns['high_value'])}
        - Highly engaged: {len(contact_patterns['engaged'])}
        - At risk: {len(contact_patterns['at_risk'])}
        
        Generate specific criteria for identifying contacts that match the goal.
        Consider: lifecycle stage, engagement, revenue, behavior patterns.
        
        Format as JSON with field names and conditions.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a marketing segmentation expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        try:
            criteria = json.loads(response.choices[0].message.content)
            return criteria
        except:
            return {}
    
    # Workflow Templates
    
    async def get_workflow_templates(
        self,
        category: Optional[str] = None,
        industry: Optional[str] = None,
        db: AsyncSession = None
    ) -> List[Dict[str, Any]]:
        """Get AI-optimized workflow templates"""
        
        templates = [
            {
                "name": "Welcome Series - AI Optimized",
                "category": "onboarding",
                "description": "7-day welcome series with AI personalization",
                "performance_score": 92,
                "workflow": {
                    "triggers": [{
                        "type": TriggerType.FORM_SUBMISSION,
                        "name": "Signup Form",
                        "criteria": {"form_name": "signup"}
                    }],
                    "actions": [
                        {
                            "type": ActionType.SEND_EMAIL,
                            "name": "Welcome Email",
                            "delay_minutes": 0,
                            "config": {
                                "goal": "Welcome and set expectations",
                                "ai_personalization": True
                            }
                        },
                        {
                            "type": ActionType.WAIT,
                            "name": "Wait 1 Day",
                            "config": {"wait_minutes": 1440}
                        },
                        {
                            "type": ActionType.AI_DECISION,
                            "name": "Engagement Check",
                            "config": {
                                "decision_type": "engagement_level",
                                "branches": ["high_engagement", "low_engagement"]
                            }
                        },
                        {
                            "type": ActionType.SEND_EMAIL,
                            "name": "Value Proposition Email",
                            "delay_minutes": 0,
                            "config": {
                                "goal": "Highlight key benefits",
                                "ai_content": True
                            }
                        }
                    ]
                }
            },
            {
                "name": "Lead Nurture - Law Firm",
                "category": "nurture",
                "industry": "legal",
                "description": "21-day nurture for legal services",
                "performance_score": 88,
                "workflow": {
                    "triggers": [{
                        "type": TriggerType.LEAD_SCORE,
                        "name": "MQL Threshold",
                        "criteria": {"min_score": 50}
                    }],
                    "actions": [
                        {
                            "type": ActionType.SEND_EMAIL,
                            "name": "Case Evaluation Offer",
                            "config": {
                                "goal": "Offer free consultation",
                                "urgency": "high"
                            }
                        },
                        {
                            "type": ActionType.WAIT,
                            "config": {"wait_minutes": 4320}  # 3 days
                        },
                        {
                            "type": ActionType.SEND_SMS,
                            "name": "Follow-up Text",
                            "conditions": {"email_not_opened": True},
                            "config": {
                                "message": "personalized_followup"
                            }
                        }
                    ]
                }
            },
            {
                "name": "Re-engagement Campaign",
                "category": "re-engagement",
                "description": "Win back inactive contacts with AI",
                "performance_score": 85,
                "workflow": {
                    "triggers": [{
                        "type": TriggerType.ENGAGEMENT,
                        "name": "Inactive 60 Days",
                        "criteria": {"days_inactive": 60}
                    }],
                    "actions": [
                        {
                            "type": ActionType.AI_DECISION,
                            "name": "Churn Risk Assessment",
                            "config": {
                                "assess": "churn_likelihood"
                            }
                        },
                        {
                            "type": ActionType.PERSONALIZE_CONTENT,
                            "name": "Generate Win-back Offer",
                            "config": {
                                "offer_type": "dynamic",
                                "based_on": "past_behavior"
                            }
                        },
                        {
                            "type": ActionType.SEND_EMAIL,
                            "name": "Personalized Win-back",
                            "config": {
                                "urgency": "medium",
                                "incentive": "ai_generated"
                            }
                        }
                    ]
                }
            },
            {
                "name": "AI-Powered Lead Scoring",
                "category": "scoring",
                "description": "Continuous lead scoring with actions",
                "performance_score": 94,
                "workflow": {
                    "triggers": [{
                        "type": TriggerType.PROPERTY_CHANGE,
                        "name": "Any Property Update",
                        "criteria": {"properties": ["any"]}
                    }],
                    "actions": [
                        {
                            "type": ActionType.SCORE_LEAD,
                            "name": "Recalculate Score",
                            "config": {
                                "model": "ai_predictive",
                                "factors": ["behavior", "demographics", "engagement"]
                            }
                        },
                        {
                            "type": ActionType.BRANCH,
                            "name": "Score Threshold Check",
                            "config": {
                                "conditions": [
                                    {"score": ">=80", "action": "notify_sales"},
                                    {"score": "50-79", "action": "continue_nurture"},
                                    {"score": "<50", "action": "long_term_nurture"}
                                ]
                            }
                        }
                    ]
                }
            }
        ]
        
        # Filter by category/industry if provided
        if category:
            templates = [t for t in templates if t.get('category') == category]
        if industry:
            templates = [t for t in templates if t.get('industry') == industry or not t.get('industry')]
        
        return templates
    
    # Analytics & Optimization
    
    async def analyze_workflow_performance(
        self,
        workflow_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Analyze workflow performance with AI insights"""
        
        # Get workflow
        result = await db.execute(
            select(Workflow).where(Workflow.id == workflow_id)
        )
        workflow = result.scalar_one_or_none()
        
        if not workflow:
            raise ValueError("Workflow not found")
        
        # Get enrollments
        enrollments_result = await db.execute(
            select(WorkflowEnrollment).where(WorkflowEnrollment.workflow_id == workflow_id)
        )
        enrollments = enrollments_result.scalars().all()
        
        # Calculate metrics
        total_enrolled = len(enrollments)
        completed = len([e for e in enrollments if e.status == EnrollmentStatus.COMPLETED])
        active = len([e for e in enrollments if e.status == EnrollmentStatus.ACTIVE])
        exited = len([e for e in enrollments if e.status == EnrollmentStatus.EXITED])
        
        # Performance metrics
        conversion_rate = (completed / total_enrolled * 100) if total_enrolled > 0 else 0
        avg_engagement = sum(e.engagement_score for e in enrollments) / len(enrollments) if enrollments else 0
        total_revenue = sum(e.revenue_attributed for e in enrollments)
        
        # Action performance
        action_stats = await self._analyze_action_performance(workflow_id, db)
        
        # AI insights
        insights = await self._generate_workflow_insights(
            workflow,
            enrollments,
            action_stats
        )
        
        # Optimization recommendations
        recommendations = await self._generate_optimization_recommendations(
            workflow,
            action_stats,
            insights
        )
        
        return {
            "workflow": {
                "id": str(workflow.id),
                "name": workflow.name,
                "status": workflow.status,
                "goal": workflow.goal
            },
            "performance": {
                "total_enrolled": total_enrolled,
                "completed": completed,
                "active": active,
                "exited": exited,
                "conversion_rate": conversion_rate,
                "avg_engagement": avg_engagement,
                "total_revenue": total_revenue,
                "roi": (total_revenue / (total_enrolled * 10)) * 100 if total_enrolled > 0 else 0  # Simplified
            },
            "action_performance": action_stats,
            "insights": insights,
            "recommendations": recommendations,
            "ai_score": workflow.ai_performance_score
        }
    
    async def _analyze_action_performance(
        self,
        workflow_id: str,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Analyze individual action performance"""
        
        result = await db.execute(
            select(WorkflowAction)
            .where(WorkflowAction.workflow_id == workflow_id)
            .order_by(WorkflowAction.position)
        )
        actions = result.scalars().all()
        
        action_stats = []
        
        for action in actions:
            success_rate = (action.success_count / action.times_executed * 100) if action.times_executed > 0 else 0
            
            stats = {
                "action_name": action.action_name,
                "action_type": action.action_type,
                "position": action.position,
                "executions": action.times_executed,
                "success_rate": success_rate,
                "error_rate": (action.error_count / action.times_executed * 100) if action.times_executed > 0 else 0,
                "avg_engagement": action.avg_engagement_rate
            }
            
            # Add specific metrics by type
            if action.action_type == ActionType.SEND_EMAIL:
                # Would get email-specific metrics
                stats["email_metrics"] = {
                    "open_rate": 25.5,  # Placeholder
                    "click_rate": 3.2
                }
            
            action_stats.append(stats)
        
        return action_stats
    
    # Helper methods
    
    async def _predict_conversion_likelihood(
        self,
        contact: Contact,
        workflow_id: str,
        db: AsyncSession
    ) -> float:
        """Predict likelihood of contact converting in workflow"""
        
        # Base likelihood on contact attributes
        likelihood = 50.0
        
        # Lead score factor
        if contact.lead_score > 70:
            likelihood += 20
        elif contact.lead_score > 50:
            likelihood += 10
        
        # Engagement factor
        if contact.engagement_score > 70:
            likelihood += 15
        elif contact.engagement_score > 40:
            likelihood += 5
        
        # Past behavior
        if contact.total_revenue > 0:
            likelihood += 15  # Previous customer
        
        # Propensity score
        if contact.propensity_to_buy > 70:
            likelihood += 10
        
        return min(95, likelihood)
    
    async def _predict_propensity(
        self,
        contact: Contact,
        db: AsyncSession
    ) -> float:
        """Predict contact's propensity to buy"""
        
        propensity = 20.0
        
        # Lifecycle stage
        stage_scores = {
            'customer': 80,
            'sql': 60,
            'mql': 40,
            'lead': 25,
            'subscriber': 15
        }
        propensity = stage_scores.get(contact.lifecycle_stage, 20)
        
        # Engagement signals
        if contact.total_emails_clicked > 5:
            propensity += 20
        elif contact.total_emails_opened > 10:
            propensity += 10
        
        # Recency
        if contact.last_activity_at:
            days_since = (datetime.utcnow() - contact.last_activity_at).days
            if days_since < 7:
                propensity += 15
            elif days_since < 30:
                propensity += 5
        
        return min(95, propensity)
    
    async def _determine_best_channel(
        self,
        contact: Contact,
        db: AsyncSession
    ) -> str:
        """Determine best communication channel for contact"""
        
        # Check opt-in status
        channels = []
        if contact.email_opted_in and contact.email:
            channels.append('email')
        if contact.sms_opted_in and contact.phone:
            channels.append('sms')
        
        if not channels:
            return 'email'  # Default
        
        # Check past engagement (simplified)
        # In production, would analyze actual engagement data
        if contact.total_emails_clicked > 0:
            return 'email'
        
        return channels[0]
    
    async def _calculate_best_send_time(
        self,
        contact: Contact,
        db: AsyncSession
    ) -> str:
        """Calculate optimal send time for contact"""
        
        # Simplified - in production would analyze actual open times
        # Default to common optimal times
        optimal_times = [
            "9:00 AM",
            "12:00 PM",
            "5:00 PM",
            "7:00 PM"
        ]
        
        # Use contact's timezone if available
        timezone = contact.properties.get('timezone', 'UTC')
        
        return f"{optimal_times[1]} {timezone}"
    
    async def _should_execute_action(
        self,
        action: WorkflowAction,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> bool:
        """Check if action should be executed based on conditions"""
        
        if not action.conditions:
            return True
        
        # Get contact
        result = await db.execute(
            select(Contact).where(Contact.id == enrollment.contact_id)
        )
        contact = result.scalar_one_or_none()
        
        if not contact:
            return False
        
        # Evaluate conditions (simplified)
        for field, condition in action.conditions.items():
            if field == 'lead_score':
                if not self._evaluate_condition(contact.lead_score, condition):
                    return False
            elif field == 'lifecycle_stage':
                if contact.lifecycle_stage != condition:
                    return False
            # Add more condition types as needed
        
        return True
    
    def _evaluate_condition(self, value: Any, condition: Any) -> bool:
        """Evaluate a single condition"""
        
        if isinstance(condition, dict):
            operator = condition.get('operator', '=')
            target = condition.get('value')
            
            if operator == '>':
                return value > target
            elif operator == '>=':
                return value >= target
            elif operator == '<':
                return value < target
            elif operator == '<=':
                return value <= target
            elif operator == '!=':
                return value != target
        
        return value == condition
    
    async def _generate_workflow_insights(
        self,
        workflow: Workflow,
        enrollments: List[WorkflowEnrollment],
        action_stats: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate AI insights about workflow performance"""
        
        insights = []
        
        # Completion rate insight
        if enrollments:
            completion_rate = len([e for e in enrollments if e.status == EnrollmentStatus.COMPLETED]) / len(enrollments) * 100
            
            if completion_rate < 50:
                insights.append(f"Low completion rate ({completion_rate:.1f}%) - consider shortening workflow")
            elif completion_rate > 80:
                insights.append(f"Excellent completion rate ({completion_rate:.1f}%) - workflow is well-optimized")
        
        # Engagement insight
        avg_engagement = sum(e.engagement_score for e in enrollments) / len(enrollments) if enrollments else 0
        if avg_engagement < 40:
            insights.append("Low engagement scores - content may need improvement")
        
        # Revenue insight
        revenue_generating = [e for e in enrollments if e.revenue_attributed > 0]
        if revenue_generating:
            avg_revenue = sum(e.revenue_attributed for e in revenue_generating) / len(revenue_generating)
            insights.append(f"Average revenue per converting contact: ${avg_revenue:.2f}")
        
        # Action insights
        for stats in action_stats:
            if stats['error_rate'] > 10:
                insights.append(f"{stats['action_name']} has high error rate ({stats['error_rate']:.1f}%)")
        
        return insights
    
    async def _generate_optimization_recommendations(
        self,
        workflow: Workflow,
        action_stats: List[Dict[str, Any]],
        insights: List[str]
    ) -> List[Dict[str, Any]]:
        """Generate AI-powered optimization recommendations"""
        
        recommendations = []
        
        # Timing optimization
        if workflow.ai_timing_optimization:
            recommendations.append({
                "type": "timing",
                "priority": "high",
                "recommendation": "Enable AI send-time optimization for 15-20% higher open rates",
                "impact": "Increase engagement by personalizing delivery times"
            })
        
        # Content personalization
        email_actions = [a for a in action_stats if a['action_type'] == ActionType.SEND_EMAIL]
        if email_actions and any(a['avg_engagement'] < 20 for a in email_actions):
            recommendations.append({
                "type": "content",
                "priority": "high",
                "recommendation": "Implement AI content generation for underperforming emails",
                "impact": "Boost engagement rates by 30-40%"
            })
        
        # Workflow length
        if len(action_stats) > 10:
            recommendations.append({
                "type": "structure",
                "priority": "medium",
                "recommendation": "Consider shortening workflow to 7-8 steps",
                "impact": "Reduce drop-off rate by 25%"
            })
        
        # AI decision points
        branch_actions = [a for a in action_stats if a['action_type'] == ActionType.BRANCH]
        if len(branch_actions) < 2:
            recommendations.append({
                "type": "intelligence",
                "priority": "medium",
                "recommendation": "Add AI decision branches for personalized paths",
                "impact": "Increase conversion rate by 20-30%"
            })
        
        return recommendations
    
    async def _complete_enrollment(
        self,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> None:
        """Complete workflow enrollment"""
        
        enrollment.status = EnrollmentStatus.COMPLETED
        enrollment.completed_at = datetime.utcnow()
        
        # Update workflow stats
        workflow_result = await db.execute(
            select(Workflow).where(Workflow.id == enrollment.workflow_id)
        )
        workflow = workflow_result.scalar_one_or_none()
        
        if workflow:
            workflow.currently_active -= 1
            workflow.total_completed += 1
            
            # Update conversion rate
            if workflow.total_enrolled > 0:
                workflow.conversion_rate = (workflow.total_completed / workflow.total_enrolled) * 100
        
        await db.commit()
    
    async def _get_next_delay(
        self,
        action: WorkflowAction,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> int:
        """Get delay before next action (in minutes)"""
        
        base_delay = action.delay_minutes or 0
        
        # AI timing optimization
        if action.ai_timing_optimization:
            # Get contact
            result = await db.execute(
                select(Contact).where(Contact.id == enrollment.contact_id)
            )
            contact = result.scalar_one_or_none()
            
            if contact and contact.best_send_time:
                # Calculate optimal delay based on send time
                # Simplified - in production would be more sophisticated
                return base_delay
        
        return base_delay
    
    async def _ai_branch_decision(
        self,
        branch: WorkflowBranch,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> str:
        """Make AI-powered branch decision"""
        
        # Get contact
        result = await db.execute(
            select(Contact).where(Contact.id == enrollment.contact_id)
        )
        contact = result.scalar_one_or_none()
        
        if not contact:
            return branch.actions[0].id if branch.actions else None
        
        # Prepare context for AI
        context = {
            "contact": {
                "lead_score": contact.lead_score,
                "engagement_score": contact.engagement_score,
                "lifecycle_stage": contact.lifecycle_stage,
                "propensity_to_buy": contact.propensity_to_buy,
                "interests": contact.interests
            },
            "enrollment": {
                "actions_completed": enrollment.actions_completed,
                "emails_opened": enrollment.emails_opened,
                "engagement_score": enrollment.engagement_score
            },
            "branch_criteria": branch.ai_criteria
        }
        
        prompt = f"""
        Make a branch decision for this marketing automation workflow:
        
        Contact Context: {json.dumps(context['contact'], indent=2)}
        Enrollment Progress: {json.dumps(context['enrollment'], indent=2)}
        Decision Criteria: {json.dumps(context['branch_criteria'], indent=2)}
        
        Available Branches:
        {json.dumps([{"id": str(a.id), "name": a.action_name} for a in branch.actions], indent=2)}
        
        Return the ID of the best branch based on likelihood to achieve workflow goal.
        Consider engagement, propensity, and stage. Return only the ID.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a marketing automation expert making data-driven decisions."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=50
        )
        
        # Extract ID from response
        branch_id = response.choices[0].message.content.strip()
        
        # Update branch stats
        branch.times_evaluated += 1
        
        return branch_id
    
    async def _extract_interests(
        self,
        contact: Contact,
        db: AsyncSession
    ) -> List[str]:
        """Extract interests from contact activities"""
        
        # Get recent activities
        result = await db.execute(
            select(ContactActivity)
            .where(ContactActivity.contact_id == contact.id)
            .order_by(ContactActivity.occurred_at.desc())
            .limit(50)
        )
        activities = result.scalars().all()
        
        # Extract patterns (simplified)
        interests = set()
        
        for activity in activities:
            if activity.activity_type == 'page_view':
                # Extract topic from URL
                url = activity.activity_data.get('url', '')
                if 'blog' in url:
                    # Would parse actual blog topics
                    interests.add('content_marketing')
                elif 'pricing' in url:
                    interests.add('purchase_intent')
                elif 'features' in url:
                    interests.add('product_research')
        
        return list(interests)
    
    async def _calculate_engagement_score(
        self,
        contact: Contact,
        db: AsyncSession
    ) -> float:
        """Calculate contact engagement score"""
        
        score = 0.0
        
        # Email engagement
        if contact.total_emails_sent > 0:
            open_rate = contact.total_emails_opened / contact.total_emails_sent
            click_rate = contact.total_emails_clicked / contact.total_emails_sent
            
            score += open_rate * 40  # 40 points max for opens
            score += click_rate * 60  # 60 points max for clicks
        
        # Recency boost
        if contact.last_activity_at:
            days_since = (datetime.utcnow() - contact.last_activity_at).days
            if days_since < 7:
                score = min(100, score * 1.2)  # 20% boost
            elif days_since < 30:
                score = min(100, score * 1.1)  # 10% boost
            elif days_since > 90:
                score = score * 0.5  # 50% penalty
        
        return min(100, score)
    
    async def _personalize_email(
        self,
        email_content: Dict[str, Any],
        contact: Contact,
        enrollment: WorkflowEnrollment
    ) -> Dict[str, Any]:
        """Apply AI personalization to email content"""
        
        # Personalize subject line
        email_content['subject'] = email_content['subject'].replace(
            '{first_name}',
            contact.first_name or 'there'
        )
        
        # AI-powered content variations
        if contact.interests:
            # Adjust content based on interests
            interest_focus = contact.interests[0] if contact.interests else 'general'
            
            prompt = f"""
            Personalize this email content for a contact interested in {interest_focus}:
            
            Original: {email_content['html_body'][:500]}
            
            Make it more relevant to their interest while maintaining the core message.
            Keep the same structure and length.
            """
            
            response = await self.client.chat.completions.create(
                model="gpt-4-turbo",
                messages=[
                    {"role": "system", "content": "You are an email personalization expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            email_content['html_body'] = response.choices[0].message.content
        
        return email_content
    
    async def _get_optimal_send_time(
        self,
        contact: Contact
    ) -> datetime:
        """Get optimal send time for contact"""
        
        # Use contact's best send time if available
        if contact.best_send_time:
            # Parse time string (simplified)
            hour = 9  # Default to 9 AM
            try:
                time_parts = contact.best_send_time.split(':')
                hour = int(time_parts[0])
            except:
                pass
            
            # Calculate next occurrence of this time
            now = datetime.utcnow()
            send_time = now.replace(hour=hour, minute=0, second=0, microsecond=0)
            
            if send_time <= now:
                # Move to tomorrow
                send_time += timedelta(days=1)
            
            return send_time
        
        # Default to next business hour
        return datetime.utcnow() + timedelta(hours=1)
    
    async def _execute_sms_action(
        self,
        action: WorkflowAction,
        contact: Contact,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Execute SMS sending action"""
        
        config = action.config
        
        # Generate message
        message = config.get('message', 'Default message')
        
        # Personalize
        message = message.replace('{first_name}', contact.first_name or 'there')
        
        # Send SMS (would use messaging service)
        result = {
            'sms_id': str(uuid.uuid4()),
            'sent_to': contact.phone,
            'message': message[:160],  # SMS length limit
            'status': 'sent'
        }
        
        # Log activity
        activity = ContactActivity(
            contact_id=contact.id,
            activity_type='sms_sent',
            activity_data=result,
            source='workflow',
            source_id=action.id
        )
        db.add(activity)
        
        return result
    
    async def _execute_property_update(
        self,
        action: WorkflowAction,
        contact: Contact,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Execute property update action"""
        
        config = action.config
        updates = config.get('updates', {})
        
        for field, value in updates.items():
            if hasattr(contact, field):
                # Direct field update
                setattr(contact, field, value)
            else:
                # Custom property
                contact.properties[field] = value
        
        # Special updates
        if 'lifecycle_stage' in updates:
            # Log stage change
            activity = ContactActivity(
                contact_id=contact.id,
                activity_type='lifecycle_stage_change',
                activity_data={
                    'from': contact.lifecycle_stage,
                    'to': updates['lifecycle_stage']
                },
                source='workflow',
                source_id=action.id
            )
            db.add(activity)
        
        contact.updated_at = datetime.utcnow()
        
        return {
            'updated_fields': list(updates.keys()),
            'status': 'success'
        }
    
    async def _execute_ai_decision(
        self,
        action: WorkflowAction,
        contact: Contact,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Execute AI decision action"""
        
        config = action.config
        decision_type = config.get('decision_type', 'next_best_action')
        
        if decision_type == 'next_best_action':
            # Determine next best action for contact
            nba = await self._determine_next_best_action(contact, enrollment, db)
            result = {'decision': 'next_best_action', 'recommendation': nba}
        
        elif decision_type == 'engagement_level':
            # Assess engagement level
            if contact.engagement_score > 70:
                result = {'decision': 'high_engagement', 'score': contact.engagement_score}
            elif contact.engagement_score > 40:
                result = {'decision': 'medium_engagement', 'score': contact.engagement_score}
            else:
                result = {'decision': 'low_engagement', 'score': contact.engagement_score}
        
        elif decision_type == 'churn_risk':
            # Assess churn risk
            churn_risk = await self._assess_churn_risk(contact, db)
            result = {'decision': 'churn_risk', 'risk_level': churn_risk}
        
        else:
            result = {'decision': 'unknown', 'status': 'success'}
        
        return result
    
    async def _determine_next_best_action(
        self,
        contact: Contact,
        enrollment: WorkflowEnrollment,
        db: AsyncSession
    ) -> str:
        """Determine next best action for contact"""
        
        # Based on contact state
        if contact.lifecycle_stage == 'mql' and contact.lead_score > 70:
            return "Schedule sales call"
        elif contact.engagement_score < 30:
            return "Send re-engagement content"
        elif contact.propensity_to_buy > 80:
            return "Send special offer"
        else:
            return "Continue nurture sequence"
    
    async def _assess_churn_risk(
        self,
        contact: Contact,
        db: AsyncSession
    ) -> str:
        """Assess contact churn risk"""
        
        risk_score = 0
        
        # Engagement decay
        if contact.engagement_score < 20:
            risk_score += 40
        elif contact.engagement_score < 40:
            risk_score += 20
        
        # Inactivity
        if contact.last_activity_at:
            days_inactive = (datetime.utcnow() - contact.last_activity_at).days
            if days_inactive > 60:
                risk_score += 30
            elif days_inactive > 30:
                risk_score += 15
        
        # Email engagement
        if contact.total_emails_sent > 5 and contact.total_emails_opened == 0:
            risk_score += 25
        
        if risk_score > 60:
            return "high"
        elif risk_score > 30:
            return "medium"
        else:
            return "low"
    
    async def _update_list_membership(
        self,
        contact_list: ContactList,
        db: AsyncSession
    ) -> None:
        """Update dynamic list membership based on criteria"""
        
        if not contact_list.is_dynamic:
            return
        
        # Get all contacts in workspace
        result = await db.execute(
            select(Contact).where(Contact.workspace_id == contact_list.workspace_id)
        )
        contacts = result.scalars().all()
        
        # Clear existing membership for dynamic list
        await db.execute(
            select(ListMembership).where(ListMembership.list_id == contact_list.id).delete()
        )
        
        # Evaluate criteria for each contact
        members_added = 0
        for contact in contacts:
            if self._evaluate_list_criteria(contact, contact_list.criteria):
                membership = ListMembership(
                    list_id=contact_list.id,
                    contact_id=contact.id,
                    added_by='dynamic_update'
                )
                db.add(membership)
                members_added += 1
        
        contact_list.total_contacts = members_added
        await db.commit()
    
    def _evaluate_list_criteria(
        self,
        contact: Contact,
        criteria: Dict[str, Any]
    ) -> bool:
        """Evaluate if contact meets list criteria"""
        
        for field, condition in criteria.items():
            value = getattr(contact, field, contact.properties.get(field))
            
            if not self._evaluate_condition(value, condition):
                return False
        
        return True
    
    async def _predict_ltv(
        self,
        contact: Contact,
        db: AsyncSession
    ) -> float:
        """Predict customer lifetime value"""
        
        # Base on current value and behavior
        base_ltv = contact.total_revenue
        
        # Multiply by expected repeat rate
        if contact.lifecycle_stage == 'customer':
            # Existing customer likely to buy again
            multiplier = 3.5
        elif contact.propensity_to_buy > 70:
            multiplier = 2.0
        elif contact.propensity_to_buy > 40:
            multiplier = 1.2
        else:
            multiplier = 0.5
        
        predicted = base_ltv * multiplier
        
        # Add potential based on engagement
        if contact.engagement_score > 70:
            predicted *= 1.3
        elif contact.engagement_score > 40:
            predicted *= 1.1
        
        return predicted
    
    async def _get_email_template(
        self,
        template_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Get email template (placeholder)"""
        
        # In production, would fetch from email templates table
        return {
            'subject': 'Template Subject',
            'preview': 'Preview text',
            'html_body': '<html>Template body</html>',
            'text_body': 'Template body'
        }
    
    async def _recommend_workflow_path(
        self,
        contact: Contact,
        workflow_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Recommend optimal workflow path for contact"""
        
        # Get workflow details
        result = await db.execute(
            select(Workflow).where(Workflow.id == workflow_id)
        )
        workflow = result.scalar_one_or_none()
        
        if not workflow:
            return {}
        
        # Build recommendations based on contact profile
        recommendations = {
            'skip_steps': [],
            'emphasize_steps': [],
            'timing_adjustments': {}
        }
        
        # High-value contacts get expedited path
        if contact.predicted_ltv > 5000 or contact.lifecycle_stage == 'sql':
            recommendations['skip_steps'] = ['nurture_email_2', 'nurture_email_3']
            recommendations['emphasize_steps'] = ['demo_offer', 'consultation_booking']
            recommendations['timing_adjustments'] = {'all': 'accelerate_50_percent'}
        
        # Low engagement needs more nurturing
        elif contact.engagement_score < 30:
            recommendations['emphasize_steps'] = ['value_proposition', 'social_proof']
            recommendations['timing_adjustments'] = {'emails': 'space_out_more'}
        
        return recommendations