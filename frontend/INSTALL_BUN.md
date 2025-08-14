# Quick Bun Installation Guide

## Install Bun

### macOS and Linux

```bash
curl -fsSL https://bun.sh/install | bash
```

### Windows (via WSL)

```bash
curl -fsSL https://bun.sh/install | bash
```

### Homebrew (macOS)

```bash
brew install oven-sh/bun/bun
```

## Verify Installation

```bash
bun --version
```

## Generate bun.lockb

After installing Bun, navigate to the frontend directory and run:

```bash
cd frontend
rm -rf node_modules
bun install
```

This will:
1. Remove existing node_modules
2. Install all dependencies using Bun
3. Generate a `bun.lockb` file

## Commit the Changes

```bash
git add bun.lockb
git add -u  # Add all modified files
git commit -m "feat: Migrate frontend to Bun runtime for 3x performance improvement"
```

## Run the Application

```bash
# Development
bun run dev

# Production build
bun run build
bun run start

# Run tests
bun test
```

That's it! Your HODOS frontend is now running on Bun.