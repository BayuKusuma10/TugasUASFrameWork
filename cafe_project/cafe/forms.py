# forms.py
from django import forms
from .models import Category, Product, Order

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']
        # fields: field yang akan muncul di form
        
        # Widget: customize tampilan form di HTML
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nama Kategori',
                'required': True
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Deskripsi kategori...',
                'rows': 3
            }),
        }
        
        # Label custom untuk setiap field
        labels = {
            'name': 'Nama Kategori',
            'description': 'Deskripsi'
        }
        
        # Help text yang muncul di bawah input
        help_texts = {
            'name': 'Contoh: Minuman, Makanan, Snack',
        }
    
    # Validasi custom untuk field name
    def clean_name(self):
        name = self.cleaned_data.get('name')
        
        if not name:
            raise forms.ValidationError("Nama kategori tidak boleh kosong")
        
        # Cek duplikat (kecuali untuk update)
        if self.instance.pk:  # Update mode
            if Category.objects.exclude(pk=self.instance.pk).filter(name__iexact=name).exists():
                raise forms.ValidationError("Kategori dengan nama ini sudah ada")
        else:  # Create mode
            if Category.objects.filter(name__iexact=name).exists():
                raise forms.ValidationError("Kategori dengan nama ini sudah ada")
        
        return name

class ProductForm(forms.ModelForm):   
    class Meta:
        model = Product
        fields = ['name', 'category', 'price', 'stock', 'description', 'is_available']
        
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nama Produk'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0',
                'min': '0',
                'step': '0.01'
            }),
            'stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0',
                'min': '0'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Deskripsi produk...',
                'rows': 4
            }),
            'is_available': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        
        labels = {
            'name': 'Nama Produk',
            'category': 'Kategori',
            'price': 'Harga (Rp)',
            'stock': 'Stok',
            'description': 'Deskripsi',
            'is_available': 'Tersedia'
        }
        
        help_texts = {
            'price': 'Masukkan harga dalam Rupiah',
            'stock': 'Jumlah stok yang tersedia',
        }
    
    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price < 0:
            raise forms.ValidationError("Harga tidak boleh negatif")
        return price
    
    def clean_stock(self):
        stock = self.cleaned_data.get('stock')
        if stock is not None and stock < 0:
            raise forms.ValidationError("Stok tidak boleh negatif")
        return stock
    
    def clean(self):
        cleaned_data = super().clean()
        stock = cleaned_data.get('stock')
        is_available = cleaned_data.get('is_available')
        
        if stock == 0 and is_available:
            raise forms.ValidationError(
                "Produk dengan stok 0 tidak bisa di-set sebagai tersedia"
            )
        
        return cleaned_data

class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['customer_name', 'product', 'quantity', 'status', 'notes']
        
        widgets = {
            'customer_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nama Customer'
            }),
            'product': forms.Select(attrs={
                'class': 'form-control'
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '1',
                'min': '1',
                'value': '1'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Catatan tambahan...',
                'rows': 3
            }),
        }
        
        labels = {
            'customer_name': 'Nama Customer',
            'product': 'Produk',
            'quantity': 'Jumlah',
            'status': 'Status Order',
            'notes': 'Catatan'
        }
    
    def clean_quantity(self):
        """Validasi quantity harus lebih dari 0"""
        quantity = self.cleaned_data.get('quantity')
        if quantity is not None and quantity <= 0:
            raise forms.ValidationError("Jumlah harus lebih dari 0")
        return quantity
    
    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')
        quantity = cleaned_data.get('quantity')
        
        if product and quantity:
            # Cek produk tersedia
            if not product.is_available:
                raise forms.ValidationError({
                    'product': 'Produk ini sedang tidak tersedia'
                })
            
            # Cek stok mencukupi
            if product.stock < quantity:
                raise forms.ValidationError({
                    'quantity': f'Stok tidak mencukupi. Stok tersedia: {product.stock}'
                })
        
        return cleaned_data