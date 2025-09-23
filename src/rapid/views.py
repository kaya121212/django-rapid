"""Class-based views for rapid JSON serialization."""

from typing import Type, TypeVar, Any, List
import msgspec
from django.http import HttpRequest, HttpResponse
from django.views import View

from .core import json_response
from .decorators import json, validate, api


T = TypeVar('T', bound=msgspec.Struct)


class APIView(View):
    """Base API view with automatic msgspec serialization.
    
    Use decorators on methods for validation and serialization:
    
        class UserAPI(APIView):
            @json(List[UserOut])
            def get(self, request):
                return User.objects.all()
            
            @api(request_schema=UserIn, response_schema=UserOut)
            def post(self, request):
                # request.validated_data contains UserIn instance
                return User.objects.create(...)
            
            @api(request_schema=UserUpdate, response_schema=UserOut)
            def put(self, request, user_id):
                # request.validated_data contains UserUpdate instance
                user = User.objects.get(id=user_id)
                # update user...
                return user
            
            @json()
            def delete(self, request, user_id):
                User.objects.filter(id=user_id).delete()
                return {"message": "User deleted"}
    """
    pass


class ModelAPIView(APIView):
    """API view for single model instances.
    
    Usage:
        class UserDetailAPI(ModelAPIView):
            model = User
            
            @json(UserOut)
            def get(self, request, pk):
                return self.get_object()
            
            @api(request_schema=UserUpdate, response_schema=UserOut)
            def put(self, request, pk):
                user = self.get_object()
                # Update with request.validated_data
                return user
    """
    
    model = None
    lookup_field = 'pk'
    lookup_url_kwarg = None
    
    def get_object(self):
        """Get the model instance."""
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        filter_kwargs = {self.lookup_field: self.kwargs[lookup_url_kwarg]}
        return self.model.objects.get(**filter_kwargs)


class ListAPIView(APIView):
    """API view for listing model instances.
    
    Usage:
        class UserListAPI(ListAPIView):
            model = User
            
            @json(List[UserOut])
            def get(self, request):
                return self.get_queryset()
            
            @api(request_schema=UserIn, response_schema=UserOut)
            def post(self, request):
                return self.perform_create(request.validated_data)
    """
    
    model = None
    queryset = None
    
    def get_queryset(self):
        """Get the queryset for listing."""
        if self.queryset is not None:
            return self.queryset.all()
        if self.model is not None:
            return self.model.objects.all()
        raise NotImplementedError("Define either 'model' or 'queryset' or override 'get_queryset()'")
    
    def perform_create(self, validated_data):
        """Create the model instance from validated data."""
        if isinstance(validated_data, msgspec.Struct):
            # Convert Struct to dict
            data_dict = {
                field: getattr(validated_data, field)
                for field in validated_data.__struct_fields__
            }
        else:
            data_dict = validated_data
        
        return self.model.objects.create(**data_dict)


class CreateAPIView(APIView):
    """API view for creating model instances.
    
    Usage:
        class UserCreateAPI(CreateAPIView):
            model = User
            
            @api(request_schema=UserIn, response_schema=UserOut)
            def post(self, request):
                return self.perform_create(request.validated_data)
    """
    
    model = None
    
    def perform_create(self, validated_data):
        """Create the model instance from validated data."""
        if isinstance(validated_data, msgspec.Struct):
            # Convert Struct to dict
            data_dict = {
                field: getattr(validated_data, field)
                for field in validated_data.__struct_fields__
            }
        else:
            data_dict = validated_data
        
        return self.model.objects.create(**data_dict)


class UpdateAPIView(ModelAPIView):
    """API view for updating model instances.
    
    Usage:
        class UserUpdateAPI(UpdateAPIView):
            model = User
            
            @api(request_schema=UserUpdate, response_schema=UserOut)
            def put(self, request, pk):
                return self.perform_update(self.get_object(), request.validated_data)
    """
    
    def perform_update(self, instance, validated_data):
        """Update the model instance with validated data."""
        if isinstance(validated_data, msgspec.Struct):
            # Convert Struct to dict
            data_dict = {
                field: getattr(validated_data, field)
                for field in validated_data.__struct_fields__
            }
        else:
            data_dict = validated_data
        
        for key, value in data_dict.items():
            setattr(instance, key, value)
        instance.save()
        return instance


class DetailAPIView(ModelAPIView):
    """Combined detail view supporting GET, PUT, PATCH, DELETE with decorators.
    
    Usage:
        class UserDetailAPI(DetailAPIView):
            model = User
            
            @json(UserOut)
            def get(self, request, pk):
                return self.get_object()
            
            @api(request_schema=UserUpdate, response_schema=UserOut)
            def put(self, request, pk):
                return self.perform_update(self.get_object(), request.validated_data)
            
            @api(request_schema=UserPatch, response_schema=UserOut)  
            def patch(self, request, pk):
                return self.perform_update(self.get_object(), request.validated_data)
            
            @json()
            def delete(self, request, pk):
                self.get_object().delete()
                return {"message": "Deleted successfully"}
    """
    
    def perform_update(self, instance, validated_data):
        """Update the model instance with validated data."""
        if isinstance(validated_data, msgspec.Struct):
            # Convert Struct to dict
            data_dict = {
                field: getattr(validated_data, field)
                for field in validated_data.__struct_fields__
            }
        else:
            data_dict = validated_data
        
        for key, value in data_dict.items():
            setattr(instance, key, value)
        instance.save()
        return instance
