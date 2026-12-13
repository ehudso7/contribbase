from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class ContributionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    content: str = Field(..., min_length=10)
    category: str = Field(..., min_length=2, max_length=100)
    contributor: Optional[str] = Field(default="anonymous", max_length=100)


class ContributionResponse(BaseModel):
    id: int
    title: str
    content: str
    category: str
    contributor: str
    upvotes: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UpvoteResponse(BaseModel):
    id: int
    upvotes: int
    message: str
