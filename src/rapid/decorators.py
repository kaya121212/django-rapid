"""Decorators for rapid JSON serialization."""

from functools import wraps
from typing import Type, TypeVar, Callable, Any, List
import msgspec
from django.http import HttpRequest

from .core import json_response


T = TypeVar('T', bound=msgspec.Struct)


def json(schema: Type[T] | None = None):
    """Decorator to automatically serialize view responses to JSON.
    
    Usage:
        @json(List[UserOut])
        def get_users(request):
            return User.objects.all()
        
        @json(UserOut)
        def get_user(request, id):
            return User.objects.get(id=id)
    
    Args:
        schema: Optional msgspec.Struct schema for serialization
    
    Returns:
        Decorated view function that returns JSON responses
    """
    def decorator(view_func: Callable) -> Callable:
        @wraps(view_func)
        def wrapper(*args, **kwargs) -> Any:
            # Handle both function (request, ...) and method (self, request, ...) signatures
            if args and hasattr(args[0], '__class__') and hasattr(args[0].__class__, '__mro__'):
                # It's a method call (first arg is self)
                result = view_func(*args, **kwargs)
            else:
                # It's a function call
                result = view_func(*args, **kwargs)
            
            # If already an HttpResponse, return as-is
            from django.http import HttpResponse
            if isinstance(result, HttpResponse):
                return result
            
            # Otherwise, serialize with msgspec
            return json_response(result, schema)
        
        # Mark as decorated so APIView knows not to apply class-level schemas
        wrapper._is_decorated = True
        return wrapper
    return decorator


def validate(request_schema: Type[T]):
    """Decorator to validate request data against a schema.
    
    Usage:
        @validate(UserIn)
        def create_user(request):
            # request.validated_data contains the validated schema instance
            user_data = request.validated_data
            ...
    
    Args:
        request_schema: msgspec.Struct schema for request validation
    
    Returns:
        Decorated view function with request validation
    """
    def decorator(view_func: Callable) -> Callable:
        @wraps(view_func)
        def wrapper(*args, **kwargs) -> Any:
            # Determine if it's a method or function call
            # Check if the first argument looks like a Django request
            from django.http import HttpRequest
            if args and isinstance(args[0], HttpRequest):
                # Function call: (request, ...)
                request = args[0]
            elif len(args) > 1 and isinstance(args[1], HttpRequest):
                # Method call: (self, request, ...)
                request = args[1]
            else:
                # Try to find request in kwargs
                request = kwargs.get('request')
            
            if request and hasattr(request, 'method') and request.method in ['POST', 'PUT', 'PATCH']:
                try:
                    # Decode and validate request body
                    decoder = msgspec.json.Decoder(type=request_schema)
                    validated_data = decoder.decode(request.body)
                    # Attach validated data to request
                    request.validated_data = validated_data
                except msgspec.ValidationError as e:
                    from django.http import JsonResponse
                    return JsonResponse(
                        {'error': f'Validation error: {str(e)}'},
                        status=400
                    )
                except Exception as e:
                    from django.http import JsonResponse
                    return JsonResponse(
                        {'error': f'Invalid request data: {str(e)}'},
                        status=400
                    )
            
            return view_func(*args, **kwargs)
        
        # Mark as decorated
        wrapper._is_decorated = True
        return wrapper
    return decorator


def api(request_schema: Type[T] | None = None, response_schema: Type[T] | None = None):
    """Combined decorator for request validation and response serialization.
    
    Usage:
        @api(request_schema=UserIn, response_schema=UserOut)
        def update_user(request, user_id):
            user_data = request.validated_data
            # ... update user ...
            return updated_user
    
    Args:
        request_schema: Optional schema for request validation
        response_schema: Optional schema for response serialization
    
    Returns:
        Decorated view with both validation and serialization
    """
    def decorator(view_func: Callable) -> Callable:
        @wraps(view_func)
        def wrapper(*args, **kwargs) -> Any:
            # Determine if it's a method or function call
            # Check if the first argument looks like a Django request
            from django.http import HttpRequest
            if args and isinstance(args[0], HttpRequest):
                # Function call: (request, ...)
                request = args[0]
            elif len(args) > 1 and isinstance(args[1], HttpRequest):
                # Method call: (self, request, ...)
                request = args[1]
            else:
                # Try to find request in kwargs
                request = kwargs.get('request')
            
            # Validate request if schema provided
            if request_schema and request and hasattr(request, 'method') and request.method in ['POST', 'PUT', 'PATCH']:
                try:
                    # Get request body
                    body = request.body if hasattr(request, 'body') else request.read()
                    if isinstance(body, str):
                        body = body.encode('utf-8')
                    
                    if not body:
                        # Empty body, set validated_data to None
                        request.validated_data = None
                    else:
                        decoder = msgspec.json.Decoder(type=request_schema)
                        validated_data = decoder.decode(body)
                        request.validated_data = validated_data
                except msgspec.ValidationError as e:
                    return json_response({'error': f'Validation error: {str(e)}'}, status=400)
                except Exception as e:
                    return json_response({'error': f'Invalid request data: {str(e)}'}, status=400)
            
            # Call the view function
            result = view_func(*args, **kwargs)
            
            # If already an HttpResponse, check if we need to serialize
            from django.http import HttpResponse
            if isinstance(result, HttpResponse):
                return result
            
            # Serialize response if schema provided
            return json_response(result, response_schema)
        
        # Mark as decorated
        wrapper._is_decorated = True
        return wrapper
    
    return decorator
