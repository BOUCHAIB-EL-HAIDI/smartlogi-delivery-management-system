from fastapi import APIRouter

router = APIRouter(
    prefix="/parcels",
    tags=["Parcels"]
)


@router.get("/")
def get_parcels():
    return {"message": "List of parcels"}
