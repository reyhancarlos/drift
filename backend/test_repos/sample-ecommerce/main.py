from fastapi import FastAPI, APIRouter

app = FastAPI(title="E-Commerce API")
router = APIRouter(prefix="/api")


# --- Users ---
@router.post("/users")
def create_user(name: str, email: str, role: str):
    return {"id": 1, "name": name, "email": email, "role": role}


@router.get("/users")
def list_users(page: int = 1, limit: int = 20):
    return {"users": [], "page": page, "limit": limit}


@router.get("/users/{user_id}")
def get_user(user_id: int):
    return {"id": user_id, "name": "John", "email": "john@example.com"}


@router.delete("/users/{user_id}")
def delete_user(user_id: int):
    return {"message": "User deleted"}


# --- Products ---
@router.get("/products")
def list_products(category: str = None, sort_by: str = "name"):
    return {"products": []}


@router.post("/products")
def create_product(name: str, price: float, stock: int, category: str):
    return {"id": 1, "name": name, "price": price}


@router.put("/products/{product_id}")
def update_product(product_id: int, name: str, price: float):
    return {"id": product_id, "name": name, "price": price}


# --- Orders ---
@router.post("/orders")
def create_order(user_id: int, items: list):
    return {"order_id": 1, "status": "pending"}


@router.get("/orders/{order_id}")
def get_order(order_id: int):
    return {"order_id": order_id, "status": "pending"}


@router.put("/orders/{order_id}/status")
def update_order_status(order_id: int, status: str):
    return {"order_id": order_id, "status": status}


# --- Analytics (NEW, undocumented) ---
@router.get("/analytics/revenue")
def get_revenue(start_date: str, end_date: str):
    return {"revenue": 50000}


@router.get("/analytics/top-products")
def get_top_products(limit: int = 10):
    return {"products": []}


app.include_router(router)
