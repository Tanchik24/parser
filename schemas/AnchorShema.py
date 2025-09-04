from pydantic import BaseModel, Field, ConfigDict
from enums import TargetType, Placement

class Anchor(BaseModel):
    model_config = ConfigDict(frozen=False)

    target_type: TargetType
    target_id: str
    placement: Placement