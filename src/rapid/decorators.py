"""Decorators for rapid JSON serialization."""

from functools import wraps
from typing import Type, TypeVar, Callable, Any, List
import msgspec
from django.http import HttpRequest

from .core import json_response, get_schema_decoder, get_schema_encoder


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
            result = view_func(*args, **kwargs)
            
            # EAFP: Try to check if it's HttpResponse
            try:
                # HttpResponse has these attributes
                if result.status_code and True:  # Access status_code
                    return result
            except AttributeError:
                pass
            
            # Otherwise, serialize with msgspec
            return json_response(result, schema)
        
        # Mark as decorated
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
    # Get optimized decoder for this schema
    decoder = get_schema_decoder(request_schema)
    
    def decorator(view_func: Callable) -> Callable:
        @wraps(view_func)
        def wrapper(*args, **kwargs) -> Any:
            # EAFP: Try to access request directly
            request = None
            if args:
                # Try first arg
                try:
                    if args[0].method:  # Access method directly
                        request = args[0]
                except (AttributeError, IndexError):
                    # Try second arg (method call)
                    if len(args) > 1:
                        try:
                            if args[1].method:
                                request = args[1]
                        except AttributeError:
                            pass
            
            if not request:
                request = kwargs.get('request')
            
            if request:
                try:
                    method = request.method
                    if method in ('POST', 'PUT', 'PATCH'):
                        # Decode and validate request body
                        validated_data = decoder.decode(request.body)
                        request.validated_data = validated_data
                except msgspec.ValidationError as e:
                    from django.http import JsonResponse
                    return JsonResponse(
                        {'error': f'Validation error: {str(e)}'},
                        status=400
                    )
                except AttributeError:
                    pass  # Not a request object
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
    # Get optimized decoder if request schema provided
    decoder = None
    if request_schema:
        decoder = get_schema_decoder(request_schema)
    
    def decorator(view_func: Callable) -> Callable:
        @wraps(view_func)
        def wrapper(*args, **kwargs) -> Any:
            # EAFP: Try to access request directly
            request = None
            if args:
                # Try first arg
                try:
                    if args[0].method:  # Access method directly
                        request = args[0]
                except (AttributeError, IndexError):
                    # Try second arg (method call)
                    if len(args) > 1:
                        try:
                            if args[1].method:
                                request = args[1]
                        except AttributeError:
                            pass
            
            if not request:
                request = kwargs.get('request')
            
            # Validate request if schema provided
            if decoder and request:
                try:
                    method = request.method
                    if method in ('POST', 'PUT', 'PATCH'):
                        body = request.body
                        if not body:
                            request.validated_data = None
                        else:
                            if type(body) is str:
                                body = body.encode('utf-8')
                            validated_data = decoder.decode(body)
                            request.validated_data = validated_data
                except msgspec.ValidationError as e:
                    return json_response({'error': f'Validation error: {str(e)}'}, status=400)
                except AttributeError:
                    pass  # Not a request object
                except Exception as e:
                    return json_response({'error': f'Invalid request data: {str(e)}'}, status=400)
            
            # Call the view function
            result = view_func(*args, **kwargs)
            
            # EAFP: Try to check if it's HttpResponse
            try:
                if result.status_code and True:  # Access status_code
                    return result
            except AttributeError:
                pass
            
            # Serialize response if schema provided
            return json_response(result, response_schema)
        
        # Mark as decorated
        wrapper._is_decorated = True
        return wrapper
    
    return decorator
