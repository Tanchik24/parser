from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from schemas import *
from schemas.blocks import * 
from parsers import Parser, ParserError
from enums import Kind, TargetType, Placement


class PandocDocxParser(Parser):

    def parse(self, path: str, media_dir: Optional[str] = 'media') -> Tuple[str, List[Block], List[Section]]:

        path_obj = Path(path).resolve()
        if not path_obj.exists():
            raise ParserError(f"Файл не найден: {path_obj}")

        media_out = Path(media_dir) if media_dir else path_obj.with_name(f"{path_obj.stem}_media")
        jsn = self._get_json(path_obj, media_out)

        raw_title = self._meta_title(jsn)
        doc_title = (raw_title.strip() if isinstance(raw_title, str) else "") or path_obj.stem or "Document"

        self._id_counters.clear()
        seq = 1
        section_stack: List[Section] = []
        roots: List[Section] = []
        blocks: List[Block] = []

        def ensure_section() -> Section:
            nonlocal seq
            if section_stack:
                return section_stack[-1]
            head = Heading(id=self._new_id("head"), level=1, text=doc_title)
            sec = Section(
                id=self._new_id("sec"),
                heading=head,
                block_span=(seq, seq),
                children=[],
                parent_id=None,
                label=SectionLabel(kind=Kind.SECTION, value=None),
            )
            section_stack.append(sec)
            roots.append(sec)
            return sec

        for block in jsn.get("blocks", []):
            tag = block.get("t")

            if tag == "Header":
                level, text = self._header_info(block)

                self._close_sections_to_level(target_level=level, stack=section_stack, current_seq=seq)

                head = Heading(id=self._new_id("head"), level=level, text=text)
                parent_id = section_stack[-1].id if section_stack else None
                sec = Section(
                    id=self._new_id("sec"),
                    heading=head,
                    block_span=(seq, seq),
                    children=[],
                    parent_id=parent_id,
                    label=SectionLabel(kind=Kind.SECTION, value=None),
                )
                if section_stack:
                    section_stack[-1].children.append(sec)
                else:
                    roots.append(sec)
                section_stack.append(sec)
                continue

            sec = section_stack[-1] if section_stack else ensure_section()

            if tag == "CodeBlock":
                code_text = self._code_text(block)
                blocks.append(CodeBlock(
                    id=self._new_id("code"),
                    seq=seq,
                    section_id=sec.id,
                    code=code_text,
                    caption=None,
                    anchor=Anchor(
                        target_type=TargetType.section,
                        target_id=sec.id,
                        placement=Placement.inside,
                    ),
                ))
                seq += 1
                continue

            if tag == "Table":
                header, rows, caption = self._table_info(block)
                blocks.append(TableBlock(
                    id=self._new_id("tbl"),
                    seq=seq,
                    section_id=sec.id,
                    header=header,
                    rows=rows,
                    caption=caption,
                    anchor=Anchor(
                        target_type=TargetType.SECTION,
                        target_id=sec.id,
                        placement=Placement.INSIDE,
                    ),
                ))
                seq += 1
                continue

            if tag == "Para":
                inlines = block.get("c", [])

                if self._is_display_math_para(inlines):
                    latex = self._display_math_tex(inlines)
                    blocks.append(MathBlock(
                        id=self._new_id("math"),
                        seq=seq,
                        section_id=sec.id,
                        latex=latex,
                        caption=None,
                        anchor=Anchor(
                            target_type=TargetType.section,
                            target_id=sec.id,
                            placement=Placement.inside,
                        ),
                    ))
                    seq += 1
                    continue

                images = self._extract_images(inlines)
                text = self._stringify_inlines(inlines, skip_images=True).strip()

                paragraph_id: Optional[str] = None
                if text:
                    paragraph_id = self._new_id("par")
                    blocks.append(ParagraphBlock(
                        id=paragraph_id,
                        seq=seq,
                        section_id=sec.id,
                        text=text,
                    ))
                    seq += 1

                for img in images:
                    blocks.append(FigureBlock(
                        id=self._new_id("fig"),
                        seq=seq,
                        section_id=sec.id,
                        asset_id=img["url"],
                        caption=img.get("title") or None,
                        alt_text=img.get("alt") or None,
                        anchor=Anchor(
                            target_type=(TargetType.PARAGRAPH if paragraph_id else TargetType.SECTION),
                            target_id=(paragraph_id or sec.id),
                            placement=Placement.INSIDE,
                        ),
                    ))
                    seq += 1
                continue

            if tag == "Plain":
                text = self._stringify_inlines(block.get("c", []), skip_images=True).strip()
                if text:
                    blocks.append(ParagraphBlock(
                        id=self._new_id("par"),
                        seq=seq,
                        section_id=sec.id,
                        text=text,
                    ))
                    seq += 1
                continue

        self._close_sections_to_level(target_level=1, stack=section_stack, current_seq=seq)
        return doc_title, blocks, roots


    def _code_text(self, block: Dict[str, Any]) -> str:
        c = block.get("c", [])
        return c[1] if isinstance(c, list) and len(c) >= 2 else ""

    def _is_display_math_para(self, inlines: List[Dict[str, Any]]) -> bool:
        math_nodes = [x for x in inlines if x.get("t") == "Math"]
        if len(math_nodes) != 1:
            return False
        kind, _ = math_nodes[0].get("c", [None, None])
        is_display = (kind.get("t") == "DisplayMath") if isinstance(kind, dict) else (kind == "DisplayMath")
        if not is_display:
            return False
        for x in inlines:
            if x.get("t") in ("Math", "Space", "SoftBreak", "LineBreak"):
                continue
            return False
        return True

    def _display_math_tex(self, inlines: List[Dict[str, Any]]) -> str:
        for x in inlines:
            if x.get("t") == "Math":
                _, content = x.get("c", [None, ""])
                return content or ""
        return ""
