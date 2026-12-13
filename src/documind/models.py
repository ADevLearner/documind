from datetime import datetime
from pydantic import BaseModel, Field

class DocumentIn(BaseModel):
    title: str = Field(min_length=1)
    text: str

class Document(DocumentIn):
    id: int
    created_at: datetime
