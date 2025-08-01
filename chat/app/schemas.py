from pydantic import BaseModel,Field
from typing import List
from uuid import UUID
import uuid


class RoomBase(BaseModel):
    id: UUID = Field(default_factory=uuid.uuid4)

    title: str
    is_active: bool
    state: bool
    members: List[UUID]

class RoomCreate(RoomBase):
    pass

class Room(RoomBase):
    id: UUID

    class Config:
        orm_mode = True
