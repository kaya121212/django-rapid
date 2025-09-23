# dj-msgspec

Fast JSON serialization for Django using msgspec. Provides a simple, FastAPI-like interface for high-performance JSON encoding/decoding.

## Installation

```bash
pip install dj-msgspec
```

## Quick Start

### Basic Usage with Decorators

```python
from typing import List
from rapid import json, Schema
from django.contrib.auth.models import User

# Define your schema
class UserOut(Schema):
    id: int
    username: str
    email: str

# Use the @json decorator for automatic serialization
@json(List[UserOut])
def get_users(request):
    return User.objects.all()  # Automatically serialized to JSON
```

### Class-Based Views

```python
from typing import List
from rapid import APIView, Schema

class UserOut(Schema):
    id: int
    username: str
    email: str

class UserListAPI(APIView):
    @json(List[UserOut])
    def get(self, request):
        return User.objects.all()  # Automatically serialized
```

### Request Validation

```python
from rapid import api, Schema

class UserIn(Schema):
    username: str
    email: str
    password: str

class UserOut(Schema):
    id: int
    username: str
    email: str

@api(request_schema=UserIn, response_schema=UserOut)
def create_user(request):
    # request.validated_data contains the validated UserIn instance
    user = User.objects.create_user(
        username=request.validated_data.username,
        email=request.validated_data.email,
        password=request.validated_data.password
    )
    return user  # Automatically serialized to UserOut
```

### Manual Control

For cases where you need more control:

```python
from rapid import encode, decode

# Manual encoding
users = User.objects.all()
json_bytes = encode(users, UserOut)

# Manual decoding with validation
user_data = decode(request.body, UserIn)
```

## Features

- **Fast**: Uses msgspec for high-performance JSON serialization
- **Simple**: FastAPI-like decorator syntax
- **Django Native**: Works with QuerySets, Model instances, and Django views
- **Type Safe**: Full type hints and schema validation
- **Flexible**: Use decorators, class-based views, or manual encoding/decoding

## API Reference

### Decorators

- `@json(schema)` - Serialize view response to JSON
- `@validate(schema)` - Validate request data
- `@api(request_schema, response_schema)` - Combined validation and serialization

### Views

- `APIView` - Base class with automatic serialization
- `ListAPIView` - List model instances
- `ModelAPIView` - Single model instance
- `CreateAPIView` - Create model instances
- `UpdateAPIView` - Update model instances

### Core Functions

- `encode(data, schema)` - Manually encode data to JSON
- `decode(json_bytes, schema)` - Manually decode and validate JSON
- `json_response(data, schema)` - Create Django JsonResponse

## Examples

### Simple REST API

```python
# views.py
from rapid import APIView, Schema
from myapp.models import Product

class ProductSchema(Schema):
    id: int
    name: str
    price: float
    in_stock: bool

class ProductListAPI(APIView):
    response_schema = ProductSchema
    
    def get(self, request):
        return Product.objects.filter(in_stock=True)

class ProductDetailAPI(APIView):
    response_schema = ProductSchema
    
    def get(self, request, product_id):
        return Product.objects.get(id=product_id)

# urls.py
urlpatterns = [
    path('products/', ProductListAPI.as_view()),
    path('products/<int:product_id>/', ProductDetailAPI.as_view()),
]
```

### CRUD Operations

```python
from rapid import ListAPIView, CreateAPIView, UpdateAPIView, Schema

class ArticleIn(Schema):
    title: str
    content: str
    published: bool = False

class ArticleOut(Schema):
    id: int
    title: str
    content: str
    published: bool
    created_at: str

class ArticleList(ListAPIView):
    model = Article
    response_schema = ArticleOut

class ArticleCreate(CreateAPIView):
    model = Article
    request_schema = ArticleIn
    response_schema = ArticleOut

class ArticleUpdate(UpdateAPIView):
    model = Article
    request_schema = ArticleIn
    response_schema = ArticleOut
```

## Performance

dj-msgspec uses msgspec for JSON operations, providing:
- 3-10x faster serialization than Django's built-in JSON encoder
- 2-5x faster than Django REST Framework
- Lower memory usage
- Automatic validation with better error messages

## Requirements

- Python 3.12+
- Django 5.2+
- msgspec 0.18+

## License

MIT