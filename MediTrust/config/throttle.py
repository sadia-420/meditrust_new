"""Small cache-based rate limiter (works across processes with the file cache)."""
from functools import wraps

from django.conf import settings
from django.core.cache import cache
from django.shortcuts import render


def client_ip(request):
    # PythonAnywhere puts the real client in X-Forwarded-For (first entry).
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    return (forwarded.split(',')[0].strip() or request.META.get('REMOTE_ADDR', 'unknown'))[:64]


def hit(bucket, key):
    """Count one hit. Returns True if the caller is still within the limit."""
    limit, window = settings.RATE_LIMITS[bucket]
    cache_key = f'rl:{bucket}:{key}'
    if cache.add(cache_key, 1, window):
        return True
    try:
        count = cache.incr(cache_key)
    except ValueError:  # key expired between add() and incr()
        cache.add(cache_key, 1, window)
        return True
    return count <= limit


def too_many(request):
    return render(request, 'ui/error.html', {
        'error': 'Too many attempts from your connection. Please wait a few minutes and try again.'}, status=429)


def rate_limit(bucket, methods=('POST',)):
    """Decorator: throttle a view per client IP. Only counts the given HTTP methods."""
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method in methods and not hit(bucket, client_ip(request)):
                return too_many(request)
            return view(request, *args, **kwargs)
        return wrapper
    return decorator
