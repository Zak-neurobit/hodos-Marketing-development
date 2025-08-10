# Contributing to HODOS Marketing Platform

Thank you for your interest in contributing to HODOS Marketing! We welcome contributions from the community.

## How to Contribute

### 1. Fork the Repository
- Fork the repo to your GitHub account
- Clone your fork locally
```bash
git clone https://github.com/YOUR_USERNAME/hodos-marketing-platform.git
cd hodos-marketing-platform
```

### 2. Create a Branch
```bash
git checkout -b feature/your-feature-name
```

### 3. Make Your Changes
- Write clean, documented code
- Follow the existing code style
- Add tests for new features
- Update documentation as needed

### 4. Test Your Changes
```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

### 5. Commit Your Changes
```bash
git add .
git commit -m "feat: add amazing new feature"
```

Follow conventional commits:
- `feat:` new feature
- `fix:` bug fix
- `docs:` documentation changes
- `style:` formatting changes
- `refactor:` code refactoring
- `test:` test additions/changes
- `chore:` maintenance tasks

### 6. Push and Create PR
```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub.

## Development Setup

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Code Standards

### Python (Backend)
- Follow PEP 8
- Use type hints
- Document functions with docstrings
- Keep functions small and focused

### TypeScript (Frontend)
- Use TypeScript strict mode
- Follow React best practices
- Use functional components
- Implement proper error handling

### AI Integration
- Always validate AI outputs
- Implement rate limiting
- Cache responses when appropriate
- Handle API failures gracefully

## Testing

### Backend Testing
- Unit tests for all services
- Integration tests for API endpoints
- Mock external services
- Aim for 80%+ coverage

### Frontend Testing
- Component tests with React Testing Library
- E2E tests for critical flows
- Visual regression tests
- Accessibility tests

## Documentation

- Update README.md for new features
- Document API changes in OpenAPI/Swagger
- Add inline code comments for complex logic
- Update ARCHITECTURE.md for structural changes

## Pull Request Process

1. Ensure all tests pass
2. Update documentation
3. Add description of changes
4. Link related issues
5. Request review from maintainers

## Questions?

Feel free to open an issue for:
- Bug reports
- Feature requests
- Documentation improvements
- General questions

## License

By contributing, you agree that your contributions will be licensed under the MIT License.