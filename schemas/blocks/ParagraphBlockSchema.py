from . import Block


class ParagraphBlock(Block):
    text: str

    def as_text(self) -> str:
        return self.text