// Admin-specific JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Toggle service status
    const toggleButtons = document.querySelectorAll('.toggle-service');
    toggleButtons.forEach(button => {
        button.addEventListener('click', async function() {
            const serviceId = this.dataset.serviceId;
            const newStatus = this.dataset.status === '1' ? '0' : '1';
            
            try {
                const response = await fetch(`/admin/toggle_service/${serviceId}`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    }
                });
                
                if (response.ok) {
                    location.reload();
                } else {
                    alert('Failed to update service status');
                }
            } catch (error) {
                console.error('Error:', error);
                alert('An error occurred while updating service status');
            }
        });
    });
    
    // Filter appointments
    const filterSelect = document.getElementById('statusFilter');
    if (filterSelect) {
        filterSelect.addEventListener('change', function() {
            window.location.href = `/admin/appointments?status=${this.value}`;
        });
    }
    
    // Update appointment status
    const statusSelects = document.querySelectorAll('.appointment-status');
    statusSelects.forEach(select => {
        select.addEventListener('change', async function() {
            const appointmentId = this.dataset.appointmentId;
            const status = this.value;
            
            try {
                const response = await fetch(`/admin/update_appointment_status/${appointmentId}`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded',
                    },
                    body: `status=${status}`
                });
                
                if (response.ok) {
                    const row = this.closest('tr');
                    const statusBadge = row.querySelector('.status-badge');
                    if (statusBadge) {
                        statusBadge.className = `status-badge status-${status}`;
                        statusBadge.textContent = status.charAt(0).toUpperCase() + status.slice(1);
                    }
                    
                    // Show success message
                    showNotification('Status updated successfully', 'success');
                } else {
                    showNotification('Failed to update status', 'error');
                }
            } catch (error) {
                console.error('Error:', error);
                showNotification('An error occurred', 'error');
            }
        });
    });
    
    // Search functionality
    const searchInputs = document.querySelectorAll('.search-input');
    searchInputs.forEach(input => {
        input.addEventListener('input', debounce(function() {
            const searchTerm = this.value.toLowerCase();
            const table = this.closest('.dashboard-section').querySelector('table');
            
            if (table) {
                const rows = table.querySelectorAll('tbody tr');
                rows.forEach(row => {
                    const text = row.textContent.toLowerCase();
                    row.style.display = text.includes(searchTerm) ? '' : 'none';
                });
            }
        }, 300));
    });
    
    // Export data buttons
    const exportButtons = document.querySelectorAll('.export-btn');
    exportButtons.forEach(button => {
        button.addEventListener('click', function() {
            const dataType = this.dataset.type;
            exportData(dataType);
        });
    });
    
    // Statistics charts (if Chart.js is included)
    if (typeof Chart !== 'undefined') {
        initCharts();
    }
    
    // Initialize datepickers
    const datepickers = document.querySelectorAll('.datepicker');
    datepickers.forEach(picker => {
        picker.flatpickr({
            dateFormat: 'Y-m-d',
            minDate: 'today',
            maxDate: new Date().fp_incr(30) // 30 days from now
        });
    });
});

// Export data function
function exportData(type) {
    let csvContent = '';
    let filename = '';
    
    switch(type) {
        case 'appointments':
            const appointmentRows = document.querySelectorAll('#appointmentsTable tbody tr');
            csvContent = 'Service,User,Date,Time,Status\n';
            
            appointmentRows.forEach(row => {
                if (row.style.display !== 'none') {
                    const cells = row.querySelectorAll('td');
                    const rowData = [
                        cells[0].textContent,
                        cells[1].textContent,
                        cells[2].textContent,
                        cells[3].textContent,
                        cells[4].textContent
                    ];
                    csvContent += rowData.join(',') + '\n';
                }
            });
            
            filename = 'appointments.csv';
            break;
            
        case 'users':
            const userRows = document.querySelectorAll('#usersTable tbody tr');
            csvContent = 'Name,Email,Registration Date,Appointments\n';
            
            userRows.forEach(row => {
                if (row.style.display !== 'none') {
                    const cells = row.querySelectorAll('td');
                    const rowData = [
                        cells[0].textContent,
                        cells[1].textContent,
                        cells[2].textContent,
                        cells[3].textContent
                    ];
                    csvContent += rowData.join(',') + '\n';
                }
            });
            
            filename = 'users.csv';
            break;
    }
    
    if (csvContent) {
        const blob = new Blob([csvContent], { type: 'text/csv' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
    }
}

// Show notification
function showNotification(message, type = 'info') {
    // Remove existing notifications
    const existingNotifications = document.querySelectorAll('.notification');
    existingNotifications.forEach(notification => notification.remove());
    
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
            <span>${message}</span>
        </div>
        <button class="notification-close">&times;</button>
    `;
    
    // Add styles
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === 'success' ? '#4cc9f0' : type === 'error' ? '#f72585' : '#4895ef'};
        color: white;
        padding: 1rem 1.5rem;
        border-radius: var(--border-radius);
        box-shadow: var(--box-shadow);
        display: flex;
        align-items: center;
        justify-content: space-between;
        min-width: 300px;
        max-width: 400px;
        z-index: 10000;
        animation: slideInRight 0.3s ease;
    `;
    
    document.body.appendChild(notification);
    
    // Close button event
    notification.querySelector('.notification-close').addEventListener('click', () => {
        notification.remove();
    });
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.style.animation = 'slideOutRight 0.3s ease';
            setTimeout(() => notification.remove(), 300);
        }
    }, 5000);
}

// Initialize charts
function initCharts() {
    // Appointment statistics chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx) {
        new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                datasets: [{
                    label: 'Appointments',
                    data: [12, 19, 15, 25, 22, 30],
                    backgroundColor: 'rgba(67, 97, 238, 0.5)',
                    borderColor: 'rgba(67, 97, 238, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
    
    // Service popularity chart
    const servicesCtx = document.getElementById('servicesChart');
    if (servicesCtx) {
        new Chart(servicesCtx, {
            type: 'doughnut',
            data: {
                labels: ['Consultation', 'Dental', 'Eye Exam', 'Physio', 'Blood Test'],
                datasets: [{
                    data: [30, 25, 20, 15, 10],
                    backgroundColor: [
                        'rgba(67, 97, 238, 0.8)',
                        'rgba(114, 9, 183, 0.8)',
                        'rgba(76, 201, 240, 0.8)',
                        'rgba(248, 150, 30, 0.8)',
                        'rgba(247, 37, 133, 0.8)'
                    ]
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }
}

// Add CSS animations for notifications
const style = document.createElement('style');
style.textContent = `
@keyframes slideInRight {
    from {
        transform: translateX(100%);
        opacity: 0;
    }
    to {
        transform: translateX(0);
        opacity: 1;
    }
}

@keyframes slideOutRight {
    from {
        transform: translateX(0);
        opacity: 1;
    }
    to {
        transform: translateX(100%);
        opacity: 0;
    }
}

.notification-content {
    display: flex;
    align-items: center;
    gap: 0.75rem;
}

.notification-close {
    background: none;
    border: none;
    color: white;
    font-size: 1.5rem;
    cursor: pointer;
    opacity: 0.7;
    transition: opacity 0.2s;
}

.notification-close:hover {
    opacity: 1;
}
`;
document.head.appendChild(style);