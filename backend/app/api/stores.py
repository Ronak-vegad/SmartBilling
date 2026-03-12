"""Store API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import List

from app.database import get_db
from app.models.store import Store
from app.models.bill import Bill
from app.schemas.store import StoreCreate, StoreUpdate, StoreResponse

router = APIRouter(prefix="/api/stores", tags=["Stores"])

# Pre-populated store suggestions
SUGGESTED_STORES = [
    {"name": "DMart", "category": "Grocery"},
    {"name": "Big Bazaar", "category": "Grocery"},
    {"name": "Reliance Fresh", "category": "Grocery"},
    {"name": "More Supermarket", "category": "Grocery"},
    {"name": "Star Bazaar", "category": "Grocery"},
    {"name": "Spencer's", "category": "Grocery"},
    {"name": "Nature's Basket", "category": "Grocery"},
    {"name": "Ratnadeep", "category": "Grocery"},
    {"name": "Swiggy", "category": "Restaurant"},
    {"name": "Zomato", "category": "Restaurant"},
    {"name": "McDonald's", "category": "Restaurant"},
    {"name": "Domino's", "category": "Restaurant"},
    {"name": "KFC", "category": "Restaurant"},
    {"name": "Subway", "category": "Restaurant"},
    {"name": "Apollo Pharmacy", "category": "Pharmacy"},
    {"name": "MedPlus", "category": "Pharmacy"},
    {"name": "Netmeds", "category": "Pharmacy"},
    {"name": "Indian Oil", "category": "Fuel"},
    {"name": "Bharat Petroleum", "category": "Fuel"},
    {"name": "HP Petrol", "category": "Fuel"},
    {"name": "Amazon", "category": "Shopping"},
    {"name": "Flipkart", "category": "Shopping"},
    {"name": "Myntra", "category": "Shopping"},
]


@router.get("", response_model=List[StoreResponse])
async def list_stores(db: AsyncSession = Depends(get_db)):
    """List all stores with visit counts."""
    result = await db.execute(
        select(
            Store,
            func.count(Bill.id).label("bill_count"),
            func.max(Bill.upload_timestamp).label("last_visit")
        )
        .outerjoin(Bill, Bill.store_id == Store.id)
        .group_by(Store.id)
        .order_by(Store.name)
    )

    rows = result.all()

    return [
        StoreResponse(
            id=row[0].id,
            name=row[0].name,
            address=row[0].address,
            category_id=row[0].category_id,
            is_suggested=row[0].is_suggested,
            created_at=row[0].created_at,
            category_name=row[0].category.name if row[0].category else None,
            bill_count=row[1],
            last_visit=row[2],
        )
        for row in rows
    ]


@router.post("", response_model=StoreResponse)
async def create_store(data: StoreCreate, db: AsyncSession = Depends(get_db)):
    """Create a custom store."""
    store = Store(
        name=data.name,
        address=data.address,
        category_id=data.category_id,
        is_suggested=False,
    )
    db.add(store)
    await db.flush()

    return StoreResponse(
        id=store.id,
        name=store.name,
        address=store.address,
        category_id=store.category_id,
        is_suggested=store.is_suggested,
        created_at=store.created_at,
        bill_count=0,
    )


@router.get("/suggestions")
async def get_store_suggestions():
    """Get pre-populated store suggestions."""
    return SUGGESTED_STORES


@router.put("/{store_id}", response_model=StoreResponse)
async def update_store(
    store_id: int, data: StoreUpdate, db: AsyncSession = Depends(get_db)
):
    """Update a store."""
    result = await db.execute(select(Store).where(Store.id == store_id))
    store = result.scalar_one_or_none()
    if not store:
        raise HTTPException(404, "Store not found")

    if data.name is not None:
        store.name = data.name
    if data.address is not None:
        store.address = data.address
    if data.category_id is not None:
        store.category_id = data.category_id

    await db.flush()

    return StoreResponse(
        id=store.id,
        name=store.name,
        address=store.address,
        category_id=store.category_id,
        is_suggested=store.is_suggested,
        created_at=store.created_at,
        bill_count=0,
    )


@router.delete("/{store_id}")
async def delete_store(store_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a store."""
    result = await db.execute(select(Store).where(Store.id == store_id))
    store = result.scalar_one_or_none()
    if not store:
        raise HTTPException(404, "Store not found")

    await db.delete(store)
    return {"message": f"Store '{store.name}' deleted"}
