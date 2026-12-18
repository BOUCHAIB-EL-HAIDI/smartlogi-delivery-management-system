from pydantic import BaseModel, ConfigDict, Field


class DriverBase(BaseModel):
    """Shared fields for driver schemas."""

    nom: str = Field(..., min_length=1, max_length=100)
    prenom: str = Field(..., min_length=1, max_length=100)
    telephone: str = Field(..., min_length=4, max_length=30)
    vehicule: str = Field(..., min_length=1, max_length=100)
    id_zone: int = Field(..., gt=0)


class DriverCreate(DriverBase):
    """Payload to create a driver."""

    pass


class DriverUpdate(BaseModel):
    """Payload to update a driver."""

    nom: str | None = Field(default=None, min_length=1, max_length=100)
    prenom: str | None = Field(default=None, min_length=1, max_length=100)
    telephone: str | None = Field(default=None, min_length=4, max_length=30)
    vehicule: str | None = Field(default=None, min_length=1, max_length=100)
    id_zone: int | None = Field(default=None, gt=0)


class DriverResponse(DriverBase):
    """Response schema for a driver."""

    id: int

    model_config = ConfigDict(from_attributes=True)
