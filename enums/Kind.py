from enum import Enum


class Kind(str, Enum):
    SLIDE = "slide"
    SHEET = "sheet"
    PAGE = "page"
    SECTION = "section"