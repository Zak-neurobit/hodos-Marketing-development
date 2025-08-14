# Bun Migration Guide

This guide documents the migration of the HODOS Marketing frontend from Node.js to Bun runtime.

## Why Bun?

- **3x faster runtime performance** compared to Node.js
- **Significantly faster package installation** (up to 25x faster than npm)
- **Built-in TypeScript support** without additional transpilation
- **Native test runner** with better performance
- **Smaller container images** due to single binary runtime
- **Better memory efficiency** for production deployments

## Migration Steps Completed

### 1. Package.json Updates
- ✅ Updated all npm scripts to use `bun run` commands
- ✅ Added Bun to engines requirement
- ✅ Added frozen lockfile scripts for CI/CD

### 2. Dockerfile Migration
- ✅ Changed base image from `node:20-alpine` to `oven/bun:1-alpine`
- ✅ Updated package manager commands to use Bun
- ✅ Added `BUN_ENV` environment variable
- ✅ Modified health check to use Bun

### 3. Configuration Files
- ✅ Created `bunfig.toml` with optimized settings for:
  - Package management
  - Runtime performance
  - Development server
  - Test runner
  - Build optimizations

### 4. CI/CD Pipeline Updates
- ✅ Updated GitHub Actions to use `oven-sh/setup-bun@v1`
- ✅ Changed cache configuration for Bun
- ✅ Updated all npm commands to bun equivalents

### 5. Docker Compose Updates
- ✅ Added `BUN_ENV` environment variables
- ✅ Updated development commands to use Bun

## Local Development Setup

### Installing Bun

```bash
# macOS/Linux
curl -fsSL https://bun.sh/install | bash

# Windows (WSL required)
curl -fsSL https://bun.sh/install | bash
```

### Running the Migration

1. Install Bun on your local machine
2. Navigate to the frontend directory
3. Run the migration script:

```bash
cd frontend
./migrate-to-bun.sh
```

This script will:
- Backup your existing `package-lock.json`
- Remove `node_modules`
- Install dependencies with Bun
- Generate `bun.lockb`
- Run tests to verify everything works

### Manual Migration Steps

If you prefer to migrate manually:

```bash
# Remove existing files
rm -rf node_modules
rm -f package-lock.json

# Install with Bun
bun install

# Verify installation
bun run type-check
bun test
bun run build
```

## Development Commands

All npm commands have been updated to use Bun:

```bash
# Development server
bun run dev

# Production build
bun run build

# Start production server
bun run start

# Run tests
bun test
bun run test:coverage

# Linting and formatting
bun run lint
bun run format

# Type checking
bun run type-check
```

## Docker Development

```bash
# Build and run with Docker Compose
docker-compose -f docker-compose.dev.yml up --build frontend

# Production build
docker-compose up --build frontend
```

## Performance Improvements

Expected improvements after migration:

1. **Installation Speed**: ~25x faster dependency installation
2. **Build Time**: ~2-3x faster builds
3. **Test Execution**: ~3x faster test runs
4. **Memory Usage**: ~30% reduction in production
5. **Container Size**: ~20% smaller Docker images

## Troubleshooting

### Common Issues

1. **Module Resolution Issues**
   - Bun uses a different module resolution algorithm
   - If you encounter issues, check `bunfig.toml` settings

2. **Binary Dependencies**
   - Some packages with native bindings may need updates
   - Use `bun add <package>` to reinstall problematic packages

3. **Environment Variables**
   - Bun automatically loads `.env` files
   - No need for `dotenv` package

### Rollback Plan

If you need to rollback to npm:

```bash
# Restore package-lock.json
cp package-lock.json.backup package-lock.json

# Remove Bun files
rm -f bun.lockb bunfig.toml

# Reinstall with npm
rm -rf node_modules
npm install

# Update scripts in package.json back to npm
# (manually revert the script changes)
```

## Next Steps

1. **Monitor Performance**: Track metrics after deployment
2. **Update Documentation**: Update team docs with Bun commands
3. **Team Training**: Ensure all developers have Bun installed
4. **CI/CD Validation**: Monitor build times and stability

## Resources

- [Bun Documentation](https://bun.sh/docs)
- [Bun with Next.js Guide](https://bun.sh/guides/ecosystem/nextjs)
- [Bun Performance Benchmarks](https://bun.sh/benchmarks)
- [Migration Examples](https://github.com/oven-sh/awesome-bun)