#!/bin/bash

# SSH Setup Script for HODOS Marketing
# This script helps you set up SSH access to your production server

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}🔐 HODOS Marketing SSH Setup${NC}"
echo "=================================="

# Function to get EC2 instance details
get_ec2_info() {
    echo -e "${YELLOW}Getting EC2 instance information...${NC}"
    
    # Check if AWS CLI is installed
    if ! command -v aws &> /dev/null; then
        echo -e "${RED}AWS CLI not found. Please install it first:${NC}"
        echo "brew install awscli"
        exit 1
    fi
    
    # Get EC2 instances in us-east-2
    echo "Fetching EC2 instances in us-east-2..."
    aws ec2 describe-instances \
        --region us-east-2 \
        --filters "Name=instance-state-name,Values=running" \
        --query "Reservations[*].Instances[*].[InstanceId,PublicIpAddress,Tags[?Key=='Name'].Value|[0]]" \
        --output table
}

# Function to update SSH config
update_ssh_config() {
    local ip=$1
    local config_file="$HOME/.ssh/config"
    
    echo -e "${YELLOW}Updating SSH configuration...${NC}"
    
    # Backup existing config
    if [ -f "$config_file" ]; then
        cp "$config_file" "$config_file.backup"
        echo "Backed up existing config to $config_file.backup"
    fi
    
    # Update the IP in config
    sed -i '' "s/YOUR_EC2_PUBLIC_IP_HERE/$ip/g" "$config_file"
    echo -e "${GREEN}✅ SSH config updated with IP: $ip${NC}"
}

# Function to test SSH connection
test_connection() {
    echo -e "${YELLOW}Testing SSH connection...${NC}"
    
    if ssh -o ConnectTimeout=5 hodos-prod "echo 'Connection successful'" 2>/dev/null; then
        echo -e "${GREEN}✅ SSH connection successful!${NC}"
        
        # Get server info
        echo -e "${YELLOW}Server Information:${NC}"
        ssh hodos-prod "
            echo 'Hostname:' \$(hostname)
            echo 'OS:' \$(lsb_release -d | cut -f2)
            echo 'Memory:' \$(free -h | grep Mem | awk '{print \$2}')
            echo 'Disk:' \$(df -h / | tail -1 | awk '{print \$2}')
            echo 'CPU:' \$(nproc) cores
        "
    else
        echo -e "${RED}❌ SSH connection failed${NC}"
        echo "Please check:"
        echo "1. Your EC2 instance is running"
        echo "2. Security group allows SSH (port 22) from your IP"
        echo "3. The hodos-key.pem file is correct"
        exit 1
    fi
}

# Function to setup SSH agent
setup_agent() {
    echo -e "${YELLOW}Setting up SSH agent...${NC}"
    
    # Start ssh-agent if not running
    if [ -z "$SSH_AUTH_SOCK" ]; then
        eval "$(ssh-agent -s)"
    fi
    
    # Add key to agent
    ssh-add ~/.ssh/hodos-key.pem 2>/dev/null || true
    
    echo -e "${GREEN}✅ SSH agent configured${NC}"
}

# Main menu
main() {
    echo ""
    echo "Choose an option:"
    echo "1) Automatic setup (fetch EC2 info and configure)"
    echo "2) Manual setup (enter IP manually)"
    echo "3) Test existing connection"
    echo "4) View current SSH config"
    echo ""
    read -p "Enter choice [1-4]: " choice
    
    case $choice in
        1)
            get_ec2_info
            read -p "Enter the Public IP from above: " ip
            update_ssh_config "$ip"
            setup_agent
            test_connection
            ;;
        2)
            read -p "Enter your EC2 Public IP: " ip
            update_ssh_config "$ip"
            setup_agent
            test_connection
            ;;
        3)
            test_connection
            ;;
        4)
            echo -e "${YELLOW}Current SSH Configuration:${NC}"
            grep -A 10 "Host hodos-prod" ~/.ssh/config || echo "No hodos-prod configuration found"
            ;;
        *)
            echo -e "${RED}Invalid option${NC}"
            exit 1
            ;;
    esac
}

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"

# Check for SSH key
if [ ! -f "$HOME/.ssh/hodos-key.pem" ]; then
    echo -e "${RED}❌ SSH key not found at ~/.ssh/hodos-key.pem${NC}"
    echo "Please ensure your EC2 key pair is saved as hodos-key.pem"
    exit 1
fi

echo -e "${GREEN}✅ SSH key found${NC}"

# Run main function
main

echo ""
echo -e "${GREEN}Setup complete!${NC}"
echo ""
echo "You can now:"
echo "1. Connect to your server: ssh hodos-prod"
echo "2. Deploy your application: ./deploy.sh"
echo "3. View logs: ssh hodos-prod 'docker logs hodos-backend'"