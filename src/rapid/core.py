"""Core encoding and decoding functions for rapid serialization."""

from typing import Any, Type, TypeVar, Union, get_origin, get_args
import msgspec
from django.db.models import QuerySet, Model
from django.http import HttpResponse, JsonResponse


T = TypeVar('T', bound=msgspec.Struct)


def encode(data: Any, schema: Type[T] | None = None) -> bytes:
    """Encode data to JSON bytes using msgspec.
    
    Args:
        data: Data to encode (QuerySet, Model instance, list, dict, etc.)
        schema: Optional msgspec.Struct schema for validation/serialization
               Can be a single schema or List[schema] for collections
    
    Returns:
        JSON bytes
    """
    # Check if schema is a List type hint
    if schema:
        origin = get_origin(schema)
        if origin is list:
            # Extract the inner type from List[UserOut]
            inner_schema = get_args(schema)[0]
            schema_is_list = True
        else:
            inner_schema = schema
            schema_is_list = False
    else:
        inner_schema = None
        schema_is_list = False
    
    # Handle Django QuerySets
    if isinstance(data, QuerySet):
        if inner_schema:
            result = []
            schema_fields = inner_schema.__struct_fields__ if hasattr(inner_schema, '__struct_fields__') else []
            for obj in data:
                if isinstance(obj, dict):
                    result.append(inner_schema(**obj))
                else:
                    # Handle model instances
                    model_dict = {}
                    for field in obj._meta.fields:
                        if not schema_fields or field.name in schema_fields:
                            model_dict[field.name] = getattr(obj, field.name)
                    result.append(inner_schema(**model_dict))
            data = result
        else:
            data = list(data.values())
    # Handle Django Model instances
    elif hasattr(data, '_meta') and hasattr(data._meta, 'fields'):
        if inner_schema and not schema_is_list:
            # Convert model instance to schema
            model_dict = {}
            schema_fields = inner_schema.__struct_fields__ if hasattr(inner_schema, '__struct_fields__') else []
            for field in data._meta.fields:
                if not schema_fields or field.name in schema_fields:
                    model_dict[field.name] = getattr(data, field.name)
            data = inner_schema(**model_dict)
        else:
            # Convert to dict
            data = {field.name: getattr(data, field.name) 
                   for field in data._meta.fields}
    # Handle lists of models
    elif isinstance(data, list) and data and hasattr(data[0], '_meta'):
        if inner_schema:
            result = []
            schema_fields = inner_schema.__struct_fields__ if hasattr(inner_schema, '__struct_fields__') else []
            for item in data:
                model_dict = {}
                for field in item._meta.fields:
                    if not schema_fields or field.name in schema_fields:
                        model_dict[field.name] = getattr(item, field.name)
                result.append(inner_schema(**model_dict))
            data = result
        else:
            data = [
                {field.name: getattr(item, field.name) 
                 for field in item._meta.fields}
                for item in data
            ]
    
    # Encode with msgspec
    encoder = msgspec.json.Encoder()
    return encoder.encode(data)


def decode(json_bytes: bytes, schema: Type[T]) -> T | list[T]:
    """Decode JSON bytes to Python objects using msgspec.
    
    Args:
        json_bytes: JSON bytes to decode
        schema: msgspec.Struct schema for validation/deserialization
    
    Returns:
        Decoded and validated data
    """
    decoder = msgspec.json.Decoder(type=schema)
    return decoder.decode(json_bytes)


def json_response(data: Any, schema: Type[T] | None = None, **kwargs) -> HttpResponse:
    """Create a Django JsonResponse with msgspec encoding.
    
    Args:
        data: Data to serialize
        schema: Optional msgspec.Struct schema
        **kwargs: Additional arguments for JsonResponse
    
    Returns:
        Django HttpResponse with JSON content
    """
    json_bytes = encode(data, schema)
    response = HttpResponse(
        json_bytes,
        content_type='application/json',
        **kwargs
    )
    return response
