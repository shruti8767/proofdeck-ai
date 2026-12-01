from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)
from .numbers import chart_decimal

Theme = Literal["Professional", "Modern Dark", "Minimal Light"]
Layout = Literal[
    "title",
    "agenda",
    "introduction",
    "section",
    "bullets",
    "statistics",
    "chart",
    "comparison",
    "process",
    "conclusion",
    "references",
]
Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
]
Line = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)
]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Chart(Schema):
    labels: list[Annotated[str, StringConstraints(min_length=1, max_length=50)]] = (
        Field(min_length=1, max_length=6)
    )
    values: list[float] = Field(min_length=1, max_length=6)
    unit: str = Field(max_length=24)

    @field_validator("values")
    @classmethod
    def canonical_values(cls, values):
        return [float(chart_decimal(value)) for value in values]

    @model_validator(mode="after")
    def check_lengths(self):
        if len(self.labels) != len(self.values):
            raise ValueError("Each chart label needs one value.")
        return self


class SlideData(Schema):
    title: Title
    layout: Layout = "bullets"
    subtitle: str = Field(default="", max_length=220)
    content: list[Line] = Field(default_factory=list, max_length=6)
    chart: Chart | None = None
    notes: str = Field(default="", max_length=1200)


class Config(Schema):
    document_id: UUID
    title: Title
    audience: str = Field(default="General audience", min_length=1, max_length=80)
    purpose: str = Field(default="Briefing", min_length=1, max_length=100)
    slide_count: int = Field(default=8, ge=8, le=12)
    theme: Theme = "Professional"


class OutlineItem(Schema):
    title: Title
    layout: Layout
    segment_ids: list[UUID] = Field(default_factory=list, max_length=6)


class Generate(Config):
    outline: list[OutlineItem] = Field(min_length=8, max_length=12)


class SlideEdit(SlideData):
    id: UUID | None = None


class DeckEdit(Schema):
    revision: int = Field(ge=1)
    title: Title
    theme: Theme
    slides: list[SlideEdit] = Field(min_length=1, max_length=30)


class SingleEdit(Schema):
    revision: int = Field(ge=1)
    slide: SlideData
