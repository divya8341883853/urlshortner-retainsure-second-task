import pytest
import json
import threading
from app.main import app
from app.models import url_shortener
from app.utils import validate_url, generate_short_code, generate_unique_short_code

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

@pytest.fixture
def clear_mappings():
    """Clear all mappings before each test"""
    url_shortener.mappings.clear()
    yield
    url_shortener.mappings.clear()

def test_health_check(client):
    """Test the health check endpoint"""
    response = client.get('/')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['service'] == 'URL Shortener API'

def test_api_health(client):
    """Test the API health endpoint"""
    response = client.get('/api/health')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'ok'
    assert data['message'] == 'URL Shortener API is running'

def test_shorten_url_success(client, clear_mappings):
    """Test successful URL shortening"""
    response = client.post('/api/shorten',
                          json={'url': 'https://www.example.com/very/long/url'})
    
    assert response.status_code == 201
    data = response.get_json()
    assert 'short_code' in data
    assert 'short_url' in data
    assert len(data['short_code']) == 6
    assert data['short_url'].endswith(data['short_code'])

def test_shorten_url_missing_url(client):
    """Test URL shortening with missing URL field"""
    response = client.post('/api/shorten', json={})
    assert response.status_code == 400
    data = response.get_json()
    assert data['error'] == "Missing 'url' field in request body"

def test_shorten_url_invalid_url(client):
    """Test URL shortening with invalid URL"""
    response = client.post('/api/shorten',
                          json={'url': 'not-a-valid-url'})
    assert response.status_code == 400
    data = response.get_json()
    assert data['error'] == "Invalid URL provided"

def test_shorten_url_empty_url(client):
    """Test URL shortening with empty URL"""
    response = client.post('/api/shorten',
                          json={'url': ''})
    assert response.status_code == 400
    data = response.get_json()
    assert data['error'] == "Invalid URL provided"

def test_redirect_success(client, clear_mappings):
    """Test successful URL redirection"""
    # First create a short URL
    shorten_response = client.post('/api/shorten',
                                 json={'url': 'https://www.example.com'})
    short_code = shorten_response.get_json()['short_code']
    
    # Test redirect
    response = client.get(f'/{short_code}', follow_redirects=False)
    assert response.status_code == 302
    assert response.location == 'https://www.example.com'

def test_redirect_not_found(client):
    """Test redirect with non-existent short code"""
    response = client.get('/nonexistent')
    assert response.status_code == 404

def test_redirect_invalid_short_code(client):
    """Test redirect with invalid short code format"""
    response = client.get('/abc12')  # Less than 6 characters
    assert response.status_code == 404

def test_stats_success(client, clear_mappings):
    """Test successful analytics retrieval"""
    # First create a short URL
    shorten_response = client.post('/api/shorten',
                                 json={'url': 'https://www.example.com'})
    short_code = shorten_response.get_json()['short_code']
    
    # Access the short URL to increment clicks
    client.get(f'/{short_code}', follow_redirects=False)
    client.get(f'/{short_code}', follow_redirects=False)
    
    # Get stats
    response = client.get(f'/api/stats/{short_code}')
    assert response.status_code == 200
    data = response.get_json()
    assert data['url'] == 'https://www.example.com'
    assert data['clicks'] == 2
    assert 'created_at' in data

def test_stats_not_found(client):
    """Test analytics for non-existent short code"""
    response = client.get('/api/stats/nonexistent')
    assert response.status_code == 404
    data = response.get_json()
    assert data['error'] == "Short code not found"

def test_stats_invalid_short_code(client):
    """Test analytics with invalid short code format"""
    response = client.get('/api/stats/abc12')  # Less than 6 characters
    assert response.status_code == 400
    data = response.get_json()
    assert data['error'] == "Invalid short code"

def test_thread_safety():
    """Test thread safety of URL shortener data structures"""
    # Clear mappings
    url_shortener.mappings.clear()
    
    results = []
    
    def create_mapping():
        """Create a mapping in a thread-safe way"""
        from app.models import url_shortener
        from app.utils import generate_unique_short_code
        import threading
        
        # Get the lock from the main app
        from app.main import lock
        
        with lock:
            existing_codes = set(url_shortener.mappings.keys())
            short_code = generate_unique_short_code(existing_codes)
            mapping = url_shortener.create_mapping('https://example.com', short_code)
            results.append(short_code)
    
    # Create multiple threads
    threads = []
    for _ in range(5):
        thread = threading.Thread(target=create_mapping)
        threads.append(thread)
        thread.start()
    
    # Wait for all threads to complete
    for thread in threads:
        thread.join()
    
    # All short codes should be unique
    assert len(results) == 5
    assert len(set(results)) == 5
    
    # Verify all mappings were created
    assert len(url_shortener.mappings) == 5

def test_url_validation():
    """Test URL validation utility function"""
    # Valid URLs
    assert validate_url('https://www.example.com')
    assert validate_url('http://localhost:5000')
    assert validate_url('https://example.com/path?param=value')
    assert validate_url('http://192.168.1.1:8080')
    
    # Invalid URLs
    assert not validate_url('not-a-url')
    assert not validate_url('ftp://example.com')
    assert not validate_url('')
    assert not validate_url(None)
    assert not validate_url('example.com')  # Missing protocol

def test_short_code_generation():
    """Test short code generation utility functions"""
    # Test basic generation
    code = generate_short_code()
    assert len(code) == 6
    assert code.isalnum()
    
    # Test unique generation
    existing_codes = {'abc123', 'def456'}
    unique_code = generate_unique_short_code(existing_codes)
    assert unique_code not in existing_codes
    assert len(unique_code) == 6