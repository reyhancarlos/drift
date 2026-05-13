# E-Commerce API Documentation

Simple e-commerce REST API built with FastAPI.

## Base URL

```
https://api.example.com/api
```

## Endpoints

### Users

#### Create User
`POST /api/user`

Creates a new user account.

**Parameters:**
- `name` (str): User's full name
- `email` (str): User's email address

**Response:** `{ id, name, email }`

---

#### List Users
`GET /api/users`

Returns a list of all users.

**Response:** `{ users: [...] }`

---

#### Get User by ID
`GET /api/users/{user_id}`

Returns a single user by their ID.

**Parameters:**
- `user_id` (int): The user's ID

**Response:** `{ id, name, email }`

---

### Products

#### List Products
`GET /api/products`

Returns a list of all products.

**Response:** `{ products: [...] }`

---

#### Create Product
`POST /api/products`

Creates a new product.

**Parameters:**
- `name` (str): Product name
- `price` (float): Product price

**Response:** `{ id, name, price }`

---

#### Update Product
`PATCH /api/products/{product_id}`

Updates an existing product.

**Parameters:**
- `product_id` (int): Product ID
- `name` (str): New product name
- `price` (float): New price

---

### Orders

#### Create Order
`POST /api/orders`

Creates a new order.

**Parameters:**
- `user_id` (int): ID of the user placing the order
- `items` (list): List of items

**Response:** `{ order_id, status }`

---

#### Get Order
`GET /api/orders/{order_id}`

Returns order details.

**Parameters:**
- `order_id` (int): Order ID

---

#### Update Order Status
`PATCH /api/orders/{order_id}/status`

Updates the status of an order.

**Parameters:**
- `order_id` (int): Order ID
- `status` (str): New status

---

### Reports

#### Get Sales Report
`GET /api/reports/summary`

Returns a summary of all sales reports.

**Response:** `{ total_sales, total_orders, average_order_value }`
