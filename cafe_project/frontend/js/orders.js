// Check authentication
const token = localStorage.getItem('token');
const username = localStorage.getItem('username');

if (!token) {
    window.location.href = 'login.html';
}

document.getElementById('userInfo').textContent = `Hello, ${username}`;

let orderModal, statusModal, returnModal;
let currentOrderId = null;
let products = [];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    orderModal = new bootstrap.Modal(document.getElementById('orderModal'));
    statusModal = new bootstrap.Modal(document.getElementById('statusModal'));
    returnModal = new bootstrap.Modal(document.getElementById('returnModal'));
    
    loadProducts();
    loadOrders();
});

// Load products for dropdown
async function loadProducts() {
    try {
        const response = await fetch(`${API_URL}/products/`, {
            headers: getAuthHeaders()
        });
        
        const data = await response.json();
        products = data.results || data;
        
        const select = document.getElementById('orderProduct');
        select.innerHTML = '<option value="">-- Select Product --</option>';
        
        products.forEach(product => {
            if (product.is_available && product.stock > 0) {
                select.innerHTML += `
                    <option value="${product.id}" 
                            data-price="${product.price}" 
                            data-stock="${product.stock}">
                        ${product.name} (Stock: ${product.stock}) - Rp ${parseFloat(product.price).toLocaleString('id-ID')}
                    </option>
                `;
            }
        });
        
    } catch (error) {
        console.error('Error loading products:', error);
    }
}

// Load orders
async function loadOrders() {
    const loadingSpinner = document.getElementById('loadingSpinner');
    const tableContainer = document.getElementById('ordersTableContainer');
    const emptyState = document.getElementById('emptyState');
    
    loadingSpinner.classList.remove('d-none');
    tableContainer.classList.add('d-none');
    emptyState.classList.add('d-none');
    
    try {
        const customer = document.getElementById('searchCustomer').value;
        const status = document.getElementById('statusFilter').value;
        
        let url = `${API_URL}/orders/`;
        const params = new URLSearchParams();
        if (customer) params.append('customer', customer);
        if (status) params.append('status', status);
        if (params.toString()) url += '?' + params.toString();
        
        const response = await fetch(url, {
            headers: getAuthHeaders()
        });
        
        if (!response.ok) throw new Error('Failed to fetch orders');
        
        const data = await response.json();
        const orders = data.results || data;
        
        loadingSpinner.classList.add('d-none');
        
        if (orders.length === 0) {
            emptyState.classList.remove('d-none');
            return;
        }
        
        const tbody = document.getElementById('ordersTableBody');
        tbody.innerHTML = orders.map(order => {
            const statusColor = {
                'pending': 'warning',
                'processing': 'info',
                'completed': 'success',
                'cancelled': 'danger',
                'returned': 'secondary'
            }[order.status] || 'secondary';
            
            const orderDate = new Date(order.order_date).toLocaleDateString('id-ID');
            
            return `
                <tr>
                    <td>${order.id}</td>
                    <td>${order.customer_name}</td>
                    <td>${order.product_name || order.product}</td>
                    <td>${order.quantity}</td>
                    <td>Rp ${parseFloat(order.total_price).toLocaleString('id-ID')}</td>
                    <td>
                        <span class="badge bg-${statusColor}">
                            ${order.status.toUpperCase()}
                        </span>
                    </td>
                    <td>${orderDate}</td>
                    <td>
                        <button class="btn btn-sm btn-info" onclick="showStatusModal(${order.id}, '${order.status}')" 
                                ${order.status === 'returned' ? 'disabled' : ''}>
                            Status
                        </button>
                        <button class="btn btn-sm btn-success" onclick="showReturnModal(${order.id}, '${order.product_name}', ${order.quantity})"
                                ${order.status === 'returned' || order.status === 'cancelled' ? 'disabled' : ''}>
                            Return
                        </button>
                    </td>
                </tr>
            `;
        }).join('');
        
        tableContainer.classList.remove('d-none');
        
    } catch (error) {
        loadingSpinner.classList.add('d-none');
        console.error('Error:', error);
        showAlert('Error loading orders: ' + error.message, 'danger');
    }
}

// Show add modal
function showAddModal() {
    document.getElementById('orderForm').reset();
    document.getElementById('totalPrice').value = '';
    document.getElementById('productInfo').textContent = '';
    document.getElementById('stockWarning').textContent = '';
    orderModal.show();
}

// Calculate total price
document.getElementById('orderProduct').addEventListener('change', function() {
    updateTotalPrice();
    
    const selectedOption = this.options[this.selectedIndex];
    if (selectedOption.value) {
        const stock = selectedOption.dataset.stock;
        document.getElementById('productInfo').textContent = `Available stock: ${stock}`;
    } else {
        document.getElementById('productInfo').textContent = '';
    }
});

document.getElementById('orderQuantity').addEventListener('input', function() {
    updateTotalPrice();
    
    const productSelect = document.getElementById('orderProduct');
    const selectedOption = productSelect.options[productSelect.selectedIndex];
    
    if (selectedOption.value) {
        const stock = parseInt(selectedOption.dataset.stock);
        const quantity = parseInt(this.value);
        
        if (quantity > stock) {
            document.getElementById('stockWarning').innerHTML = 
                `<span class="text-danger">⚠️ Quantity exceeds stock (${stock})</span>`;
        } else {
            document.getElementById('stockWarning').textContent = '';
        }
    }
});

function updateTotalPrice() {
    const productSelect = document.getElementById('orderProduct');
    const selectedOption = productSelect.options[productSelect.selectedIndex];
    const quantity = parseInt(document.getElementById('orderQuantity').value) || 0;
    
    if (selectedOption.value && quantity > 0) {
        const price = parseFloat(selectedOption.dataset.price);
        const total = price * quantity;
        document.getElementById('totalPrice').value = `Rp ${total.toLocaleString('id-ID')}`;
    } else {
        document.getElementById('totalPrice').value = '';
    }
}

// Create order
async function createOrder() {
    const form = document.getElementById('orderForm');
    if (!form.checkValidity()) {
        form.reportValidity();
        return;
    }
    
    const productId = parseInt(document.getElementById('orderProduct').value);
    const quantity = parseInt(document.getElementById('orderQuantity').value);
    const customerName = document.getElementById('customerName').value.trim();
    const notes = document.getElementById('orderNotes').value.trim();
    
    // Validate stock
    const productSelect = document.getElementById('orderProduct');
    const selectedOption = productSelect.options[productSelect.selectedIndex];
    const stock = parseInt(selectedOption.dataset.stock);
    
    if (quantity > stock) {
        showAlert(`Stock not enough! Available: ${stock}`, 'danger');
        return;
    }
    
    const data = {
        customer_name: customerName,
        product: productId,
        quantity: quantity,
        notes: notes
    };
    
    const createBtnText = document.getElementById('createBtnText');
    const createSpinner = document.getElementById('createSpinner');
    
    createBtnText.classList.add('d-none');
    createSpinner.classList.remove('d-none');
    
    try {
        const response = await fetch(`${API_URL}/orders/`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify(data)
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(JSON.stringify(errorData));
        }
        
        const result = await response.json();
        
        showAlert(result.message || 'Order created successfully! Stock updated.', 'success');
        orderModal.hide();
        loadOrders();
        loadProducts(); // Reload to update stock
        
    } catch (error) {
        console.error('Create error:', error);
        showAlert('Failed to create order. Please check stock availability.', 'danger');
    } finally {
        createBtnText.classList.remove('d-none');
        createSpinner.classList.add('d-none');
    }
}

// Show status modal
function showStatusModal(orderId, currentStatus) {
    currentOrderId = orderId;
    document.getElementById('statusOrderId').textContent = orderId;
    document.getElementById('newStatus').value = currentStatus;
    statusModal.show();
}

// Update status
async function confirmUpdateStatus() {
    const newStatus = document.getElementById('newStatus').value;
    
    try {
        const response = await fetch(`${API_URL}/orders/${currentOrderId}/update_status/`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({ status: newStatus })
        });
        
        if (!response.ok) throw new Error('Failed to update status');
        
        const result = await response.json();
        showAlert(result.message || 'Status updated successfully!', 'success');
        statusModal.hide();
        loadOrders();
        
    } catch (error) {
        console.error('Error:', error);
        showAlert('Failed to update status', 'danger');
    }
}

// Show return modal
function showReturnModal(orderId, productName, quantity) {
    currentOrderId = orderId;
    document.getElementById('returnOrderId').textContent = orderId;
    document.getElementById('returnProductName').textContent = productName;
    document.getElementById('returnQuantity').textContent = quantity;
    returnModal.show();
}

// Return order
async function confirmReturn() {
    try {
        const response = await fetch(`${API_URL}/orders/${currentOrderId}/kembalikan/`, {
            method: 'POST',
            headers: getAuthHeaders()
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.message || 'Failed to return order');
        }
        
        const result = await response.json();
        showAlert(result.message || 'Order returned successfully! Stock updated.', 'success');
        returnModal.hide();
        loadOrders();
        loadProducts(); // Reload to update stock
        
    } catch (error) {
        console.error('Error:', error);
        showAlert('Error: ' + error.message, 'danger');
    }
}

// Load statistics
async function loadStatistics() {
    try {
        const response = await fetch(`${API_URL}/orders/statistics/`, {
            headers: getAuthHeaders()
        });
        
        if (!response.ok) throw new Error('Failed to fetch statistics');
        
        const result = await response.json();
        const stats = result.data;
        
        const statsCard = document.getElementById('statsCard');
        const statsContainer = document.getElementById('statsContainer');
        
        statsContainer.innerHTML = `
            <div class="col-md-3">
                <div class="card bg-primary text-white">
                    <div class="card-body">
                        <h6>Total Orders</h6>
                        <h3>${stats.total_orders}</h3>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card bg-success text-white">
                    <div class="card-body">
                        <h6>Total Revenue</h6>
                        <h3>Rp ${stats.total_revenue.toLocaleString('id-ID')}</h3>
                    </div>
                </div>
            </div>
            ${stats.by_status.map(s => `
                <div class="col-md-2">
                    <div class="card">
                        <div class="card-body">
                            <h6>${s.status}</h6>
                            <h4>${s.count}</h4>
                        </div>
                    </div>
                </div>
            `).join('')}
        `;
        
        statsCard.classList.remove('d-none');
        
    } catch (error) {
        console.error('Error:', error);
        showAlert('Failed to load statistics', 'danger');
    }
}

// Logout
function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    window.location.href = 'login.html';
}