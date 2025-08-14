#!/bin/bash
# SSL Testing Script for HODOS Marketing

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}HODOS Marketing SSL Test${NC}"
echo "=========================="
echo ""

# Function to test SSL
test_ssl() {
    local url=$1
    local name=$2
    
    echo -n "Testing $name... "
    
    # Check if site responds
    if curl -sSf -o /dev/null "$url" 2>/dev/null; then
        echo -e "${GREEN}✓ HTTPS Working${NC}"
        
        # Get certificate details
        echo "  Certificate info:"
        echo | openssl s_client -servername "${url#https://}" -connect "${url#https://}":443 2>/dev/null | openssl x509 -noout -subject -issuer -dates 2>/dev/null | sed 's/^/    /'
    else
        echo -e "${RED}✗ HTTPS Not Working${NC}"
    fi
    echo ""
}

# Test different endpoints
if [[ "$1" == "production" ]]; then
    echo "Testing Production SSL..."
    test_ssl "https://hodos.ai" "Main Domain"
    test_ssl "https://www.hodos.ai" "WWW Domain"
    test_ssl "https://app.hodos.ai" "App Subdomain"
    test_ssl "https://api.hodos.ai" "API Subdomain"
else
    echo "Testing Development SSL..."
    test_ssl "https://localhost" "Localhost"
    echo -e "${YELLOW}Note: You may see certificate warnings for self-signed certificates${NC}"
fi

# Test SSL protocols
echo "SSL Protocol Test:"
echo -n "  TLS 1.2: "
if echo | openssl s_client -tls1_2 -connect localhost:443 2>/dev/null | grep -q "Protocol.*TLSv1.2"; then
    echo -e "${GREEN}✓ Supported${NC}"
else
    echo -e "${RED}✗ Not Supported${NC}"
fi

echo -n "  TLS 1.3: "
if echo | openssl s_client -tls1_3 -connect localhost:443 2>/dev/null | grep -q "Protocol.*TLSv1.3"; then
    echo -e "${GREEN}✓ Supported${NC}"
else
    echo -e "${YELLOW}○ Not Supported (optional)${NC}"
fi

# Check certificate expiry
echo ""
echo "Certificate Expiry Check:"
if [[ -f "nginx/ssl/cert.pem" ]]; then
    expiry=$(openssl x509 -enddate -noout -in nginx/ssl/cert.pem | cut -d= -f2)
    echo "  Certificate expires: $expiry"
    
    # Check if expired
    if openssl x509 -checkend 0 -noout -in nginx/ssl/cert.pem; then
        echo -e "  Status: ${GREEN}✓ Valid${NC}"
    else
        echo -e "  Status: ${RED}✗ Expired${NC}"
    fi
else
    echo -e "  ${YELLOW}No certificate found${NC}"
fi