# 🚀 HODOS Marketing Platform - Quick Start Guide

**Last Updated: January 2025**

## What's Working Now

✅ **Backend API** - FastAPI with security middleware, rate limiting, and optimized database  
✅ **Frontend** - Next.js 14 with modern UI and responsive design  
✅ **Authentication** - JWT-based auth with secure password hashing  
✅ **Landing Page** - Beautiful marketing page at http://localhost:3002  
✅ **Login System** - Working login with demo credentials  
✅ **Dashboard** - Interactive dashboard with campaign management  

## 🎯 Quick Start (2 minutes)

### Option 1: Use the Setup Script
```bash
./setup.sh
./run.sh
```

### Option 2: Manual Start

**Terminal 1 - Backend:**
```bash
cd backend
source venv/bin/activate
python main_minimal.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

## 🔑 Demo Login Credentials

| User | Email | Password | Role |
|------|-------|----------|------|
| Admin | admin@hodos.demo | Admin123!@# | Full access |
| John | john@hodos.demo | User123!@# | Marketing Manager |
| Sarah | sarah@hodos.demo | User123!@# | Designer |

## 📍 Access Points

- **Frontend**: http://localhost:3002
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 🎨 Available Pages

1. **Landing Page** (`/`) - Marketing homepage with features
2. **Login** (`/login`) - Authentication with demo credentials
3. **Dashboard** (`/dashboard`) - Campaign overview and stats
4. **API Docs** (`http://localhost:8000/docs`) - Interactive API documentation

## 🛠️ Key Features Implemented

### Security
- ✅ Argon2 password hashing
- ✅ JWT authentication
- ✅ Rate limiting (100 req/min, 5 login attempts)
- ✅ Input validation & sanitization
- ✅ Security headers (XSS, CSRF protection)

### Performance
- ✅ Database connection pooling
- ✅ Redis caching ready
- ✅ Query optimization
- ✅ Response compression
- ✅ Frontend code splitting

### Developer Experience
- ✅ Hot reload for both frontend & backend
- ✅ TypeScript for type safety
- ✅ Comprehensive error handling
- ✅ Structured logging

## 🔧 Configuration

### Backend (.env)
```env
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite+aiosqlite:///./hodos_dev.db
OPENAI_API_KEY=your-openai-key
REDIS_URL=redis://localhost:6379
```

### Frontend (.env.local)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_NAME=HODOS Marketing
```

## 🚦 Testing the Platform

1. **Visit the Landing Page**: http://localhost:3002
2. **Click "Sign In"** in the top navigation
3. **Use Demo Credentials** (click the demo buttons)
4. **Explore the Dashboard** with mock campaign data

## 📊 API Examples

### Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@hodos.demo", "password": "Admin123!@#"}'
```

### Get User Info
```bash
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 🐛 Troubleshooting

### Backend Won't Start
- Check Python version: `python3 --version` (needs 3.8+)
- Reinstall dependencies: `pip install -r requirements-core.txt`
- Check port 8000 is free: `lsof -i :8000`

### Frontend Issues
- Clear npm cache: `npm cache clean --force`
- Delete node_modules: `rm -rf node_modules && npm install`
- Check port 3002 is free: `lsof -i :3002`

### Login Not Working
- Ensure backend is running on port 8000
- Check browser console for CORS errors
- Verify you're using the correct demo credentials

## 🎯 Next Steps

1. **Set up PostgreSQL** for production-ready database
2. **Configure Redis** for caching and rate limiting
3. **Add OpenAI API key** for AI features
4. **Deploy with Docker** using docker-compose.yml
5. **Set up monitoring** with Sentry or similar

## 🤝 Need Help?

- API Documentation: http://localhost:8000/docs
- Check logs in terminal for errors
- Review security settings in `backend/core/security.py`
- Frontend components in `frontend/src/app/`

---

**Ready to build amazing marketing campaigns with AI! 🚀**