"""
Simple reverse proxy for TrackFlow UI + API
Serves static files from the suppliers directory and proxies API requests to localhost:8000
"""

import http.server
import json
import sys
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError

class ProxyHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP request handler with reverse proxy for API calls"""
    
    # Set the directory to serve static files from
    base_path = Path(__file__).parent.absolute()
    
    def do_GET(self):
        """Handle GET requests"""
        # API requests: proxy to FastAPI backend
        if self.path.startswith(('/api/', '/auth/', '/profiles/', '/users/')) or self.path.startswith('/health'):
            return self.proxy_request()
        
        # All other requests: serve static files
        return super().do_GET()
    
    def do_POST(self):
        """Handle POST requests"""
        if self.path.startswith(('/api/', '/auth/', '/profiles/', '/users/')):
            return self.proxy_request()
        return super().do_POST()
    
    def do_PATCH(self):
        """Handle PATCH requests"""
        if self.path.startswith(('/api/', '/auth/', '/profiles/', '/users/')):
            return self.proxy_request()
        return self.send_error(405)
    
    def do_DELETE(self):
        """Handle DELETE requests"""
        if self.path.startswith(('/api/', '/auth/', '/profiles/', '/users/')):
            return self.proxy_request()
        return self.send_error(405)
    
    def proxy_request(self):
        """Proxy request to backend FastAPI server"""
        # Build the backend URL
        backend_url = f'http://localhost:8000{self.path}'
        
        try:
            # Read request body if present
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length) if content_length > 0 else None
            
            # Create request to backend
            req = Request(backend_url, data=body, method=self.command)
            
            # Copy relevant headers
            for header, value in self.headers.items():
                if header.lower() not in ('host', 'connection', 'content-length'):
                    req.add_header(header, value)
            
            # Send request to backend
            with urlopen(req, timeout=10) as response:
                # Read response
                response_data = response.read()
                
                # Send response back to client
                self.send_response(response.status)
                for header, value in response.headers.items():
                    if header.lower() not in ('content-encoding',):  # Skip some headers
                        self.send_header(header, value)
                self.end_headers()
                self.wfile.write(response_data)
                
        except HTTPError as e:
            # Preserve API auth/validation statuses instead of turning them into proxy errors.
            response_data = e.read()
            self.send_response(e.code)
            for header, value in e.headers.items():
                if header.lower() not in ('content-encoding', 'content-length', 'connection'):
                    self.send_header(header, value)
            self.send_header('Content-Length', str(len(response_data)))
            self.end_headers()
            self.wfile.write(response_data)

        except URLError:
            # Keep implementation and network details out of client responses.
            self.send_response(503)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            error_response = json.dumps({
                'error': 'The service is temporarily unavailable. Please try again.'
            }).encode()
            self.wfile.write(error_response)
            
        except Exception as e:
            # Catch only at the HTTP request boundary; do not expose the cause.
            self.log_error('Proxy request failed (%s)', type(e).__name__)
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            error_response = json.dumps({
                'error': 'The request could not be completed. Please try again or contact support.'
            }).encode()
            self.wfile.write(error_response)
    
    def translate_path(self, path):
        """Override to serve files from the suppliers directory"""
        # Remove query string
        if '?' in path:
            path = path.split('?')[0]
        
        # Handle root path
        if path == '/':
            path = '/index.html'
        
        # Serve from suppliers directory
        return str(self.base_path / path.lstrip('/'))
    
    def end_headers(self):
        """Add CORS headers"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        super().end_headers()
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.end_headers()

if __name__ == '__main__':
    PORT = 3000
    BIND = '0.0.0.0'
    
    server = http.server.HTTPServer((BIND, PORT), ProxyHandler)
    print(f'🌐 Reverse Proxy Server running on {BIND}:{PORT}')
    print(f'📂 Serving static files from: {ProxyHandler.base_path}')
    print(f'🔄 Proxying /api/* requests to: http://localhost:8000')
    print(f'✅ Ready to serve!')
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n✅ Server stopped.')
        sys.exit(0)
