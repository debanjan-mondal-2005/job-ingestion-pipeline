from datetime import datetime
from pydantic import BaseModel, HttpUrl

class Job(BaseModel):
    title: str
    company: str
    location: str | None = None
    description: str | None = None
    url: HttpUrl
    source: str
    published_at: datetime | None = None