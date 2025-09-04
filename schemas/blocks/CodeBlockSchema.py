from typing import Optional

from . import Block
from schemas import Anchor


class CodeBlock(Block):
    code: str
    caption: Optional[str] = None
    anchor: Optional[Anchor] = None

    def as_text(self) -> str:
        if self.caption:
            return f"{self.caption}\n{self.code}"
        return f"\n{self.code}"
