"""Category API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import List

from app.database import get_db
from app.models.category import Category
from app.models.bill import Bill
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse

router = APIRouter(prefix="/api/categories", tags=["Categories"])

# Default categories with icons and colors
DEFAULT_CATEGORIES = [
    {"name": "Grocery", "icon": "🛒", "color": "#10b981"},
    {"name": "Restaurant", "icon": "🍽️", "color": "#f59e0b"},
    {"name": "Electricity", "icon": "⚡", "color": "#3b82f6"},
    {"name": "Water", "icon": "💧", "color": "#06b6d4"},
    {"name": "Fuel", "icon": "⛽", "color": "#ef4444"},
    {"name": "Pharmacy", "icon": "💊", "color": "#8b5cf6"},
    {"name": "Shopping", "icon": "🛍️", "color": "#ec4899"},
    {"name": "Subscription", "icon": "📱", "color": "#6366f1"},
    {"name": "Travel", "icon": "✈️", "color": "#14b8a6"},
    {"name": "Miscellaneous", "icon": "📄", "color": "#64748b"},
]


@router.get("", response_model=List[CategoryResponse])
async def list_categories(db: AsyncSession = Depends(get_db)):
    """List all categories with bill count and total spent."""
    result = await db.execute(
        select(
            Category,
            func.count(Bill.id).label("bill_count"),
            func.coalesce(func.sum(Bill.total_amount), 0).label("total_spent")
        )
        .outerjoin(Bill, Bill.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.name)
    )

    rows = result.all()

    return [
        CategoryResponse(
            id=row[0].id,
            name=row[0].name,
            icon=row[0].icon,
            color=row[0].color,
            is_default=row[0].is_default,
            created_at=row[0].created_at,
            bill_count=row[1],
            total_spent=float(row[2]),
        )
        for row in rows
    ]


@router.post("", response_model=CategoryResponse)
async def create_category(data: CategoryCreate, db: AsyncSession = Depends(get_db)):
    """Create a custom category."""
    # Check duplicate
    existing = await db.execute(
        select(Category).where(func.lower(Category.name) == data.name.lower())
    )
    if existing.scalar_one_or_none():
        raise HTTPException(400, f"Category '{data.name}' already exists")

    category = Category(
        name=data.name,
        icon=data.icon or "📄",
        color=data.color or "#6366f1",
        is_default=False,
    )
    db.add(category)
    await db.flush()

    return CategoryResponse(
        id=category.id,
        name=category.name,
        icon=category.icon,
        color=category.color,
        is_default=category.is_default,
        created_at=category.created_at,
        bill_count=0,
        total_spent=0.0,
    )


@router.put("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int, data: CategoryUpdate, db: AsyncSession = Depends(get_db)
):
    """Update a category."""
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(404, "Category not found")

    if data.name is not None:
        category.name = data.name
    if data.icon is not None:
        category.icon = data.icon
    if data.color is not None:
        category.color = data.color

    await db.flush()

    return CategoryResponse(
        id=category.id,
        name=category.name,
        icon=category.icon,
        color=category.color,
        is_default=category.is_default,
        created_at=category.created_at,
        bill_count=0,
        total_spent=0.0,
    )


@router.delete("/{category_id}")
async def delete_category(category_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a category (only custom categories)."""
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(404, "Category not found")
    if category.is_default:
        raise HTTPException(400, "Cannot delete a default category")

    await db.delete(category)
    return {"message": f"Category '{category.name}' deleted"}


@router.post("/seed")
async def seed_default_categories(db: AsyncSession = Depends(get_db)):
    """Seed the default categories (only if they don't exist)."""
    created = 0
    for cat_data in DEFAULT_CATEGORIES:
        existing = await db.execute(
            select(Category).where(func.lower(Category.name) == cat_data["name"].lower())
        )
        if not existing.scalar_one_or_none():
            category = Category(
                name=cat_data["name"],
                icon=cat_data["icon"],
                color=cat_data["color"],
                is_default=True,
            )
            db.add(category)
            created += 1

    await db.flush()
    return {"message": f"Seeded {created} default categories"}
