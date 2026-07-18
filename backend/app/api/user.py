"""User API endpoints."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.models import get_db
from app.schemas.user import UserProfileInput, UserProfileResponse

router = APIRouter()


@router.post("/user/profile", response_model=UserProfileResponse)
async def create_or_update_profile(
    profile_input: UserProfileInput,
    user_id: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Create or update user profile."""
    uid = user_id or str(uuid.uuid4())

    # Ensure user exists
    existing_user = await db.execute(text("SELECT id FROM users WHERE id = :uid"), {"uid": uid})
    if not existing_user.fetchone():
        await db.execute(
            text("INSERT INTO users (id, nickname) VALUES (:uid, :name)"),
            {"uid": uid, "name": "新用户"}
        )
        await db.commit()

    # Check existing profile
    existing = await db.execute(
        text("SELECT * FROM user_profiles WHERE user_id = :uid"), {"uid": uid}
    )
    profile_row = existing.fetchone()

    data = profile_input.model_dump()

    if profile_row:
        # Update
        set_clauses = ", ".join(f"{k} = :{k}" for k in data)
        await db.execute(
            text(f"UPDATE user_profiles SET {set_clauses} WHERE user_id = :uid"),
            {**data, "uid": uid}
        )
    else:
        # Create
        pid = str(uuid.uuid4())
        columns = ", ".join(data.keys())
        placeholders = ", ".join(f":{k}" for k in data)
        await db.execute(
            text(f"INSERT INTO user_profiles (id, user_id, {columns}) VALUES (:pid, :uid, {placeholders})"),
            {"pid": pid, "uid": uid, **data}
        )

    await db.commit()

    # Fetch and return
    result = await db.execute(
        text("SELECT * FROM user_profiles WHERE user_id = :uid"), {"uid": uid}
    )
    row = result.fetchone()
    return dict(row._mapping)


@router.get("/user/profile", response_model=UserProfileResponse)
async def get_profile(
    user_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get user profile."""
    result = await db.execute(
        text("SELECT * FROM user_profiles WHERE user_id = :uid"), {"uid": user_id}
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="用户画像不存在，请先创建")
    return dict(row._mapping)


@router.get("/user/profile/template")
async def get_profile_template():
    """Get a template guide for filling in the user profile."""
    return {
        "message": "请测量并填写以下身体数据，数据越完整，尺码推荐越准确",
        "fields": {
            "必填": ["height_cm (身高)", "weight_kg (体重)"],
            "服装推荐": ["bust_cm (胸围)", "waist_cm (腰围)", "hip_cm (臀围)",
                        "shoulder_cm (肩宽)", "fit_preference (宽松/修身/正常)"],
            "饰品推荐": ["ring_size (戒指圈号)", "wrist_cm (手腕围)", "neck_cm (颈围)",
                        "metal_allergy (是否金属过敏)"],
            "鞋类推荐": ["shoe_size (鞋码)"],
        },
    }
