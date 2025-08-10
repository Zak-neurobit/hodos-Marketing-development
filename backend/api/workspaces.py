from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import re

from core.database import get_db
from models import User, Workspace, WorkspaceMember, WorkspaceRole
from .auth import get_current_user

router = APIRouter()


class WorkspaceCreate(BaseModel):
    name: str


class WorkspaceResponse(BaseModel):
    id: str
    name: str
    slug: str
    owner_id: str
    member_count: int


class WorkspaceMemberResponse(BaseModel):
    id: str
    user_id: str
    email: str
    full_name: str
    role: WorkspaceRole


def generate_slug(name: str) -> str:
    slug = re.sub(r'[^\w\s-]', '', name.lower())
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug


@router.post("/", response_model=WorkspaceResponse)
async def create_workspace(
    workspace_data: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Generate unique slug
    base_slug = generate_slug(workspace_data.name)
    slug = base_slug
    counter = 1
    
    while True:
        result = await db.execute(select(Workspace).where(Workspace.slug == slug))
        if not result.scalar_one_or_none():
            break
        slug = f"{base_slug}-{counter}"
        counter += 1
    
    # Create workspace
    workspace = Workspace(
        name=workspace_data.name,
        slug=slug,
        owner_id=current_user.id
    )
    db.add(workspace)
    
    # Add owner as member
    member = WorkspaceMember(
        workspace=workspace,
        user_id=current_user.id,
        role=WorkspaceRole.OWNER
    )
    db.add(member)
    
    await db.commit()
    await db.refresh(workspace)
    
    return WorkspaceResponse(
        id=str(workspace.id),
        name=workspace.name,
        slug=workspace.slug,
        owner_id=str(workspace.owner_id),
        member_count=1
    )


@router.get("/", response_model=List[WorkspaceResponse])
async def list_workspaces(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Get workspaces where user is a member
    result = await db.execute(
        select(Workspace)
        .join(WorkspaceMember)
        .where(WorkspaceMember.user_id == current_user.id)
    )
    workspaces = result.scalars().all()
    
    return [
        WorkspaceResponse(
            id=str(workspace.id),
            name=workspace.name,
            slug=workspace.slug,
            owner_id=str(workspace.owner_id),
            member_count=len(workspace.members)
        )
        for workspace in workspaces
    ]


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Check if user has access
    result = await db.execute(
        select(Workspace)
        .join(WorkspaceMember)
        .where(
            Workspace.id == workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    return WorkspaceResponse(
        id=str(workspace.id),
        name=workspace.name,
        slug=workspace.slug,
        owner_id=str(workspace.owner_id),
        member_count=len(workspace.members)
    )


@router.get("/{workspace_id}/members", response_model=List[WorkspaceMemberResponse])
async def list_workspace_members(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Check if user has access
    result = await db.execute(
        select(WorkspaceMember)
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get all members
    result = await db.execute(
        select(WorkspaceMember, User)
        .join(User)
        .where(WorkspaceMember.workspace_id == workspace_id)
    )
    members = result.all()
    
    return [
        WorkspaceMemberResponse(
            id=str(member.id),
            user_id=str(user.id),
            email=user.email,
            full_name=user.full_name or "",
            role=member.role
        )
        for member, user in members
    ]