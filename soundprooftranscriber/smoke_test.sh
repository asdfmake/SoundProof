#!/bin/bash
# smoke_test.sh - Post-deploy verification script
# Usage: ./smoke_test.sh [base_url] [timeout_seconds]
# Example: ./smoke_test.sh http://localhost:5000 30

set -e

BASE_URL="${1:-http://localhost:5000}"
TIMEOUT="${2:-30}"
RETRIES=5
RETRY_DELAY=2

echo "=== SoundProof Smoke Test ==="
echo "Base URL: $BASE_URL"
echo "Timeout: ${TIMEOUT}s"
echo ""

# Helper function for colored output
log_info() {
    echo "ℹ️  $1"
}

log_success() {
    echo "✓ $1"
}

log_error() {
    echo "✗ $1"
    exit 1
}

log_warn() {
    echo "⚠️  $1"
}

# Helper function to make HTTP requests
http_get() {
    local endpoint="$1"
    local attempt=0
    
    while [ $attempt -lt $RETRIES ]; do
        response=$(curl -s -w "\n%{http_code}" --max-time "$TIMEOUT" "$BASE_URL$endpoint" 2>&1 || echo "000")
        http_code=$(echo "$response" | tail -n 1)
        body=$(echo "$response" | sed '$d')
        
        if [ "$http_code" != "000" ]; then
            echo "$body|$http_code"
            return 0
        fi
        
        attempt=$((attempt + 1))
        if [ $attempt -lt $RETRIES ]; then
            log_warn "Connection attempt $attempt failed, retrying in ${RETRY_DELAY}s..."
            sleep "$RETRY_DELAY"
        fi
    done
    
    log_error "Failed to connect to $BASE_URL after $RETRIES attempts"
}

# Test 1: Health check (liveness probe)
log_info "Testing /healthz endpoint..."
response=$(http_get "/healthz")
http_code=$(echo "$response" | cut -d'|' -f2)
body=$(echo "$response" | cut -d'|' -f1)

if [ "$http_code" = "200" ]; then
    log_success "Health check passed (HTTP $http_code)"
    if echo "$body" | grep -q "ok"; then
        log_success "Health check response format valid"
    else
        log_warn "Health check response format unexpected: $body"
    fi
else
    log_error "Health check failed (HTTP $http_code): $body"
fi

# Test 2: Readiness check
log_info "Testing /readyz endpoint..."
response=$(http_get "/readyz")
http_code=$(echo "$response" | cut -d'|' -f2)
body=$(echo "$response" | cut -d'|' -f1)

if [ "$http_code" = "200" ] || [ "$http_code" = "503" ]; then
    log_success "Readiness check responded (HTTP $http_code)"
    if echo "$body" | grep -q "status"; then
        log_success "Readiness response format valid"
    fi
else
    log_error "Readiness check failed (HTTP $http_code): $body"
fi

# Test 3: Version endpoint
log_info "Testing /version endpoint..."
response=$(http_get "/version")
http_code=$(echo "$response" | cut -d'|' -f2)
body=$(echo "$response" | cut -d'|' -f1)

if [ "$http_code" = "200" ]; then
    log_success "Version check passed (HTTP $http_code)"
    if echo "$body" | grep -q "version"; then
        version=$(echo "$body" | grep -o '"version":"[^"]*"' | cut -d'"' -f4)
        log_success "Application version: $version"
    fi
else
    log_error "Version check failed (HTTP $http_code): $body"
fi

# Test 4: Welcome endpoint
log_info "Testing / endpoint..."
response=$(http_get "/")
http_code=$(echo "$response" | cut -d'|' -f2)
body=$(echo "$response" | cut -d'|' -f1)

if [ "$http_code" = "200" ]; then
    log_success "Welcome endpoint passed (HTTP $http_code)"
else
    log_warn "Welcome endpoint returned HTTP $http_code"
fi

# Test 5: Request ID header presence
log_info "Testing request ID tracking..."
header=$(curl -s -i --max-time "$TIMEOUT" "$BASE_URL/healthz" 2>&1 | grep -i "X-Request-ID" || echo "")
if [ -n "$header" ]; then
    log_success "Request ID header present: $header"
else
    log_warn "Request ID header not found in response"
fi

# Test 6: Invalid file upload (should fail gracefully)
log_info "Testing /transcribe validation..."
response=$(curl -s -w "\n%{http_code}" --max-time "$TIMEOUT" "$BASE_URL/transcribe" 2>&1 || echo "000")
http_code=$(echo "$response" | tail -n 1)
body=$(echo "$response" | sed '$d')

if [ "$http_code" = "400" ]; then
    log_success "Upload validation working (correctly rejected empty request with HTTP 400)"
else
    log_warn "Upload validation returned HTTP $http_code (expected 400)"
fi

# Summary
echo ""
echo "=== Smoke Test Complete ==="
log_success "All critical endpoints are responding"
echo ""
echo "Next steps:"
echo "  - Run full test suite: pytest tests/"
echo "  - Check logs: tail -f /var/log/soundproof.log"
echo "  - Test transcribe endpoint with valid audio file"
