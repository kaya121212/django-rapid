"""Simple Django ASGI app using dj-msgspec for benchmarking."""

import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

# Django setup
import os
import django
from django.conf import settings

# Use our settings file
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'benchmark.django_settings')

if not settings.configured:
    import django
    django.setup()

from typing import List
from django.http import HttpRequest, JsonResponse, HttpResponse
from django.urls import path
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

# 3. @api decorator - combines validation and serialization
@api(CreateUserSchema, UserSchema)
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

# URL patterns
urlpatterns = [
    # Original endpoints
    path('users/', users_list),
    path('posts/', posts_list),
    path('products/', products_list),
    path('mixed/', mixed_data),
    
    # Additional decorator tests
    path('create-user/', create_user),
    path('create-user-api/', create_user_api),
    path('users-plain/', users_plain),
    path('users-msgspec-direct/', users_msgspec_direct),
]

# Simple ASGI application without Django complexity
async def application(scope, receive, send):
    if scope['type'] == 'http':
        path = scope['path']
        query_string = scope['query_string'].decode()

        # Parse query parameters
        query_params = {}
        if query_string:
            for param in query_string.split('&'):
                if '=' in param:
                    key, value = param.split('=', 1)
                    query_params[key] = value

        # Route handling
        if path == '/users/':
            count = int(query_params.get('count', '100'))
            users = get_users(count)
            from rapid.core import json_response
            response = json_response(users, List[UserSchema])
            json_data = response.content

            await send({
                'type': 'http.response.start',
                'status': 200,
                'headers': [[b'content-type', b'application/json']],
            })
            await send({
                'type': 'http.response.body',
                'body': json_data.encode(),
            })

        elif path == '/posts/':
            count = int(query_params.get('count', '100'))
            posts = get_posts(count)
            from rapid.core import json_response
            response = json_response(posts, List[PostSchema])
            json_data = response.content

            await send({
                'type': 'http.response.start',
                'status': 200,
                'headers': [[b'content-type', b'application/json']],
            })
            await send({
                'type': 'http.response.body',
                'body': json_data.encode(),
            })

        elif path == '/products/':
            count = int(query_params.get('count', '100'))
            products = get_products(count)
            from rapid.core import json_response
            response = json_response(products, List[ProductSchema])
            json_data = response.content

            await send({
                'type': 'http.response.start',
                'status': 200,
                'headers': [[b'content-type', b'application/json']],
            })
            await send({
                'type': 'http.response.body',
                'body': json_data.encode(),
            })

        elif path == '/mixed/':
            data = {
                'users': get_users(50),
                'posts': get_posts(50),
                'products': get_products(50),
                'metadata': {
                    'total_items': 150,
                    'timestamp': '2024-01-01T00:00:00Z'
                }
            }
            from rapid.core import json_response
            response = json_response(data, dict)
            json_data = response.content

            await send({
                'type': 'http.response.start',
                'status': 200,
                'headers': [[b'content-type', b'application/json']],
            })
            await send({
                'type': 'http.response.body',
                'body': json_data.encode(),
            })

        elif path == '/users-plain/':
            count = int(query_params.get('count', '100'))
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
            import json
            json_data = json.dumps({'users': users})

            await send({
                'type': 'http.response.start',
                'status': 200,
                'headers': [[b'content-type', b'application/json']],
            })
            await send({
                'type': 'http.response.body',
                'body': json_data.encode(),
            })

        elif path == '/users-msgspec-direct/':
            count = int(query_params.get('count', '100'))
            users = get_users(count)
            import msgspec
            encoder = msgspec.json.Encoder()
            json_data = encoder.encode(users)

            await send({
                'type': 'http.response.start',
                'status': 200,
                'headers': [[b'content-type', b'application/json']],
            })
            await send({
                'type': 'http.response.body',
                'body': json_data,
            })

        else:
            await send({
                'type': 'http.response.start',
                'status': 404,
                'headers': [[b'content-type', b'text/plain']],
            })
            await send({
                'type': 'http.response.body',
                'body': b'Not Found',
            })

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(application, host='127.0.0.1', port=8001, log_level='error')
