# views.py - UAS VERSION dengan Authentication & Business Logic
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django.utils import timezone
from django.db.models import Q
from .models import Category, Product, Order
from .serializers import CategorySerializer, ProductSerializer, OrderSerializer, OrderReturnSerializer
from .permissions import IsStaffOrReadOnly

class StandardResultsSetPagination(PageNumberPagination):
    #Pagination global - 10 items per page
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


# ============================================
# CATEGORY VIEWSET
# ============================================
class CategoryViewSet(viewsets.ModelViewSet):
    #ViewSet untuk Category Permission: Public bisa GET, Staff bisa CRUD
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsStaffOrReadOnly]  # PERMISSION UAS
    pagination_class = StandardResultsSetPagination
    
    def list(self, request):
        """GET /api/categories/"""
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'status': 'success',
            'count': queryset.count(),
            'data': serializer.data
        })


# ============================================
# PRODUCT VIEWSET - dengan SEARCHING & ORDERING
# ============================================
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('category').all()
    serializer_class = ProductSerializer
    permission_classes = [IsStaffOrReadOnly]  # PERMISSION UAS
    pagination_class = StandardResultsSetPagination
    
    # SEARCHING & ORDERING (Fitur Tambahan UAS)
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']  # Search by name & description
    ordering_fields = ['name', 'price', 'stock', 'created_at']  # Ordering options
    ordering = ['name']  # Default ordering
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by category
        category_id = self.request.query_params.get('category', None)
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        # Filter by availability
        available = self.request.query_params.get('available', None)
        if available == 'true':
            queryset = queryset.filter(is_available=True, stock__gt=0)
        elif available == 'false':
            queryset = queryset.filter(Q(is_available=False) | Q(stock=0))
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def available(self, request):
        #GET /api/products/available/ - Produk tersedia
        available_products = Product.objects.filter(is_available=True, stock__gt=0)
        page = self.paginate_queryset(available_products)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(available_products, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def low_stock(self, request):
        #GET /api/products/low_stock/ - Produk stok rendah (Staff only)
        threshold = int(request.query_params.get('threshold', 5))
        low_stock_products = Product.objects.filter(stock__lte=threshold, stock__gt=0)
        serializer = self.get_serializer(low_stock_products, many=True)
        return Response({
            'status': 'success',
            'threshold': threshold,
            'count': low_stock_products.count(),
            'data': serializer.data
        })


# ============================================
# ORDER VIEWSET - LOGIKA BISNIS UTAMA UAS
# ============================================
class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.select_related('product', 'product__category', 'created_by').all()
    serializer_class = OrderSerializer
    permission_classes = [IsStaffOrReadOnly]  # PERMISSION UAS
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        """Filter by status & customer"""
        queryset = super().get_queryset()
        
        # Filter by status
        status_param = self.request.query_params.get('status', None)
        if status_param:
            queryset = queryset.filter(status=status_param)
        
        # Filter by customer name
        customer = self.request.query_params.get('customer', None)
        if customer:
            queryset = queryset.filter(customer_name__icontains=customer)
        
        return queryset
    
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            product = serializer.validated_data['product']
            quantity = serializer.validated_data['quantity']
            
            # KURANGI STOK (Kriteria Utama UAS)
            if product.reduce_stock(quantity):
                # Set created_by jika user authenticated
                if request.user.is_authenticated:
                    serializer.save(created_by=request.user)
                else:
                    serializer.save()
                
                return Response({
                    'status': 'success',
                    'message': f'Order berhasil dibuat. Stok {product.name} tersisa: {product.stock}',
                    'data': serializer.data
                }, status=status.HTTP_201_CREATED)
            else:
                return Response({
                    'status': 'error',
                    'message': 'Stok tidak mencukupi'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'status': 'error',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'], permission_classes=[IsStaffOrReadOnly])
    def kembalikan(self, request, pk=None):
        order = self.get_object()
        
        # Cek apakah order sudah di-return sebelumnya
        if order.return_date is not None:
            return Response({
                'status': 'error',
                'message': 'Order ini sudah pernah dikembalikan'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Cek status order
        if order.status == 'cancelled':
            return Response({
                'status': 'error',
                'message': 'Order yang dibatalkan tidak bisa dikembalikan'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # ISI RETURN DATE (Kriteria UAS)
        order.return_date = timezone.now()
        order.status = 'returned'
        order.save()
        
        # TAMBAH STOK OTOMATIS (Kriteria UAS)
        product = order.product
        product.increase_stock(order.quantity)
        
        # Response menggunakan OrderReturnSerializer
        return Response({
            'status': 'success',
            'message': f'Order berhasil dikembalikan. Stok {product.name} sekarang: {product.stock}',
            'data': {
                'order_id': order.id,
                'customer_name': order.customer_name,
                'product_name': product.name,
                'quantity': order.quantity,
                'return_date': order.return_date,
                'new_stock': product.stock
            }
        }, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['post'], permission_classes=[IsStaffOrReadOnly])
    def cancel(self, request, pk=None):
        order = self.get_object()
        
        if order.status == 'cancelled':
            return Response({
                'status': 'error',
                'message': 'Order sudah dibatalkan sebelumnya'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if order.status == 'returned':
            return Response({
                'status': 'error',
                'message': 'Order yang sudah dikembalikan tidak bisa dibatalkan'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Kembalikan stok
        product = order.product
        product.increase_stock(order.quantity)
        
        # Update status
        order.status = 'cancelled'
        order.save()
        
        return Response({
            'status': 'success',
            'message': f'Order dibatalkan. Stok {product.name} dikembalikan: {product.stock}',
            'data': OrderSerializer(order).data
        })
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """GET /api/orders/statistics/ - Statistik order"""
        from django.db.models import Sum, Count
        
        total_orders = Order.objects.count()
        total_revenue = Order.objects.filter(
            status__in=['completed', 'returned']
        ).aggregate(Sum('total_price'))['total_price__sum'] or 0
        
        by_status = Order.objects.values('status').annotate(count=Count('id'))
        
        return Response({
            'status': 'success',
            'data': {
                'total_orders': total_orders,
                'total_revenue': float(total_revenue),
                'by_status': list(by_status),
            }
        })