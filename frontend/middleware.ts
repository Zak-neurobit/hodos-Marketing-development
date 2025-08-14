import { NextRequest, NextResponse } from 'next/server';

// Configure edge middleware
export const config = {
  matcher: [
    /*
     * Match all request paths except for the ones starting with:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     * - public folder
     */
    '/((?!_next/static|_next/image|favicon.ico|public).*)',
  ],
};

// List of protected routes
const protectedRoutes = ['/dashboard', '/admin', '/settings'];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  
  // Add security headers
  const headers = new Headers(request.headers);
  headers.set('X-DNS-Prefetch-Control', 'on');
  headers.set('Strict-Transport-Security', 'max-age=63072000; includeSubDomains; preload');
  headers.set('X-Frame-Options', 'SAMEORIGIN');
  headers.set('X-Content-Type-Options', 'nosniff');
  headers.set('Referrer-Policy', 'origin-when-cross-origin');
  headers.set('Permissions-Policy', 'camera=(), microphone=(), geolocation=()');
  
  // Check if the route is protected
  const isProtectedRoute = protectedRoutes.some(route => pathname.startsWith(route));
  
  if (isProtectedRoute) {
    // Check for authentication token
    const token = request.cookies.get('auth-token');
    
    if (!token) {
      // Redirect to login if no token
      const url = request.nextUrl.clone();
      url.pathname = '/login';
      url.searchParams.set('from', pathname);
      return NextResponse.redirect(url);
    }
    
    // Optionally validate the token here
    // For now, we'll just check if it exists
  }
  
  // Add geo-location headers for edge functions
  const response = NextResponse.next({
    request: {
      headers: headers,
    },
  });
  
  // Add geo headers if available (geo might not be available in all environments)
  const geo = (request as any).geo;
  const country = geo?.country || 'US';
  const city = geo?.city || 'Unknown';
  const region = geo?.region || 'Unknown';
  
  response.headers.set('X-Geo-Country', country);
  response.headers.set('X-Geo-City', city);
  response.headers.set('X-Geo-Region', region);
  
  // Add request ID for tracing
  const requestId = crypto.randomUUID();
  response.headers.set('X-Request-ID', requestId);
  
  return response;
}