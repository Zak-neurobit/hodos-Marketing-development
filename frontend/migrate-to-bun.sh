#!/bin/bash

# Migration script from npm to Bun

echo "🚀 Starting migration from npm to Bun..."

# Check if Bun is installed
if ! command -v bun &> /dev/null; then
    echo "❌ Bun is not installed. Please install Bun first:"
    echo "   curl -fsSL https://bun.sh/install | bash"
    exit 1
fi

echo "✅ Bun is installed: $(bun --version)"

# Backup existing files
echo "📦 Creating backups..."
if [ -f "package-lock.json" ]; then
    cp package-lock.json package-lock.json.backup
    echo "✅ Backed up package-lock.json"
fi

if [ -d "node_modules" ]; then
    echo "📁 Found existing node_modules directory"
fi

# Remove existing node_modules and lock files
echo "🧹 Cleaning up old files..."
rm -rf node_modules
rm -f bun.lockb

# Install dependencies with Bun
echo "📥 Installing dependencies with Bun..."
bun install

if [ -f "bun.lockb" ]; then
    echo "✅ Successfully created bun.lockb"
else
    echo "❌ Failed to create bun.lockb"
    exit 1
fi

# Verify installation
echo "🔍 Verifying installation..."
bun run type-check

# Run tests to ensure everything works
echo "🧪 Running tests..."
bun test

# Build the project
echo "🏗️  Building the project..."
bun run build

echo "✨ Migration completed successfully!"
echo ""
echo "Next steps:"
echo "1. Commit the new bun.lockb file"
echo "2. Update your CI/CD pipelines to use Bun"
echo "3. Update your deployment scripts"
echo "4. Remove package-lock.json when ready"
echo ""
echo "To remove npm artifacts:"
echo "   rm package-lock.json.backup"
echo "   rm package-lock.json"