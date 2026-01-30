# BioNova AI - Quick Start Guide

## ✅ Recent Enhancements

### Authentication
- ✓ Removed hardcoded credentials - now uses proper database authentication
- ✓ Enhanced error handling with user-friendly messages
- ✓ Improved signup flow with validation
- ✓ Added success confirmation when redirecting from signup to login

### Professional UI
- ✓ Added your logo to all pages
- ✓ Upgraded fonts: **Inter** for body text, **Plus Jakarta Sans** for headings
- ✓ Enterprise-grade color palette and shadows
- ✓ Smooth transitions and professional animations
- ✓ Customentry scrollbars and accessibility features

### Premium Features ("Our Insight")
- ✓ Personalized AI recommendations based on saved therapeutic areas
- ✓ Fast Ollama integration (llama3.1:8b model)
- ✓ Search history tracking per user account
- ✓ Viewed papers history per user account

---

## 🚀 Starting the Application

### 1. Start Backend (Terminal 1)
```powershell
cd backend
.\.venv\Scripts\Activate.ps1   # Activate virtual environment
python main.py                  # Start FastAPI server
```

Backend will run at **http://localhost:8000**

### 2. Start Frontend (Terminal 2)
```powershell
cd frontend
npm run dev                     # Start Next.js dev server
```

Frontend will run at **http://localhost:3000**

### 3. Ensure Ollama is Running
```powershell
ollama run llama3.1:8b
```

---

## 🧪 Testing Authentication

### Test Signup
1. Navigate to http://localhost:3000/signup
2. Fill in:
   - Full Name: Test User
   - Email: test@example.com
   - Password: testpass123
   - Confirm Password: testpass123
3. Accept Terms
4. Click "Create Account"
5. ✅ Should redirect to login with success message

### Test Login
1. On login page (http://localhost:3000/login)
2. Enter credentials:
   - Email: test@example.com
   - Password: testpass123
3. Click "Sign in"
4. ✅ Should redirect to dashboard

### Test Premium Features
1. Login with test account
2. Navigate to Settings (/settings)
3. Click "Upgrade Now"
4. Select therapeutic areas (e.g., Heart, Lungs)
5. Save preferences
6. Return to Dashboard
7. ✅ "Our Insight" widget should show personalized recommendations

---

## 🔍 Database Verification

Connect to MySQL:
```sql
USE pubmed_monitor;

-- Check users table
SELECT id, email, role, is_active FROM users;

-- Verify password is hashed (bcrypt)
SELECT hashed_password FROM users LIMIT 1;

-- Check search history
SELECT * FROM search_history ORDER BY created_at DESC LIMIT 5;

-- Check view history
SELECT * FROM view_history ORDER BY viewed_at DESC LIMIT 5;
```

---

## 📊 API Endpoints

### Authentication
- `POST /auth/signup` - Create new user account
- `POST /auth/login` - Authenticate and get JWT token
- `GET /auth/me` - Get current user info 

### Premium Features
- `GET /premium/insights` - Get personalized AI recommendations (premium only)
- `POST /premium/upgrade` - Upgrade to premium
- `GET /premium/preferences` - Get saved preferences
- `POST /premium/preferences` - Save therapeutic area preferences

### History Tracking
- `GET /history/searches` - Get user's search history
- `POST /history/searches` - Record a new search
- `GET /history/viewed-papers` - Get recently viewed papers
- `POST /history/ viewed-papers` - Record a paper view

---

## 🎨 UI Features

### Professional Design Elements
- **Google Fonts**: Inter (body), Plus Jakarta Sans (headings)
- **Color Palette**: Enterprise blue (#1e40af, #3b82f6, #1e3a8a)
- **Shadows**: Multi-level professional shadows
- **Animations**: Smooth fade-ins, transitions (300ms cubic-bezier)
- **Components**: Badges, buttons, cards with consistent styling

### Branding
- Logo appears in navbar, login, and signup pages
- "Powered by Agilisium Consulting" tagline throughout
- Consistent BioNova AI branding

---

## ⚠️ Troubleshooting

### Authentication Not Working
1. Check backend is running: http://localhost:8000
2. Verify database connection in `.env`:
   ```
   DATABASE_URL=mysql+aiomysql://root:admin@localhost:3306/pubmed_monitor
   ```
3. Check CORS is enabled (already configured)
4. View browser console for errors

### Our Insight Not Showing
1. Ensure user is upgraded to premium
2. Check therapeutic areas are saved in settings
3. Verify Ollama is running: `ollama list`
4. Check backend logs for Ollama connection errors

### Database Tables Missing
Run migration:
```powershell
cd backend
python -c "import asyncio; from app.db import init_db; asyncio.run(init_db())"
```

---

## 📝 Next Steps

1. ✅ Test complete signup → login → dashboard flow
2. ✅ Verify premium features work
3. ✅ Check history tracking is recording searches
4. 🔄 Optimize Ollama response time (currently configured for llama3.1:8b)
5. 🔄 Add more sample papers to database for better recommendations

---

For further questions, check `SETUP_COMPLETE.md` or the implementation plan.
