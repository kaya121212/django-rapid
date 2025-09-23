"""Basic tests for rapid functionality."""

import json as stdlib_json
import pytest
from typing import List
from django.test import TestCase, RequestFactory
from django.http import HttpResponse

from rapid import Schema, json, validate, api, encode, decode, APIView
from .models import TestUser


class UserOut(Schema):
    """Output schema for user."""
    id: int
    name: str
    email: str
    age: int


class UserIn(Schema):
    """Input schema for user."""
    name: str
    email: str
    age: int


class TestCore(TestCase):
    """Test core encoding/decoding functions."""
    
    def setUp(self):
        """Set up test data."""
        self.user = TestUser.objects.create(
            name="John Doe",
            email="john@example.com",
            age=30
        )
    
    def test_encode_model_instance_with_schema(self):
        """Test encoding a model instance with schema."""
        json_bytes = encode(self.user, UserOut)
        data = stdlib_json.loads(json_bytes)
        
        assert data["id"] == self.user.id
        assert data["name"] == "John Doe"
        assert data["email"] == "john@example.com"
        assert data["age"] == 30
    
    def test_encode_model_instance_without_schema(self):
        """Test encoding a model instance without schema."""
        json_bytes = encode(self.user)
        data = stdlib_json.loads(json_bytes)
        
        assert data["id"] == self.user.id
        assert data["name"] == "John Doe"
        assert data["is_active"] is True
    
    def test_encode_queryset_with_schema(self):
        """Test encoding a queryset with schema."""
        TestUser.objects.create(name="Jane Doe", email="jane@example.com", age=25)
        
        json_bytes = encode(TestUser.objects.all(), UserOut)
        data = stdlib_json.loads(json_bytes)
        
        assert len(data) == 2
        assert data[0]["name"] == "John Doe"
        assert data[1]["name"] == "Jane Doe"
    
    def test_encode_queryset_without_schema(self):
        """Test encoding a queryset without schema."""
        json_bytes = encode(TestUser.objects.all())
        data = stdlib_json.loads(json_bytes)
        
        assert len(data) == 1
        assert data[0]["name"] == "John Doe"
    
    def test_decode_with_schema(self):
        """Test decoding with schema validation."""
        json_data = b'{"name": "Alice", "email": "alice@example.com", "age": 28}'
        user = decode(json_data, UserIn)
        
        assert user.name == "Alice"
        assert user.email == "alice@example.com"
        assert user.age == 28


class TestDecorators(TestCase):
    """Test decorator functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.factory = RequestFactory()
        TestUser.objects.create(
            name="John Doe",
            email="john@example.com",
            age=30
        )
    
    def test_json_decorator(self):
        """Test @json decorator."""
        @json(List[UserOut])
        def get_users(request):
            return TestUser.objects.all()
        
        request = self.factory.get('/users/')
        response = get_users(request)
        
        assert isinstance(response, HttpResponse)
        assert response['Content-Type'] == 'application/json'
        
        data = stdlib_json.loads(response.content)
        assert len(data) == 1
        assert data[0]["name"] == "John Doe"
    
    def test_json_decorator_without_schema(self):
        """Test @json decorator without schema."""
        @json()
        def get_data(request):
            return {"message": "Hello World"}
        
        request = self.factory.get('/data/')
        response = get_data(request)
        
        data = stdlib_json.loads(response.content)
        assert data["message"] == "Hello World"
    
    def test_validate_decorator(self):
        """Test @validate decorator."""
        @validate(UserIn)
        def create_user(request):
            assert hasattr(request, 'validated_data')
            return HttpResponse("Created")
        
        request = self.factory.post(
            '/users/',
            data=b'{"name": "Alice", "email": "alice@example.com", "age": 28}',
            content_type='application/json'
        )
        response = create_user(request)
        
        assert response.status_code == 200
        assert response.content == b"Created"
    
    def test_validate_decorator_invalid_data(self):
        """Test @validate decorator with invalid data."""
        @validate(UserIn)
        def create_user(request):
            return HttpResponse("Created")
        
        request = self.factory.post(
            '/users/',
            data=b'{"name": "Alice"}',  # Missing required fields
            content_type='application/json'
        )
        response = create_user(request)
        
        assert response.status_code == 400
        data = stdlib_json.loads(response.content)
        assert "error" in data
    
    def test_api_decorator(self):
        """Test @api decorator with both request and response schemas."""
        @api(request_schema=UserIn, response_schema=UserOut)
        def create_user(request):
            user_data = request.validated_data
            user = TestUser.objects.create(
                name=user_data.name,
                email=user_data.email,
                age=user_data.age
            )
            return user
        
        request = self.factory.post(
            '/users/',
            data='{"name": "Bob", "email": "bob@example.com", "age": 35}',
            content_type='application/json'
        )
        response = create_user(request)
        
        assert response.status_code == 200
        data = stdlib_json.loads(response.content)
        assert data["name"] == "Bob"
        assert data["email"] == "bob@example.com"


class TestViews(TestCase):
    """Test class-based views."""
    
    def setUp(self):
        """Set up test data."""
        self.factory = RequestFactory()
        self.user = TestUser.objects.create(
            name="John Doe",
            email="john@example.com",
            age=30
        )
    
    def test_api_view_with_decorators(self):
        """Test APIView with method decorators."""
        class UserListView(APIView):
            @json(List[UserOut])
            def get(self, request):
                return TestUser.objects.all()
            
            @api(request_schema=UserIn, response_schema=UserOut)
            def post(self, request):
                user_data = request.validated_data
                user = TestUser.objects.create(
                    name=user_data.name,
                    email=user_data.email,
                    age=user_data.age
                )
                return user
        
        view = UserListView.as_view()
        
        # Test GET
        request = self.factory.get('/users/')
        response = view(request)
        assert response.status_code == 200
        data = stdlib_json.loads(response.content)
        assert len(data) == 1
        assert data[0]["name"] == "John Doe"
        
        # Test POST
        request = self.factory.post(
            '/users/',
            data='{"name": "Alice", "email": "alice@example.com", "age": 28}',
            content_type='application/json'
        )
        response = view(request)
        assert response.status_code == 200
        data = stdlib_json.loads(response.content)
        assert data["name"] == "Alice"
        assert TestUser.objects.filter(name="Alice").exists()