# permissions.py - CUSTOM PERMISSIONS untuk UAS
from rest_framework import permissions


class IsStaffOrReadOnly(permissions.BasePermission):
    
    def has_permission(self, request, view):
        # Semua orang bisa lihat
        if request.method in permissions.SAFE_METHODS:
            return True
        
        #Staff
        return request.user and request.user.is_authenticated and request.user.is_staff
    
    def has_object_permission(self, request, view, obj):
        # ALLOW untuk safe methods
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Untuk unsafe methods, harus staff
        return request.user and request.user.is_staff


class IsAuthenticatedStaff(permissions.BasePermission):

    #Permission: Hanya staff yang authenticated Digunakan untuk endpoint yang butuh staff access penuh 
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_staff


class IsOwnerOrStaff(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        # Read permissions untuk semua
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Staff bisa edit semua
        if request.user and request.user.is_staff:
            return True
        
        # User biasa hanya bisa edit order yang dia buat
        return obj.created_by == request.user