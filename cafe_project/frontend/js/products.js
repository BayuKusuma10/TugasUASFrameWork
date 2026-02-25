// Check authentication
const token = localStorage.getItem('token');
const username = localStorage.getItem('username');

if (!token) {
    window.location.href = 'login.html';
}

document.getElementById('userInfo').textContent = `Hello, ${username}`;

let productModal, deleteModal;
let deleteProductId = null;
let categories = [];

// Initialize modals
document.addEventListener('DOMContentLoaded', () => {
    productModal = new bootstrap.Modal(document.getElementById('productModal'));
    deleteModal = new bootstrap.Modal(document.getElementById('deleteModal'));
    
    loadCategories();
    loadProducts();
});

// Load categories for dropdown
async function loadCategories() {
    try {
        const response = await fetch(`${API_URL}/categories/`, {
            headers: getAuthHeaders()
        });
        
        const data = await response.json();
        categories = data.results || data;
        
        // Populate category dropdowns
        const categorySelect = document.getElementById('productCategory');
        const categoryFilter = document.getElementById('categoryFilter');
        
        categories.forEach(cat => {
            categorySelect.innerHTML += `<option value="${cat.id}">${cat.name}</option>`;
            categoryFilter.innerHTML += `<option value="${cat.id}">${cat.name}</option>`;
        });
        
    } catch (error) {
        handleApiError(error);
    }
}

// Load products
async function loadProducts() {
    const loadingSpinner = document.getElementById('loadingSpinner');
    const tableContainer = document.getElementById('productsTableContainer');
    const emptyState = document.getElementById('emptyState');
    
    loadingSpinner.classList.remove('d-none');
    tableContainer.classList.add('d-none');
    emptyState.classList.add('d-none');
    
    try {
        // Get search and filter values
        const search = document.getElementById('searchInput').value;
        const category = document.getElementById('categoryFilter').value;
        
        let url = `${API_URL}/products/`;
        const params = new URLSearchParams();
        if (search) params.append('search', search);
        if (category) params.append('category', category);
        if (params.toString()) url += '?' + params.toString();
        
        const response = await fetch(url, {
            headers: getAuthHeaders()
        });
        
        if (!response.ok) throw new Error('Failed to fetch products');
        
        const data = await response.json();
        const products = data.results || data;
        
        loadingSpinner.classList.add('d-none');
        
        if (products.length === 0) {
            emptyState.classList.remove('d-none');
            return;
        }
        
        // Display products in table
        const tbody = document.getElementById('productsTableBody');
        tbody.innerHTML = products.map(product => `
            <tr>
                <td>${product.id}</td>
                <td>${product.name}</td>
                <td>${product.category_name || product.category}</td>
                <td>Rp ${parseFloat(product.price).toLocaleString('id-ID')}</td>
                <td>${product.stock}</td>
                <td>
                    <span class="badge ${product.is_available ? 'bg-success' : 'bg-danger'}">
                        ${product.is_available ? 'Available' : 'Unavailable'}
                    </span>
                </td>
                <td>
                    <button class="btn btn-sm btn-warning" onclick="editProduct(${product.id})">Edit</button>
                    <button class="btn btn-sm btn-danger" onclick="showDeleteModal(${product.id}, '${product.name}')">Delete</button>
                </td>
            </tr>
        `).join('');
        
        tableContainer.classList.remove('d-none');
        
    } catch (error) {
        loadingSpinner.classList.add('d-none');
        handleApiError(error);
    }
}

// Show add modal
function showAddModal() {
    document.getElementById('modalTitle').textContent = 'Add Product';
    document.getElementById('productForm').reset();
    document.getElementById('productId').value = '';
    document.getElementById('productAvailable').checked = true;
    productModal.show();
}

// Edit product
async function editProduct(id) {
    try {
        const response = await fetch(`${API_URL}/products/${id}/`, {
            headers: getAuthHeaders()
        });
        
        if (!response.ok) throw new Error('Failed to fetch product');
        
        const product = await response.json();
        
        // Fill form
        document.getElementById('modalTitle').textContent = 'Edit Product';
        document.getElementById('productId').value = product.id;
        document.getElementById('productName').value = product.name;
        document.getElementById('productCategory').value = product.category;
        document.getElementById('productPrice').value = product.price;
        document.getElementById('productStock').value = product.stock;
        document.getElementById('productDescription').value = product.description || '';
        document.getElementById('productAvailable').checked = product.is_available;
        
        productModal.show();
        
    } catch (error) {
        handleApiError(error);
    }
}

// Save product (create or update)
async function saveProduct() {
    const form = document.getElementById('productForm');
    if (!form.checkValidity()) {
        form.reportValidity();
        return;
    }
    
    const id = document.getElementById('productId').value;
    const data = {
        name: document.getElementById('productName').value,
        category: parseInt(document.getElementById('productCategory').value),
        price: parseFloat(document.getElementById('productPrice').value),
        stock: parseInt(document.getElementById('productStock').value),
        description: document.getElementById('productDescription').value,
        is_available: document.getElementById('productAvailable').checked
    };
    
    const saveBtnText = document.getElementById('saveBtnText');
    const saveSpinner = document.getElementById('saveSpinner');
    
    saveBtnText.classList.add('d-none');
    saveSpinner.classList.remove('d-none');
    
    try {
        const url = id ? `${API_URL}/products/${id}/` : `${API_URL}/products/`;
        const method = id ? 'PUT' : 'POST';
        
        const response = await fetch(url, {
            method: method,
            headers: getAuthHeaders(),
            body: JSON.stringify(data)
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(JSON.stringify(errorData));
        }
        
        showAlert(id ? 'Product updated successfully!' : 'Product created successfully!', 'success');
        productModal.hide();
        loadProducts();
        
    } catch (error) {
        console.error('Save error:', error);
        showAlert('Failed to save product. Please check your input.', 'danger');
    } finally {
        saveBtnText.classList.remove('d-none');
        saveSpinner.classList.add('d-none');
    }
}

// Show delete confirmation modal
function showDeleteModal(id, name) {
    deleteProductId = id;
    document.getElementById('deleteProductName').textContent = name;
    deleteModal.show();
}

// Confirm delete
async function confirmDelete() {
    try {
        const response = await fetch(`${API_URL}/products/${deleteProductId}/`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        });
        
        if (!response.ok) throw new Error('Failed to delete product');
        
        showAlert('Product deleted successfully!', 'success');
        deleteModal.hide();
        loadProducts();
        
    } catch (error) {
        handleApiError(error);
    }
}

// Logout function
function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    window.location.href = 'login.html';
}