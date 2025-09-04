from enum import Enum


class Placement(str, Enum):
    BEFORE = "before"
    AFTER = "after"
    INSIDE = "inside"