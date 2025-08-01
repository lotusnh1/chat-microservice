# app/models.py


from sqlalchemy import Column, String, Boolean, Table, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import declarative_base
import uuid

Base = declarative_base()

class Room(Base):
    __tablename__ = "rooms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    state = Column(Boolean, default=True)
    members = Column(ARRAY(UUID(as_uuid=True)))

