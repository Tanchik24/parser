from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pypandoc


class ParserError(RuntimeError):
    """Ошибки парсинга/вызова pandoc."""


class Parser:

    def __init__(self) -> None:
        self._id_counters: Dict[str, int] = {}


    def _require_pandoc(self) -> None:
        try:
            _ = pypandoc.get_pandoc_path()
        except OSError as e:
            raise ParserError(
                "Pandoc не найден. Установите pandoc "
            ) from e

    def _get_json(self, path: Path, media_out: Path) -> Dict[str, Any]:
        self._require_pandoc()
        media_out.mkdir(parents=True, exist_ok=True)
        try:
            json_str = pypandoc.convert_file(
                str(path),
                to="json",
                extra_args=[f"--extract-media={str(media_out)}"],
            )
        except Exception as e:
            raise ParserError(f"Ошибка конвертации pandoc: {e}") from e
        try:
            return json.loads(json_str)
        except Exception as e:
            raise ParserError(f"Некорректный JSON от pandoc: {e}") from e

    def _meta_title(self, ast: Dict[str, Any]) -> Optional[str]:
        meta = ast.get("meta", {})
        title = meta.get("title")
        if not isinstance(title, dict):
            return None
        t = title.get("t")
        c = title.get("c", [])
        if t == "MetaInlines" and isinstance(c, list):
            return self._stringify_inlines(c) or None
        if t == "MetaString":
            return c if isinstance(c, str) else None
        return None

    def _new_id(self, prefix: str) -> str:
        self._id_counters[prefix] = self._id_counters.get(prefix, 0) + 1
        return f"{prefix}_{self._id_counters[prefix]}"

    def _header_info(self, block: Dict[str, Any]) -> Tuple[int, str]:
        c = block.get("c", [])
        level = int(c[0]) if c else 1
        inlines = c[2] if len(c) >= 3 else []
        return level, self._stringify_inlines(inlines)

    def _close_sections_to_level(self, target_level: int, stack: list, current_seq: int) -> None:
        while stack and getattr(stack[-1].heading, "level", 1) >= target_level:
            sec = stack.pop()
            start, _ = sec.block_span
            sec.block_span = (start, current_seq)


    def _table_info(self, block: Dict[str, Any]) -> Tuple[List[List[str]], List[List[str]], Optional[str]]:

        c = block.get("c", [])
        header: List[List[str]] = []
        rows: List[List[str]] = []
        caption_text: Optional[str] = None

        if len(c) >= 6 and self._is_caption(c[1]) and self._is_tablehead(c[3]):
            caption_text = self._caption_text(c[1])
            header = self._rows_from_tablehead(c[3])
            bodies = c[4] or []
            for body in bodies:
                rows += self._rows_from_tablebody(body)
            return header, rows, caption_text

        try:
            possibly_caption = c[0] if c else None
            if self._is_caption(possibly_caption):
                caption_text = self._caption_text(possibly_caption)
            hdr_cells = c[3] if len(c) > 3 else []
            data_rows = c[4] if len(c) > 4 else []
            if hdr_cells:
                header = [self._stringify_row_old(hdr_cells)]
            for r in data_rows:
                rows.append(self._stringify_row_old(r))
            return header, rows, caption_text
        except Exception:
            pass

        return header, rows, caption_text

    def _is_caption(self, node: Any) -> bool:
        return isinstance(node, dict) and node.get("t") == "Caption"

    def _caption_text(self, caption_node: Dict[str, Any]) -> Optional[str]:
        c = caption_node.get("c", [])
        parts: List[str] = []
        if len(c) >= 1 and isinstance(c[0], list):
            parts.append(self._stringify_inlines(c[0]))
        if len(c) >= 2 and isinstance(c[1], list):
            parts.append(self._stringify_blocks(c[1]))
        txt = " ".join(s for s in parts if s).strip()
        return txt or None

    def _is_tablehead(self, node: Any) -> bool:
        return isinstance(node, dict) and node.get("t") == "TableHead"

    def _rows_from_tablehead(self, head: Dict[str, Any]) -> List[List[str]]:
        c = head.get("c", [])
        rows = c[1] if len(c) >= 2 else []
        return [self._cells_to_text(row) for row in rows]

    def _rows_from_tablebody(self, body: Dict[str, Any]) -> List[List[str]]:
        rows: List[List[str]] = []
        c = body.get("c", [])
        for item in c:
            if isinstance(item, dict) and item.get("t") == "Row":
                rows.append(self._cells_to_text(item))
            elif isinstance(item, list):
                for sub in item:
                    if isinstance(sub, dict) and sub.get("t") == "Row":
                        rows.append(self._cells_to_text(sub))
        return rows

    def _cells_to_text(self, row_node: Dict[str, Any]) -> List[str]:
        c = row_node.get("c", [])
        cell_list = c[1] if len(c) >= 2 else []
        out: List[str] = []
        for cell in cell_list:
            blocks = cell.get("c", [None, None, None, None, []])[-1]
            out.append(self._stringify_blocks(blocks))
        return out

    def _stringify_row_old(self, cells: List[Any]) -> List[str]:
        out: List[str] = []
        for cell in cells:
            if isinstance(cell, dict) and "t" in cell:
                if cell["t"] in ("Para", "Plain"):
                    out.append(self._stringify_inlines(cell.get("c", [])))
                else:
                    out.append(self._stringify_blocks([cell]))
            elif isinstance(cell, list):
                out.append(self._stringify_inlines(cell))
            else:
                out.append(str(cell))
        return out


    def _extract_images(self, inlines: List[Dict[str, Any]]) -> List[Dict[str, Optional[str]]]:
        images: List[Dict[str, Optional[str]]] = []

        def walk(items: List[Any]) -> None:
            for it in items:
                if not isinstance(it, dict):
                    continue
                t = it.get("t")
                c = it.get("c", [])
                if t == "Image":
                    url = title = alt = None
                    if isinstance(c, list):
                        if len(c) >= 2 and isinstance(c[1], list):
                            alt = self._stringify_inlines(c[1])
                        tgt = c[2] if len(c) >= 3 else None
                        if isinstance(tgt, list) and tgt:
                            url = tgt[0]
                            title = tgt[1] if len(tgt) > 1 else None
                    if url:
                        images.append({"url": url, "alt": alt, "title": title})
                else:
                    for part in c:
                        if isinstance(part, list):
                            walk(part)

        walk(inlines)
        return images

    def _stringify_inlines(self, inlines: List[Any], skip_images: bool = False) -> str:
        out: List[str] = []

        def rec(items: List[Any]) -> None:
            for it in items:
                if not isinstance(it, dict):
                    continue
                t = it.get("t")
                c = it.get("c", [])
                if t == "Str":
                    out.append(c)
                elif t == "Space":
                    out.append(" ")
                elif t in ("SoftBreak", "LineBreak"):
                    out.append("\n")
                elif t == "Code":
                    out.append(c[1] if isinstance(c, list) and len(c) >= 2 else "")
                elif t == "Math":
                    out.append(c[1] if isinstance(c, list) and len(c) >= 2 else "")
                elif t == "Image":
                    if skip_images:
                        continue
                    if len(c) >= 2 and isinstance(c[1], list):
                        out.append(self._stringify_inlines(c[1], skip_images=skip_images))
                else:
                    for part in c:
                        if isinstance(part, list):
                            rec(part)

        rec(inlines)
        return "".join(out).strip()

    def _stringify_blocks(self, blocks: List[Dict[str, Any]]) -> str:
        parts: List[str] = []
        for b in blocks:
            t = b.get("t")
            c = b.get("c", [])
            if t in ("Para", "Plain"):
                parts.append(self._stringify_inlines(c))
            elif t == "CodeBlock":
                parts.append(c[1] if len(c) >= 2 else "")
            elif t == "Header":
                parts.append(self._stringify_inlines(c[2] if len(c) >= 3 else []))
            else:
                if isinstance(c, list):
                    parts.append(self._stringify_blocks([x for x in c if isinstance(x, dict)]))
        return " ".join(s for s in parts if s).strip()
