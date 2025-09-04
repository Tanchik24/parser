from pydantic import BaseModel, ConfigDict


class Block(BaseModel):
    model_config = ConfigDict(frozen=False)

    id: str
    seq: int
    section_id: str

    def as_text(self) -> str:
        return ""