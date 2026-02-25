// Login Form Handler
document.getElementById('loginForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('username').value.trim();
    const password = document.getElementById('password').value;
    const loginBtn = document.getElementById('loginBtn');
    const loginBtnText = document.getElementById('loginBtnText');
    const loginSpinner = document.getElementById('loginSpinner');
    const alertContainer = document.getElementById('alertContainer');
    
    // Clear previous alerts
    alertContainer.innerHTML = '';
    
    // Show loading state
    loginBtn.disabled = true;
    loginBtnText.classList.add('d-none');
    loginSpinner.classList.remove('d-none');
    
    try {
        console.log('Attempting login with username:', username);
        console.log('API URL:', `${API_BASE_URL}/api/token/`);
        
        const response = await fetch(`${API_BASE_URL}/api/token/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ 
                username: username, 
                password: password 
            })
        });
        
        console.log('Response status:', response.status);
        
        if (!response.ok) {
            const errorData = await response.json();
            console.error('Login failed:', errorData);
            throw new Error('Login failed');
        }
        
        const data = await response.json();
        console.log('Login successful, token received');
        
        // Save token and username to localStorage
        localStorage.setItem('token', data.token);
        localStorage.setItem('username', username);
        
        // Show success message
        showAlert('Login successful! Redirecting...', 'success');
        
        // Redirect to dashboard
        setTimeout(() => {
            window.location.href = 'dashboard.html';
        }, 1000);
        
    } catch (error) {
        console.error('Login error:', error);
        showAlert('Invalid username or password. Please try again.', 'danger');
        
        // Reset button state
        loginBtn.disabled = false;
        loginBtnText.classList.remove('d-none');
        loginSpinner.classList.add('d-none');
    }
});

// Logout function (used in dashboard)
function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    window.location.href = 'login.html';
}