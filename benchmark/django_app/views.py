"""Benchmark views using dj-msgspec decorators."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from typing import List
from django.http import HttpRequest, JsonResponse, HttpResponse
from rapid import json, api, Schema
import msgspec

# Schemas
class UserSchema(Schema):
    id: int
    name: str
    email: str
    age: int
    active: bool

class PostSchema(Schema):
    id: int
    title: str
    content: str
    author_id: int
    views: int

class ProductSchema(Schema):
    id: int
    name: str
    price: float
    stock: int
    category: str

class CreateUserSchema(Schema):
    name: str
    email: str
    age: int
    active: bool = True

# Mock data generators
def get_users(count=100):
    return [
        UserSchema(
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
        PostSchema(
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
        ProductSchema(
            id=i,
            name=f"Product {i}",
            price=10.0 + (i * 1.5),
            stock=100 - i,
            category=categories[i % 5]
        )
        for i in range(1, count + 1)
    ]

# Views with different decorator patterns

# 1. @json decorator - serialization only
@json(List[UserSchema])
def users_list(request: HttpRequest):
    count = int(request.GET.get('count', 100))
    return get_users(count)

@json(List[PostSchema])
def posts_list(request: HttpRequest):
    count = int(request.GET.get('count', 100))
    return get_posts(count)

@json(List[ProductSchema])
def products_list(request: HttpRequest):
    count = int(request.GET.get('count', 100))
    return get_products(count)

@json(dict)
def mixed_data(request: HttpRequest):
    return {
        'users': get_users(50),
        'posts': get_posts(50),
        'products': get_products(50),
        'metadata': {
            'total_items': 150,
            'timestamp': '2024-01-01T00:00:00Z'
        }
    }

# 2. @api decorator - input validation and serialization
@api(request_schema=CreateUserSchema, response_schema=List[UserSchema])
def create_user(request: HttpRequest):
    # In real app, would save to DB
    user_data = request.validated_data
    new_user = UserSchema(
        id=1001,
        name=user_data.name,
        email=user_data.email,
        age=user_data.age,
        active=user_data.active
    )
    return [new_user]

# 3. @api decorator - single response
@api(request_schema=CreateUserSchema, response_schema=UserSchema)
def create_user_api(request: HttpRequest):
    user_data = request.validated_data
    return UserSchema(
        id=1002,
        name=user_data.name,
        email=user_data.email,
        age=user_data.age,
        active=user_data.active
    )

# 4. Plain Django JsonResponse for comparison
def users_plain(request: HttpRequest):
    count = int(request.GET.get('count', 100))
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
    return JsonResponse({'users': users})

# 5. Using msgspec directly without decorators
def users_msgspec_direct(request: HttpRequest):
    count = int(request.GET.get('count', 100))
    users = get_users(count)
    encoder = msgspec.json.Encoder()
    json_data = encoder.encode(users)
    return HttpResponse(json_data, content_type='application/json')
