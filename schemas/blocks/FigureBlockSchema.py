from typing import Optional

from . import Block
from schemas import Anchor


class FigureBlock(Block):
    asset_id: str
    caption: Optional[str] = None
    alt_text: Optional[str] = None
    anchor: Optional[Anchor] = None

    def as_text(self) -> str:
        return self.caption or self.alt_text or ""
    