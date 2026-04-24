from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.ai_character import AICharacter
from app.schemas.ai import AICharacterResponse
from app.services.ai_catalog import material_avatar_url, material_portrait_url, sync_material_ai_catalog

router = APIRouter(prefix="/ai", tags=["ai"])


def _serialize(ai: AICharacter) -> AICharacterResponse:
    return AICharacterResponse(
        id=ai.id,
        code=ai.code,
        name=ai.name,
        title=ai.title,
        rarity=ai.rarity,
        description=ai.description,
        personality_tags=ai.personality_tags or [],
        strategy_profile=ai.strategy_profile or {},
        rating=ai.rating,
        chips=ai.chips,
        total_games=ai.total_games,
        wins=ai.wins,
        difficulty=ai.difficulty,
        avatar_url=material_avatar_url(ai.name),
        portrait_url=material_portrait_url(ai.name),
    )


@router.get("", response_model=list[AICharacterResponse])
async def list_ai(db: AsyncSession = Depends(get_db)):
    await sync_material_ai_catalog(db)
    ais = list((await db.execute(select(AICharacter).where(AICharacter.enabled == True).order_by(AICharacter.difficulty.desc(), AICharacter.name.asc()))).scalars().all())
    return [_serialize(ai) for ai in ais]


@router.get("/{ai_id}", response_model=AICharacterResponse)
async def get_ai(ai_id: int, db: AsyncSession = Depends(get_db)):
    await sync_material_ai_catalog(db)
    ai = (await db.execute(select(AICharacter).where(AICharacter.id == ai_id, AICharacter.enabled == True))).scalar_one_or_none()
    if ai is None:
        raise HTTPException(status_code=404, detail="AI not found")
    return _serialize(ai)
