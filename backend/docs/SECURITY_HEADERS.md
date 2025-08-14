# Security Headers Configuration

## Overview

The HODOS Marketing platform implements comprehensive security headers to protect against common web vulnerabilities. The security headers middleware is automatically applied to all HTTP responses.

## Enabled Security Headers

### 1. X-Content-Type-Options: nosniff
Prevents browsers from MIME-sniffing a response away from the declared content-type.

### 2. X-Frame-Options: DENY
Prevents the page from being embedded in frames, protecting against clickjacking attacks.

### 3. X-XSS-Protection: 1; mode=block
Enables the browser's XSS filtering and tells it to block detected attacks.

### 4. Referrer-Policy: strict-origin-when-cross-origin
Controls how much referrer information is sent with requests.

### 5. Permissions-Policy
Restricts access to browser features:
- Geolocation: disabled
- Microphone: disabled
- Camera: disabled

### 6. Strict-Transport-Security (HSTS)
Forces HTTPS connections for future visits:
- Max-age: 31536000 seconds (1 year)
- IncludeSubDomains: Yes
- Preload: Configurable

### 7. Content-Security-Policy (CSP)
Controls which resources can be loaded:

**Production Policy:**
```
default-src 'self';
script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://unpkg.com https://cdnjs.cloudflare.com;
style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net;
font-src 'self' https://fonts.gstatic.com data:;
img-src 'self' data: https: blob:;
connect-src 'self' wss: ws: https: http://localhost:* http://127.0.0.1:*;
media-src 'self' https: blob:;
object-src 'none';
frame-ancestors 'none';
base-uri 'self';
form-action 'self';
upgrade-insecure-requests;
```

**Development Policy:**
More permissive to allow hot-reloading and local development.

### 8. Additional Headers
- X-Permitted-Cross-Domain-Policies: none
- X-Download-Options: noopen
- X-DNS-Prefetch-Control: off

## Configuration

Security headers can be configured in `backend/core/config_secure.py`:

```python
# Enable/disable all security headers
SECURITY_HEADERS_ENABLED: bool = True

# HSTS configuration
SECURITY_HSTS_MAX_AGE: int = 31536000  # 1 year
SECURITY_HSTS_INCLUDE_SUBDOMAINS: bool = True
SECURITY_HSTS_PRELOAD: bool = False  # Enable when ready for HSTS preload list

# CSP violation reporting
SECURITY_CSP_REPORT_URI: str | None = None  # Set to your CSP reporting endpoint
```

## Implementation Details

The security headers are implemented in:
- `backend/core/security.py` - SecurityHeaders middleware class
- `backend/main.py` - Middleware registration

The middleware is added after CORS but before other middleware to ensure security headers are applied to all responses.

## Special Handling

### Authentication Endpoints
Authentication endpoints (`/api/auth/*`) receive additional cache control headers:
- Cache-Control: no-store, no-cache, must-revalidate, private
- Pragma: no-cache
- Expires: 0

### Server Header
The `Server` header is automatically removed to prevent information disclosure.

## Testing

Run the security header tests:
```bash
cd backend
python -m pytest tests/test_security_headers.py -v
```

## CSP Violation Reporting

To enable CSP violation reporting:

1. Set up a CSP reporting endpoint (e.g., using a service like Report URI)
2. Set the `SECURITY_CSP_REPORT_URI` environment variable
3. Monitor violations and adjust the policy as needed

## Browser Compatibility

All security headers are supported by modern browsers. Legacy browsers will safely ignore unsupported headers.

## Troubleshooting

### Content Not Loading
If legitimate content is blocked by CSP:
1. Check browser console for CSP violations
2. Add the domain to the appropriate CSP directive
3. Avoid using 'unsafe-inline' or 'unsafe-eval' in production

### HSTS Issues
Once HSTS is enabled, browsers will force HTTPS. To reset:
1. Clear browser cache and cookies
2. Use Chrome's `chrome://net-internals/#hsts` to remove domain

## Security Best Practices

1. **Regular Reviews**: Review CSP reports and adjust policies quarterly
2. **HSTS Preload**: Consider submitting to HSTS preload list when ready
3. **CSP Nonces**: For inline scripts, use CSP nonces instead of 'unsafe-inline'
4. **Testing**: Test all changes in staging before production deployment