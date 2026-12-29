from datetime import time

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import Period, Weekday
from app.schemas.common import ReadModel


class RoutineWrite(BaseModel):
    daily_minutes: int = Field(gt=0, le=1440)
    period: Period | None = None
    fixed_time: time | None = None
    active_days: list[Weekday] = Field(min_length=1)

    @field_validator("active_days")
    @classmethod
    def unique_and_sorted(cls, days: list[Weekday]) -> list[Weekday]:
        return [day for day in Weekday if day in days]

    @model_validator(mode="after")
    def period_or_time(self):
        if (self.period is None) == (self.fixed_time is None):
            raise ValueError("informe period ou fixed_time, e apenas um deles")
        return self


class RoutineRead(ReadModel):
    daily_minutes: int
    period: Period | None
    fixed_time: time | None
    active_days: list[Weekday]
