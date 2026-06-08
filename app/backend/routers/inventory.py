import json
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func, or_, and_, case
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import get_current_user
from schemas.auth import UserResponse
from models.products import Products
from models.activity_logs import Activity_logs

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


# ---------- Pydantic Schemas ----------
class CategoryBreakdown(BaseModel):
    category: str
    count: int
    total_value: float


class RecentActivity(BaseModel):
    id: int
    action: str
    details: Optional[str] = None
    product_id: Optional[int] = None
    created_at: Optional[str] = None


class DashboardResponse(BaseModel):
    total_products: int
    total_inventory_value: float
    low_stock_count: int
    out_of_stock_count: int
    total_quantity: int
    categories: List[CategoryBreakdown]
    recent_activities: List[RecentActivity]


class ProductSearchItem(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    sku: str
    category: Optional[str] = None
    price: float
    quantity: int
    min_stock_level: Optional[int] = None
    status: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class SearchResponse(BaseModel):
    items: List[ProductSearchItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class StockUpdateItem(BaseModel):
    product_id: int
    quantity_change: int


class BulkStockUpdateRequest(BaseModel):
    updates: List[StockUpdateItem]


class BulkStockUpdateResponse(BaseModel):
    updated_count: int
    errors: List[str]


class EndpointParam(BaseModel):
    name: str
    type: str
    required: bool
    description: str


class EndpointDoc(BaseModel):
    method: str
    path: str
    summary: str
    description: str
    parameters: List[EndpointParam]
    request_body: Optional[dict] = None
    response_schema: Optional[dict] = None


class ApiDocsResponse(BaseModel):
    title: str
    version: str
    description: str
    endpoints: List[EndpointDoc]


# ---------- Routes ----------
@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get dashboard statistics for the current user's inventory"""
    try:
        user_id = str(current_user.id)

        # Total products count
        total_result = await db.execute(
            select(func.count(Products.id)).where(Products.user_id == user_id)
        )
        total_products = total_result.scalar() or 0

        # Total inventory value
        value_result = await db.execute(
            select(func.sum(Products.price * Products.quantity)).where(
                Products.user_id == user_id
            )
        )
        total_inventory_value = value_result.scalar() or 0.0

        # Total quantity
        qty_result = await db.execute(
            select(func.sum(Products.quantity)).where(Products.user_id == user_id)
        )
        total_quantity = qty_result.scalar() or 0

        # Low stock count (quantity <= min_stock_level and quantity > 0)
        low_stock_result = await db.execute(
            select(func.count(Products.id)).where(
                and_(
                    Products.user_id == user_id,
                    Products.quantity > 0,
                    Products.quantity <= func.coalesce(Products.min_stock_level, 10),
                )
            )
        )
        low_stock_count = low_stock_result.scalar() or 0

        # Out of stock count
        out_of_stock_result = await db.execute(
            select(func.count(Products.id)).where(
                and_(Products.user_id == user_id, Products.quantity == 0)
            )
        )
        out_of_stock_count = out_of_stock_result.scalar() or 0

        # Category breakdown
        category_col = func.coalesce(Products.category, "Uncategorized").label("category")
        cat_result = await db.execute(
            select(
                category_col,
                func.count(Products.id).label("count"),
                func.sum(Products.price * Products.quantity).label("total_value"),
            )
            .where(Products.user_id == user_id)
            .group_by(Products.category)
        )
        categories = [
            CategoryBreakdown(
                category=row.category, count=row.count, total_value=row.total_value or 0
            )
            for row in cat_result.fetchall()
        ]

        # Recent activity logs
        activity_result = await db.execute(
            select(Activity_logs)
            .where(Activity_logs.user_id == user_id)
            .order_by(Activity_logs.created_at.desc())
            .limit(10)
        )
        activities = activity_result.scalars().all()
        recent_activities = [
            RecentActivity(
                id=a.id,
                action=a.action,
                details=a.details,
                product_id=a.product_id,
                created_at=str(a.created_at) if a.created_at else None,
            )
            for a in activities
        ]

        return DashboardResponse(
            total_products=total_products,
            total_inventory_value=round(total_inventory_value, 2),
            low_stock_count=low_stock_count,
            out_of_stock_count=out_of_stock_count,
            total_quantity=total_quantity,
            categories=categories,
            recent_activities=recent_activities,
        )
    except Exception as e:
        logger.error(f"Dashboard error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to load dashboard: {str(e)}")


@router.get("/search", response_model=SearchResponse)
async def search_products(
    search: Optional[str] = Query(None, description="Search by name or SKU"),
    category: Optional[str] = Query(None, description="Filter by category"),
    status: Optional[str] = Query(None, description="Filter by status"),
    min_price: Optional[float] = Query(None, description="Minimum price"),
    max_price: Optional[float] = Query(None, description="Maximum price"),
    stock_status: Optional[str] = Query(
        None, description="Stock status: low_stock, in_stock, out_of_stock"
    ),
    sort_by: Optional[str] = Query("created_at", description="Sort field"),
    sort_order: Optional[str] = Query("desc", description="Sort order: asc or desc"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Search and filter products with pagination"""
    try:
        user_id = str(current_user.id)
        query = select(Products).where(Products.user_id == user_id)

        # Text search
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Products.name.ilike(search_term),
                    Products.sku.ilike(search_term),
                    Products.description.ilike(search_term),
                )
            )

        # Category filter
        if category:
            query = query.where(Products.category == category)

        # Status filter
        if status:
            query = query.where(Products.status == status)

        # Price range
        if min_price is not None:
            query = query.where(Products.price >= min_price)
        if max_price is not None:
            query = query.where(Products.price <= max_price)

        # Stock status filter
        if stock_status == "out_of_stock":
            query = query.where(Products.quantity == 0)
        elif stock_status == "low_stock":
            query = query.where(
                and_(
                    Products.quantity > 0,
                    Products.quantity <= func.coalesce(Products.min_stock_level, 10),
                )
            )
        elif stock_status == "in_stock":
            query = query.where(
                Products.quantity > func.coalesce(Products.min_stock_level, 10)
            )

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Sorting
        sort_column = getattr(Products, sort_by, Products.created_at)
        if sort_order == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        # Pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        result = await db.execute(query)
        products = result.scalars().all()

        items = [
            ProductSearchItem(
                id=p.id,
                name=p.name,
                description=p.description,
                sku=p.sku,
                category=p.category,
                price=p.price,
                quantity=p.quantity,
                min_stock_level=p.min_stock_level,
                status=p.status,
                created_at=str(p.created_at) if p.created_at else None,
                updated_at=str(p.updated_at) if p.updated_at else None,
            )
            for p in products
        ]

        total_pages = (total + page_size - 1) // page_size

        return SearchResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )
    except Exception as e:
        logger.error(f"Search error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/bulk-update-stock", response_model=BulkStockUpdateResponse)
async def bulk_update_stock(
    data: BulkStockUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Bulk update stock quantities for multiple products"""
    try:
        user_id = str(current_user.id)
        updated_count = 0
        errors = []

        for update in data.updates:
            result = await db.execute(
                select(Products).where(
                    and_(
                        Products.id == update.product_id,
                        Products.user_id == user_id,
                    )
                )
            )
            product = result.scalar_one_or_none()

            if not product:
                errors.append(f"Product {update.product_id} not found")
                continue

            new_quantity = product.quantity + update.quantity_change
            if new_quantity < 0:
                errors.append(
                    f"Product {update.product_id}: insufficient stock (current: {product.quantity}, change: {update.quantity_change})"
                )
                continue

            product.quantity = new_quantity
            updated_count += 1

            # Log the activity
            log = Activity_logs(
                user_id=user_id,
                product_id=update.product_id,
                action="stock_adjusted",
                details=f"Stock changed by {update.quantity_change}. New quantity: {new_quantity}",
            )
            db.add(log)

        await db.commit()

        return BulkStockUpdateResponse(updated_count=updated_count, errors=errors)
    except Exception as e:
        await db.rollback()
        logger.error(f"Bulk update error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Bulk update failed: {str(e)}")


@router.get("/api-docs", response_model=ApiDocsResponse)
async def get_api_docs(
    current_user: UserResponse = Depends(get_current_user),
):
    """Get API documentation for all inventory endpoints"""
    endpoints = [
        EndpointDoc(
            method="GET",
            path="/api/v1/inventory/dashboard",
            summary="Get Dashboard Statistics",
            description="Returns comprehensive dashboard analytics including total products, inventory value, low stock alerts, category breakdown, and recent activity logs.",
            parameters=[],
            response_schema={
                "total_products": "integer",
                "total_inventory_value": "number",
                "low_stock_count": "integer",
                "out_of_stock_count": "integer",
                "total_quantity": "integer",
                "categories": "[{category, count, total_value}]",
                "recent_activities": "[{id, action, details, product_id, created_at}]",
            },
        ),
        EndpointDoc(
            method="GET",
            path="/api/v1/inventory/search",
            summary="Search & Filter Products",
            description="Advanced search with text matching, category/status filtering, price range, stock status, sorting, and pagination.",
            parameters=[
                EndpointParam(name="search", type="string", required=False, description="Search by name, SKU, or description"),
                EndpointParam(name="category", type="string", required=False, description="Filter by category"),
                EndpointParam(name="status", type="string", required=False, description="Filter by status (active, inactive, discontinued)"),
                EndpointParam(name="min_price", type="number", required=False, description="Minimum price filter"),
                EndpointParam(name="max_price", type="number", required=False, description="Maximum price filter"),
                EndpointParam(name="stock_status", type="string", required=False, description="Stock status: in_stock, low_stock, out_of_stock"),
                EndpointParam(name="sort_by", type="string", required=False, description="Sort field (name, price, quantity, created_at)"),
                EndpointParam(name="sort_order", type="string", required=False, description="Sort order: asc or desc"),
                EndpointParam(name="page", type="integer", required=False, description="Page number (default: 1)"),
                EndpointParam(name="page_size", type="integer", required=False, description="Items per page (default: 10, max: 100)"),
            ],
            response_schema={
                "items": "[ProductSearchItem]",
                "total": "integer",
                "page": "integer",
                "page_size": "integer",
                "total_pages": "integer",
            },
        ),
        EndpointDoc(
            method="POST",
            path="/api/v1/inventory/bulk-update-stock",
            summary="Bulk Update Stock",
            description="Update stock quantities for multiple products at once. Supports positive (restock) and negative (deduct) changes.",
            parameters=[],
            request_body={
                "updates": [{"product_id": "integer", "quantity_change": "integer"}]
            },
            response_schema={"updated_count": "integer", "errors": "[string]"},
        ),
        EndpointDoc(
            method="POST",
            path="/api/v1/entities/products",
            summary="Create Product",
            description="Create a new product in the inventory. Requires name, SKU, price, and quantity.",
            parameters=[],
            request_body={
                "name": "string (required)",
                "description": "string",
                "sku": "string (required)",
                "category": "string",
                "price": "number (required)",
                "quantity": "integer (required)",
                "min_stock_level": "integer",
                "status": "string (active|inactive|discontinued)",
            },
            response_schema={
                "id": "integer",
                "name": "string",
                "sku": "string",
                "price": "number",
                "quantity": "integer",
                "status": "string",
                "created_at": "datetime",
            },
        ),
        EndpointDoc(
            method="GET",
            path="/api/v1/entities/products",
            summary="List Products",
            description="Get paginated list of all products owned by the current user with optional filtering and sorting.",
            parameters=[
                EndpointParam(name="query", type="string", required=False, description="JSON query conditions"),
                EndpointParam(name="sort", type="string", required=False, description="Sort field (prefix with '-' for desc)"),
                EndpointParam(name="skip", type="integer", required=False, description="Records to skip"),
                EndpointParam(name="limit", type="integer", required=False, description="Max records (1-2000)"),
            ],
            response_schema={"items": "[Product]", "total": "integer", "skip": "integer", "limit": "integer"},
        ),
        EndpointDoc(
            method="GET",
            path="/api/v1/entities/products/{id}",
            summary="Get Product by ID",
            description="Retrieve a single product by its ID. Only accessible by the product owner.",
            parameters=[
                EndpointParam(name="id", type="integer", required=True, description="Product ID"),
            ],
            response_schema={
                "id": "integer",
                "name": "string",
                "sku": "string",
                "category": "string",
                "price": "number",
                "quantity": "integer",
                "min_stock_level": "integer",
                "status": "string",
            },
        ),
        EndpointDoc(
            method="PUT",
            path="/api/v1/entities/products/{id}",
            summary="Update Product",
            description="Update an existing product. Supports partial updates - only include fields you want to change.",
            parameters=[
                EndpointParam(name="id", type="integer", required=True, description="Product ID"),
            ],
            request_body={
                "name": "string",
                "description": "string",
                "sku": "string",
                "category": "string",
                "price": "number",
                "quantity": "integer",
                "min_stock_level": "integer",
                "status": "string",
            },
            response_schema={"id": "integer", "name": "string", "updated_at": "datetime"},
        ),
        EndpointDoc(
            method="DELETE",
            path="/api/v1/entities/products/{id}",
            summary="Delete Product",
            description="Permanently delete a product from the inventory. Only the owner can delete their products.",
            parameters=[
                EndpointParam(name="id", type="integer", required=True, description="Product ID"),
            ],
            response_schema={"message": "string", "id": "integer"},
        ),
        EndpointDoc(
            method="GET",
            path="/api/v1/inventory/api-docs",
            summary="API Documentation",
            description="Returns this API documentation with all available endpoints, parameters, and schemas.",
            parameters=[],
            response_schema={"title": "string", "version": "string", "endpoints": "[EndpointDoc]"},
        ),
    ]

    return ApiDocsResponse(
        title="Inventory Management API",
        version="1.0.0",
        description="A professional REST API for managing product inventory. Built with FastAPI, SQLAlchemy, and PostgreSQL. Implements Service Layer Architecture, Repository Pattern, and Dependency Injection.",
        endpoints=endpoints,
    )