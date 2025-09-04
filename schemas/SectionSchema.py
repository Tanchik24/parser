from typing import Tuple, List, Optional
from pydantic import BaseModel, Field

from .HeadingSchema import Heading
from .SectionLabelSchema import SectionLabel


class Section(BaseModel):
    id: str
    heading: Heading
    block_span: Tuple[int, int]
    children: List["Section"] = Field(default_factory=list)
    parent_id: Optional[str] = None
    label: Optional[SectionLabel] = None