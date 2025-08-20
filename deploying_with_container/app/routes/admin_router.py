from fastapi import APIRouter, Depends
from deploying_with_container.app.models import User
from deploying_with_container.app.routes.dependencies import get_db,  current_admin
from deploying_with_container.app.services.popularity_service import update_product_popularity
from sqlalchemy.orm import Session

admin_router = APIRouter()
@admin_router.get("/admin/update-popularity")
def update_popularity_endpoint(db: Session = Depends(get_db), admin_user: User = Depends(current_admin)):
    updated = update_product_popularity(db)

    return {
        "message": f"Popularity updated",
        "updated_products": updated,
        "admin_user": admin_user
    }