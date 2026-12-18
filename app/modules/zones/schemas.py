from pydantic import BaseModel, ConfigDict, Field


class ZoneBase(BaseModel):
    """Shared fields for delivery zone schemas."""

    nom: str = Field(..., min_length=1, max_length=100)
    code_postal: str = Field(..., min_length=2, max_length=20)


class ZoneCreate(ZoneBase):
    """Payload to create a delivery zone."""

    pass


class ZoneUpdate(BaseModel):
    """Payload to update a delivery zone."""

    nom: str | None = Field(default=None, min_length=1, max_length=100)
    code_postal: str | None = Field(default=None, min_length=2, max_length=20)


class ZoneResponse(ZoneBase):
    """Response schema for a delivery zone."""

    id: int

    model_config = ConfigDict(from_attributes=True)
