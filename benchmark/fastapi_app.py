"""FastAPI app with same endpoints for benchmarking comparison."""

from typing import List
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import json

app = FastAPI()

# Pydantic models
class User(BaseModel):
    id: int
    name: str
    email: str
    age: int
    active: bool

class Post(BaseModel):
    id: int
    title: str
    content: str
    author_id: int
    views: int

class Product(BaseModel):
    id: int
    name: str
    price: float
    stock: int
    category: str

class CreateUser(BaseModel):
    name: str
    email: str
    age: int
    active: bool = True

# Mock data generators (same as Django app)
def get_users(count=100):
    return [
        User(
            id=i,
            name=f"User {i}",
            email=f"user{i}@example.com",
            age=20 + (i % 50),
            active=i % 2 == 0
        )
        for i in range(1, count + 1)
    ]

def get_posts(count=100):
    return [
        Post(
            id=i,
            title=f"Post Title {i}",
            content=f"This is the content of post {i}. " * 10,
            author_id=(i % 10) + 1,
            views=i * 100
        )
        for i in range(1, count + 1)
    ]

def get_products(count=100):
    categories = ['Electronics', 'Clothing', 'Food', 'Books', 'Toys']
    return [
        Product(
            id=i,
            name=f"Product {i}",
            price=10.0 + (i * 1.5),
            stock=100 - i,
            category=categories[i % 5]
        )
        for i in range(1, count + 1)
    ]

# FastAPI endpoints

# 1. Standard FastAPI with Pydantic models
@app.get('/users/', response_model=List[User])
def users_list(count: int = 100):
    return get_users(count)

@app.get('/posts/', response_model=List[Post])
def posts_list(count: int = 100):
    return get_posts(count)

@app.get('/products/', response_model=List[Product])
def products_list(count: int = 100):
    return get_products(count)

@app.get('/mixed/')
def mixed_data():
    return {
        'users': get_users(50),
        'posts': get_posts(50),
        'products': get_products(50),
        'metadata': {
            'total_items': 150,
            'timestamp': '2024-01-01T00:00:00Z'
        }
    }

# 2. POST endpoint with validation
@app.post('/create-user/', response_model=List[User])
def create_user(user: CreateUser):
    new_user = User(
        id=1001,
        name=user.name,
        email=user.email,
        age=user.age,
        active=user.active
    )
    return [new_user]

@app.post('/create-user-api/', response_model=User)
def create_user_api(user: CreateUser):
    return User(
        id=1002,
        name=user.name,
        email=user.email,
        age=user.age,
        active=user.active
    )

# 3. Plain JSON response without Pydantic
@app.get('/users-plain/')
def users_plain(count: int = 100):
    users = [
        {
            'id': i,
            'name': f"User {i}",
            'email': f"user{i}@example.com",
            'age': 20 + (i % 50),
            'active': i % 2 == 0
        }
        for i in range(1, count + 1)
    ]
    return JSONResponse({'users': users})

# 4. Direct JSON encoding (similar to msgspec direct)
@app.get('/users-msgspec-direct/')
def users_json_direct(count: int = 100):
    users = [
        {
            'id': i,
            'name': f"User {i}",
            'email': f"user{i}@example.com",
            'age': 20 + (i % 50),
            'active': i % 2 == 0
        }
        for i in range(1, count + 1)
    ]
    # FastAPI will auto-encode, but this simulates direct encoding
    return JSONResponse(content=users)

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8002, log_level='error')