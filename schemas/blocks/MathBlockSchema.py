from typing import Optional
from . import Block
from schemas import Anchor


class MathBlock(Block):
    latex: Optional[str] = None
    caption: Optional[str] = None
    anchor: Optional[Anchor] = None

    def as_text(self) -> str:
        parts = []
        if self.caption:
            parts.append(self.caption)
        if self.latex:
            parts.append(self.latex)
        return "\n".join(parts)