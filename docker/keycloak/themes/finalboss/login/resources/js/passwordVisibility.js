// Password visibility toggle functionality
document.addEventListener('DOMContentLoaded', function() {
    const passwordToggle = document.querySelector('[data-password-toggle]');
    const passwordInput = document.getElementById('password');

    if (passwordToggle && passwordInput) {
        passwordToggle.addEventListener('click', function() {
            const isPasswordVisible = passwordInput.type === 'text';
            const newType = isPasswordVisible ? 'password' : 'text';
            const icon = passwordToggle.querySelector('i');
            
            passwordInput.type = newType;
            
            if (isPasswordVisible) {
                icon.className = 'fa fa-eye';
                passwordToggle.setAttribute('aria-label', 'Show password');
            } else {
                icon.className = 'fa fa-eye-slash';
                passwordToggle.setAttribute('aria-label', 'Hide password');
            }
        });
    }
});
