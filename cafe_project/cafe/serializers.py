# serializers.py - UAS VERSION
from rest_framework import serializers
from .models import Category, Product, Order


class CategorySerializer(serializers.ModelSerializer):
    """Serializer untuk Category"""
    products_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'created_at', 'products_count']
    
    def get_products_count(self, obj):
        return obj.products.count()


class ProductSerializer(serializers.ModelSerializer):
    """Serializer untuk Product dengan info stok"""
    category_name = serializers.CharField(source='category.name', read_only=True)
    stock_status = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = ['id', 'name', 'category', 'category_name', 'price', 
                  'stock', 'stock_status', 'description', 'is_available', 
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
    
    def get_stock_status(self, obj):
        """Memberikan status stok (Available/Low Stock/Out of Stock)"""
        if obj.stock == 0:
            return "Out of Stock"
        elif obj.stock <= 5:
            return "Low Stock"
        else:
            return "Available"
    
    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Harga tidak boleh negatif")
        return value
    
    def validate_stock(self, value):
        if value < 0:
            raise serializers.ValidationError("Stok tidak boleh negatif")
        return value


class OrderSerializer(serializers.ModelSerializer):
    """
    Serializer untuk Order dengan VALIDASI STOK (Kriteria Utama UAS)
    """
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10, 
                                             decimal_places=2, read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = Order
        fields = ['id', 'customer_name', 'product', 'product_name', 'product_price',
                  'quantity', 'total_price', 'status', 'order_date', 'return_date',
                  'notes', 'created_by', 'created_by_username']
        read_only_fields = ['total_price', 'order_date', 'return_date', 'created_by']
    
    def validate_quantity(self, value):
        """Validasi quantity harus lebih dari 0"""
        if value <= 0:
            raise serializers.ValidationError("Quantity harus lebih dari 0")
        return value
    
    def validate(self, data):
        """
        VALIDASI STOK - KRITERIA UTAMA UAS
        Cek apakah stok produk mencukupi sebelum membuat order
        """
        product = data.get('product')
        quantity = data.get('quantity')
        
        if product and quantity:
            # 1. CEK PRODUK TERSEDIA
            if not product.is_available:
                raise serializers.ValidationError({
                    'product': 'Produk ini sedang tidak tersedia'
                })
            
            # 2. CEK STOK MENCUKUPI (Kriteria Utama UAS)
            if product.stock < quantity:
                raise serializers.ValidationError({
                    'quantity': f'Stok tidak mencukupi. Stok tersedia: {product.stock}'
                })
            
            # 3. CEK STOK = 0 (Error Validasi Jelas)
            if product.stock == 0:
                raise serializers.ValidationError({
                    'product': 'Stok produk habis. Tidak dapat melakukan pemesanan.'
                })
        
        return data


class OrderReturnSerializer(serializers.Serializer):
    """
    Serializer khusus untuk Return Order
    Digunakan di custom action 'kembalikan'
    """
    message = serializers.CharField(read_only=True)
    order_id = serializers.IntegerField(read_only=True)
    return_date = serializers.DateTimeField(read_only=True)
    product_name = serializers.CharField(read_only=True)
    new_stock = serializers.IntegerField(read_only=True)