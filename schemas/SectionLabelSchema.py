from typing import Optional
from pydantic import BaseModel

from enums import Kind


class SectionLabel(BaseModel):
    kind: Kind = Kind.SECTION
    value: Optional[str] = None 