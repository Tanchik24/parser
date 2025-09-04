from typing import Union

from .BlockSchema import Block
from .ParagraphBlockSchema import ParagraphBlock
from .MathBlockSchema import MathBlock
from .CodeBlockSchema import CodeBlock
from .FigureBlockSchema import FigureBlock
from .TableBlockSchema import TableBlock

FlowBlock = Union[ParagraphBlock, MathBlock, CodeBlock, FigureBlock, TableBlock]

__all__ = ["Block", "ParagraphBlock", "MathBlock", "CodeBlock", "FigureBlock", "TableBlock", "FlowBlock"]