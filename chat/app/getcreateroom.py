

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models import Room
from app.schemas import RoomCreate





async def create_room(db: AsyncSession, item: RoomCreate):
    db_item = Room(**item.dict())
    db.add(db_item)
    await db.commit()
    await db.refresh(db_item)
    return db_item

async def get_items(db: AsyncSession):
    result = await db.execute(select(Room))
    return result.scalars().all()
