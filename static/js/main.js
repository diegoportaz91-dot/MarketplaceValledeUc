// Main JavaScript for AutoMarket Argentina
document.addEventListener('DOMContentLoaded', function() {
    // Initialize offer modal functionality
    initializeOfferModal();
    
    // Initialize smooth scrolling for anchor links
    initializeSmoothScrolling();
    
    // Initialize lazy loading for images
    initializeLazyLoading();
    
    // Initialize tooltips if any
    initializeTooltips();
});

// Offer Modal Functionality
function initializeOfferModal() {
    const offerModal = document.getElementById('offerModal');
    if (!offerModal) return;
    
    const modal = new bootstrap.Modal(offerModal);
    const offerButtons = document.querySelectorAll('.offer-btn');
    const sendOfferBtn = document.getElementById('sendOfferBtn');
    const offerAmountInput = document.getElementById('offerAmount');
    const vehicleTitleSpan = document.getElementById('offerVehicleTitle');
    const vehiclePriceSpan = document.getElementById('offerVehiclePrice');
    
    let currentVehicleId = null;
    
    // Handle offer button clicks
    offerButtons.forEach(button => {
        button.addEventListener('click', function() {
            currentVehicleId = this.dataset.vehicleId;
            const vehicleTitle = this.dataset.vehicleTitle;
            const vehiclePrice = parseInt(this.dataset.vehiclePrice);
            
            // Update modal content
            vehicleTitleSpan.textContent = vehicleTitle;
            vehiclePriceSpan.textContent = formatPrice(vehiclePrice) + ' ARS';
            
            // Clear previous offer amount
            offerAmountInput.value = '';
            
            // Show modal
            modal.show();
        });
    });
    
    // Handle send offer button
    sendOfferBtn.addEventListener('click', function() {
        const offerAmount = parseInt(offerAmountInput.value);
        
        if (!offerAmount || offerAmount <= 0) {
            alert('Por favor ingresa una oferta válida');
            return;
        }
        
        if (!currentVehicleId) {
            alert('Error: No se pudo identificar el vehículo');
            return;
        }
        
        // Add loading state
        this.classList.add('loading');
        this.disabled = true;
        
        // Redirect to track click with offer amount
        const trackUrl = `/track_click/${currentVehicleId}/offer?offer=${offerAmount}`;
        window.open(trackUrl, '_blank');
        
        // Close modal after a short delay
        setTimeout(() => {
            modal.hide();
            this.classList.remove('loading');
            this.disabled = false;
        }, 1000);
    });
    
    // Handle Enter key in offer amount input
    offerAmountInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            sendOfferBtn.click();
        }
    });
    
    // Format offer amount as user types
    offerAmountInput.addEventListener('input', function() {
        const value = this.value.replace(/\D/g, ''); // Remove non-digits
        if (value) {
            this.value = value;
        }
    });
}

// Format price function
function formatPrice(price) {
    return '$' + price.toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}

// Smooth scrolling for anchor links
function initializeSmoothScrolling() {
    const links = document.querySelectorAll('a[href^="#"]');
    
    links.forEach(link => {
        link.addEventListener('click', function(e) {
            const targetId = this.getAttribute('href');
            const targetElement = document.querySelector(targetId);
            
            if (targetElement) {
                e.preventDefault();
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

// Lazy loading for images
function initializeLazyLoading() {
    const images = document.querySelectorAll('img[data-src]');
    
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.removeAttribute('data-src');
                    imageObserver.unobserve(img);
                }
            });
        });
        
        images.forEach(img => imageObserver.observe(img));
    } else {
        // Fallback for browsers without IntersectionObserver
        images.forEach(img => {
            img.src = img.dataset.src;
            img.removeAttribute('data-src');
        });
    }
}

// Initialize tooltips
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Handle image loading errors
document.addEventListener('error', function(e) {
    if (e.target.tagName === 'IMG') {
        e.target.src = 'https://via.placeholder.com/400x300?text=Image+Not+Found';
    }
}, true);

// Add loading states to buttons
document.addEventListener('click', function(e) {
    if (e.target.matches('.btn[href]') && !e.target.matches('.btn[href^="#"]')) {
        e.target.classList.add('loading');
        
        // Remove loading state after navigation
        setTimeout(() => {
            e.target.classList.remove('loading');
        }, 2000);
    }
});

// Auto-hide alerts after 5 seconds
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
});

// Form validation enhancement
document.addEventListener('DOMContentLoaded', function() {
    const forms = document.querySelectorAll('.needs-validation');
    
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
                
                // Focus on first invalid field
                const firstInvalid = form.querySelector(':invalid');
                if (firstInvalid) {
                    firstInvalid.focus();
                }
            }
            
            form.classList.add('was-validated');
        });
    });
});

// Statistics auto-refresh for admin dashboard
function refreshStats() {
    if (window.location.pathname === '/admin') {
        // Only refresh if on admin dashboard
        setTimeout(() => {
            window.location.reload();
        }, 300000); // Refresh every 5 minutes
    }
}

// Initialize stats refresh if on admin page
document.addEventListener('DOMContentLoaded', function() {
    if (window.location.pathname === '/admin') {
        refreshStats();
    }
});

// Mobile menu handling
document.addEventListener('DOMContentLoaded', function() {
    const navbarToggler = document.querySelector('.navbar-toggler');
    const navbarCollapse = document.querySelector('.navbar-collapse');
    
    if (navbarToggler && navbarCollapse) {
        // Close mobile menu when clicking on a link
        navbarCollapse.addEventListener('click', function(e) {
            if (e.target.matches('.nav-link')) {
                const bsCollapse = new bootstrap.Collapse(navbarCollapse, {
                    toggle: false
                });
                bsCollapse.hide();
            }
        });
    }
});
