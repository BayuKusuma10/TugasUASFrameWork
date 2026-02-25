from django.contrib import admin
from .models import Category, Product, Order

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'is_available', 'created_at', 'updated_at')
    list_filter = ('is_available', 'category')
    search_fields = ('name', 'description')
    list_editable = ('price', 'stock', 'is_available')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer_name', 'product', 'quantity', 'total_price', 'status', 'order_date')
    list_filter = ('status', 'product')
    search_fields = ('customer_name', 'id')
    readonly_fields = ('total_price', 'order_date') 

    # Mengatur tampilan field untuk Order
    fieldsets = (
        (None, {
            'fields': ('customer_name', 'product', 'quantity', 'status', 'notes')
        }),
        ('Informasi Tambahan', {
            'fields': ('total_price',),
            'classes': ('collapse',)
        })
    )

    # Memastikan save() pada model dipanggil saat menyimpan di admin
    def save_model(self, request, obj, form, change):
        obj.save()
        super().save_model(request, obj, form, change)