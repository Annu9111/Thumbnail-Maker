from datetime import datetime,timezone
from typing import Optional
from uuid import uuid4
from sqlmodel import SQLModel, Field,Relationship

def _uuid() ->str:
    return str(uuid4()) 

def _now() ->datetime:
    return datetime.now(timezone.utc)

class Thumbnail(SQLModel, table=True):
    id: str = Field(default_factory = _uuid, primary_key = True)
    