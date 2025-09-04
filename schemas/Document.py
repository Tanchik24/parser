from pathlib import Path
from typing import List, Dict, Optional
from pydantic import BaseModel, Field

from . import Section
from .blocks import FlowBlock
from enums import SourceType
from parsers import PandocDocxParser, ParserError

class Document(BaseModel):
    path: str
    type: Optional[SourceType] = None
    title: Optional[str] = None
    sections: List[Section] = Field(default_factory=list)
    blocks: List[FlowBlock] = Field(default_factory=list)

    def process_document(self):
        path_obj = Path(self.path).resolve()
        if not path_obj.exists():
            raise ParserError(f"Файл не найден: {path_obj}")

        doc_type, parser = self.type or self._guess_source_type(path_obj)

        parsed_title, blocks, sections = parser().parse(self.path)

        self.type = doc_type
        self.title = parsed_title
        self.blocks = blocks
        self.sections = sections
        return self

    def _guess_source_type(self, path: Path) -> SourceType:
        ext = path.suffix.lower()
        mapping = {".docx": (SourceType.docx, lambda: PandocDocxParser())}
        if ext in mapping:
            return mapping[ext]
        raise ParserError(f"Неизвестный тип по расширению: {ext}")