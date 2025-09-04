from enum import Enum


class TargetType(str, Enum):
    PARAGRAPH = "paragraph"
    HEADING = "heading"
    SECTION = "section"