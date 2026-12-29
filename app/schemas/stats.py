from pydantic import BaseModel


class Stats(BaseModel):
    books_by_status: dict[str, int]
    total_minutes: int
    total_pages_read: int
    days_with_reading: int
    average_rating: float | None
