from flask import Flask, jsonify, request, redirect, abort
from app.models import url_shortener
from app.utils import validate_url, generate_unique_short_code
import threading

app = Flask(__name__)

# Thread lock for handling concurrent requests
lock = threading.Lock()

@app.route('/')
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "URL Shortener API"
    })

@app.route('/api/health')
def api_health():
    return jsonify({
        "status": "ok",
        "message": "URL Shortener API is running"
    })

@app.route('/api/shorten', methods=['POST'])
def shorten_url():
    """
    Shorten a URL endpoint.
    
    Expected JSON payload:
    {
        "url": "https://www.example.com/very/long/url"
    }
    
    Returns:
    {
        "short_code": "abc123",
        "short_url": "http://localhost:5000/abc123"
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({
                "error": "Missing 'url' field in request body"
            }), 400
        
        original_url = data['url'].strip()
        
        # Validate URL
        if not validate_url(original_url):
            return jsonify({
                "error": "Invalid URL provided"
            }), 400
        
        # Generate unique short code
        with lock:
            existing_codes = set(url_shortener.mappings.keys())
            short_code = generate_unique_short_code(existing_codes)
            
            # Create mapping
            mapping = url_shortener.create_mapping(original_url, short_code)
        
        # Build short URL
        short_url = f"{request.host_url.rstrip('/')}/{short_code}"
        
        return jsonify({
            "short_code": short_code,
            "short_url": short_url
        }), 201
        
    except Exception as e:
        return jsonify({
            "error": "Internal server error"
        }), 500

@app.route('/<short_code>')
def redirect_to_original(short_code):
    """
    Redirect to the original URL.
    
    Args:
        short_code: The short code to redirect
        
    Returns:
        Redirect to original URL or 404 if not found
    """
    # Validate short code format
    if not short_code or len(short_code) < 6:
        abort(404)
    
    # Get mapping
    mapping = url_shortener.get_mapping(short_code)
    
    if not mapping:
        abort(404)
    
    # Increment click count
    with lock:
        url_shortener.increment_clicks(short_code)
    
    # Redirect to original URL
    return redirect(mapping.original_url, code=302)

@app.route('/api/stats/<short_code>')
def get_stats(short_code):
    """
    Get analytics for a short code.
    
    Args:
        short_code: The short code to get stats for
        
    Returns:
        JSON with URL, clicks, and creation timestamp
    """
    # Validate short code format
    if not short_code or len(short_code) < 6:
        return jsonify({
            "error": "Invalid short code"
        }), 400
    
    # Get mapping
    mapping = url_shortener.get_mapping(short_code)
    
    if not mapping:
        return jsonify({
            "error": "Short code not found"
        }), 404
    
    return jsonify({
        "url": mapping.original_url,
        "clicks": mapping.clicks,
        "created_at": mapping.created_at.isoformat()
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "error": "Not found"
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        "error": "Internal server error"
    }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)