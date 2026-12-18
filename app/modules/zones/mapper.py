from app.modules.zones.models import Zone
from app.modules.zones.schemas import ZoneResponse


def to_zone_response(zone: Zone) -> ZoneResponse:
    """Convert a Zone ORM model into a ZoneResponse schema."""
    return ZoneResponse.model_validate(zone)
