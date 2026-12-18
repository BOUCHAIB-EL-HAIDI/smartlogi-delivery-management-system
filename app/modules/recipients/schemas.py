from pydantic import BaseModel, ConfigDict, Field


class RecipientBase(BaseModel):
    """Shared fields for recipient schemas."""

    nom: str = Field(..., min_length=1, max_length=100)
    prenom: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=3, max_length=255)
    telephone: str = Field(..., min_length=4, max_length=30)
    adresse: str = Field(..., min_length=1, max_length=255)


class RecipientCreate(RecipientBase):
    """Payload to create a recipient."""

    pass


class RecipientUpdate(BaseModel):
    """Payload to update a recipient."""

    nom: str | None = Field(default=None, min_length=1, max_length=100)
    prenom: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, min_length=3, max_length=255)
    telephone: str | None = Field(default=None, min_length=4, max_length=30)
    adresse: str | None = Field(default=None, min_length=1, max_length=255)


class RecipientResponse(RecipientBase):
    """Response schema for a recipient."""

    id: int

    model_config = ConfigDict(from_attributes=True)
