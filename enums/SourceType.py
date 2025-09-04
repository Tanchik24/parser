from enum import Enum


class SourceType(str, Enum):
    docx = "docx"
    pptx = "pptx"
    xlsx = "xlsx"
    pdf  = "pdf"
    md   = "md"
    html = "html"