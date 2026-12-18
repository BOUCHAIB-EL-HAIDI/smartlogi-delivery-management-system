from pydantic import BaseModel, ConfigDict, Field


class ClientBase(BaseModel):
    """Shared fields for sender client schemas."""

    nom: str = Field(..., min_length=1, max_length=100)
    prenom: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=3, max_length=255)
    telephone: str = Field(..., min_length=4, max_length=30)
    adresse: str = Field(..., min_length=1, max_length=255)


class ClientCreate(ClientBase):
    """Payload to create a sender client."""

    pass


class ClientUpdate(BaseModel):
    """Payload to update a sender client."""

    nom: str | None = Field(default=None, min_length=1, max_length=100)
    prenom: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, min_length=3, max_length=255)
    telephone: str | None = Field(default=None, min_length=4, max_length=30)
    adresse: str | None = Field(default=None, min_length=1, max_length=255)


class ClientResponse(ClientBase):
    """Response schema for a sender client."""

    id: int

    model_config = ConfigDict(from_attributes=True)
