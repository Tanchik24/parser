from typing import List, Optional
from pydantic import Field

from . import Block
from schemas import Anchor


class TableBlock(Block):
    header: List[List[str]] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)
    caption: Optional[str] = None
    anchor: Optional[Anchor] = None

    def as_text(self) -> str:
        lines: List[str] = []
        if self.caption:
            lines.append(self.caption)
        for r in self.header:
            lines.append(" | ".join(r))
        if self.header and self.rows:
            lines.append("-" * 12)
        for r in self.rows:
            lines.append(" | ".join(r))
        return "\n".join(lines)