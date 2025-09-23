"""Django-msgspec: Fast JSON serialization for Django using msgspec."""

from .schemas import Schema
from .core import encode, decode, json_response
from .decorators import json, validate, api
from .views import (
    APIView,
    ModelAPIView,
    ListAPIView,
    CreateAPIView,
    UpdateAPIView,
    DetailAPIView,
)

__version__ = "0.1.0"

__all__ = [
    # Core functions
    "encode",
    "decode",
    "json_response",
    # Schema
    "Schema",
    # Decorators
    "json",
    "validate",
    "api",
    # Views
    "APIView",
    "ModelAPIView",
    "ListAPIView",
    "CreateAPIView",
    "UpdateAPIView",
]
