from enum import StrEnum


class Category(StrEnum):
    VISION = "dynamic vision"
    COORDINATION = "audio and vision"
    REACTION = "real-time reaction"
    MEMORY = "long memory"
    COMPREHENSIVE = "comprehensive"
