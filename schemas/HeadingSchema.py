from pydantic import BaseModel


class Heading(BaseModel):
    id: str
    level: int
    text: str