from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.character_seed_data import CHARACTER_SEED_DATA
from app.models.ai_character import AICharacter


ROOT_DIR = Path(__file__).resolve().parents[3]
MATERIAL_DIR = ROOT_DIR / "material"
STRATEGY_FILE = MATERIAL_DIR / "策略.txt"


def _load_strategy_map() -> dict[str, str]:
    if not STRATEGY_FILE.exists():
        return {}

    strategy_map: dict[str, str] = {}
    for raw_line in STRATEGY_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or "：" not in line:
            continue
        name, summary = line.split("：", 1)
        strategy_map[name.strip()] = summary.strip()
    return strategy_map


def _seed_map() -> dict[str, dict]:
    return {item["name"]: item for item in CHARACTER_SEED_DATA}


def _build_asset_url(character_name: str, suffix: str) -> str | None:
    char_dir = MATERIAL_DIR / character_name
    if not char_dir.exists():
        return None

    matches = list(char_dir.glob(f"*_{suffix}.png"))
    if not matches:
        return None

    relative = matches[0].relative_to(MATERIAL_DIR)
    encoded = "/".join(quote(part) for part in relative.parts)
    return f"/material-assets/{encoded}"


def _difficulty_from_summary(summary: str) -> int:
    if "Boss" in summary or "最难" in summary or "最优策略" in summary:
        return 9
    if "疯狂" in summary or "All-in" in summary or "欺负" in summary:
        return 7
    if "稳健" in summary or "严格" in summary:
        return 6
    return 5


def _tags_from_summary(summary: str) -> list[str]:
    tags: list[str] = []
    mapping = {
        "激进": ["疯狂", "All-in", "大额", "再加注", "加注"],
        "稳健": ["稳健", "严格", "标准", "中规中矩"],
        "诈唬": ["诈唬", "欺负", "偷取盲注"],
        "跟注站": ["跟注", "看底牌", "不离不弃"],
        "慢打": ["慢打", "一味跟注", "河牌圈"],
    }
    for tag, keywords in mapping.items():
        if any(keyword in summary for keyword in keywords):
            tags.append(tag)
    return tags or ["风格化"]


async def sync_material_ai_catalog(db: AsyncSession) -> int:
    if not MATERIAL_DIR.exists():
        return 0

    strategy_map = _load_strategy_map()
    seed_data = _seed_map()
    synced = 0

    for char_dir in sorted((path for path in MATERIAL_DIR.iterdir() if path.is_dir()), key=lambda path: path.name):
        name = char_dir.name
        seed = seed_data.get(name, {})
        summary = strategy_map.get(name, seed.get("description", f"{name} 的牌桌风格尚未写入。"))
        code = seed.get("code", name)

        stmt = select(AICharacter).where(AICharacter.code == code)
        existing = (await db.execute(stmt)).scalar_one_or_none()

        payload = {
            "code": code,
            "name": name,
            "title": seed.get("title", "策略角色"),
            "rarity": str(seed.get("rarity", "5")),
            "description": summary,
            "world_view": seed.get("world_view", "提瓦特牌桌"),
            "personality_tags": seed.get("personality_tags") or _tags_from_summary(summary),
            "speech_style": seed.get("speech_style", {}),
            "strategy_profile": seed.get("strategy_profile", {"personality": "balanced", "summary": summary}),
            "difficulty": seed.get("difficulty", _difficulty_from_summary(summary)),
            "enabled": True,
        }

        if existing is None:
            db.add(AICharacter(**payload))
        else:
            for key, value in payload.items():
                setattr(existing, key, value)
        synced += 1

    await db.commit()
    return synced


def material_avatar_url(character_name: str) -> str | None:
    return _build_asset_url(character_name, "头像")


def material_portrait_url(character_name: str) -> str | None:
    return _build_asset_url(character_name, "展示")
