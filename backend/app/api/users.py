from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File as UploadParam
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.schemas.user import UserProfile, UserTechniqueProfile, UserUpdate
from app.services.user import UserService
from app.api.deps import get_current_user_id
from app.models.user import File as StoredFile, User
from app.ws.manager import manager

router = APIRouter(prefix="/users", tags=["users"])
files_router = APIRouter(prefix="/files", tags=["files"])

UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads" / "avatars"
ALLOWED_AVATAR_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}
MAX_AVATAR_BYTES = 2 * 1024 * 1024


@router.get("/online")
async def list_online_users(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """List currently connected users that can receive realtime invites."""
    online_ids = manager.get_connected_user_ids()
    if not online_ids:
        return []

    stmt = (
        select(User)
        .where(
            User.id.in_(online_ids),
            User.id != user_id,
            User.is_active == True
        )
        .order_by(User.username.asc())
    )
    result = await db.execute(stmt)
    return [
        {"id": user.id, "username": user.username, "email": user.email}
        for user in result.scalars().all()
    ]


@router.get("/me", response_model=UserProfile)
async def get_current_user(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's profile."""
    service = UserService(db)
    profile = await service.get_user_profile(user_id)
    
    if not profile:
        raise HTTPException(status_code=404, detail="User not found")
    
    return profile


@router.get("/me/technique", response_model=UserTechniqueProfile)
async def get_current_user_technique(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's compact poker style profile."""
    service = UserService(db)
    return await service.get_technique_profile(user_id)


@router.patch("/me", response_model=UserProfile)
async def update_current_user(
    payload: UserUpdate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Update current user's profile."""
    service = UserService(db)
    user = await service.update_user(
        user_id,
        username=payload.username,
        bio=payload.bio
    )
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return await service.get_user_profile(user.id)


@router.post("/me/avatar", response_model=UserProfile)
async def upload_current_user_avatar(
    avatar: UploadFile = UploadParam(...),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Upload and set the current user's display avatar."""
    suffix = ALLOWED_AVATAR_TYPES.get(avatar.content_type or "")
    if suffix is None:
        raise HTTPException(status_code=400, detail="Only jpg, png, webp or gif avatars are supported")

    content = await avatar.read()
    if not content:
        raise HTTPException(status_code=400, detail="Avatar file is empty")
    if len(content) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=400, detail="Avatar must be smaller than 2MB")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{user_id}_{uuid4().hex}{suffix}"
    file_path = UPLOAD_DIR / stored_filename
    file_path.write_bytes(content)

    stored_file = StoredFile(
        user_id=user_id,
        original_filename=avatar.filename or stored_filename,
        stored_filename=stored_filename,
        file_path=str(file_path),
        mime_type=avatar.content_type or "application/octet-stream",
        file_size_bytes=len(content),
    )
    db.add(stored_file)
    await db.flush()

    service = UserService(db)
    await service.update_avatar(user_id, stored_file.id)
    return await service.get_user_profile(user_id)


@router.get("/{user_id}", response_model=UserProfile)
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get a user's public profile."""
    service = UserService(db)
    profile = await service.get_user_profile(user_id)
    
    if not profile:
        raise HTTPException(status_code=404, detail="User not found")
    
    return profile


@files_router.get("/{file_id}")
async def get_file(
    file_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Serve uploaded user files."""
    stored_file = await db.get(StoredFile, file_id)
    if stored_file is None:
        raise HTTPException(status_code=404, detail="File not found")

    path = Path(stored_file.file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(path, media_type=stored_file.mime_type)
