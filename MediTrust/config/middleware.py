class SecurityHeadersMiddleware:
    """Adds browser security headers that Django's SecurityMiddleware does not set."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # Camera is needed for QR scanning on our own pages; everything else is off.
        response.headers.setdefault('Permissions-Policy', 'camera=(self), microphone=(), geolocation=(), payment=()')
        response.headers.setdefault('Cross-Origin-Opener-Policy', 'same-origin')
        return response
