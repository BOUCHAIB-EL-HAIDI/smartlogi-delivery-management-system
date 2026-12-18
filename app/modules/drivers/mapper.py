from app.modules.drivers.models import Livreur
from app.modules.drivers.schemas import DriverResponse


def to_driver_response(driver: Livreur) -> DriverResponse:
    """Convert a Livreur ORM model into a DriverResponse schema."""
    return DriverResponse.model_validate(driver)
