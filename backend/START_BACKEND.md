# Starting the Backend Server

## ✅ Correct Command

From the `backend` directory, run:

```powershell
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**OR** for development with auto-reload:

```powershell
python -m uvicorn main:app --reload
```

**OR** simple python runner:

```powershell
python main.py
```

---

## ❌ Common Mistakes

**WRONG** (will fail):
```powershell
uvicorn app.main:app  # ❌ File is main.py, not app/main.py
```

**CORRECT**:
```powershell
uvicorn main:app  # ✅ main.py is in current directory
```

---

## Server Info

- **URL**: http://localhost:8000
- **Docs**: http://localhost:8000/docs (Swagger UI)
- **Redoc**: http://localhost:8000/redoc

---

## Full Startup Steps

### 1. Activate Virtual Environment
```powershell
cd C:\GP\backend
.\.venv\Scripts\Activate.ps1
```

### 2. Start Server
```powershell
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### 3. Verify It's Working
Open browser to: http://localhost:8000

Should see:
```json
{
  "message": "BioNova AI Backend is active.",
  "branding": "Powered by Agilisium Consulting"
}
```

---

## Troubleshooting

### Database Connection Error
If you see MySQL connection errors, verify `.env`:
```
DATABASE_URL=mysql+aiomysql://root:admin@localhost:3306/pubmed_monitor
```

Make sure MySQL is running on port 3306.

### Port Already in Use
If port 8000 is busy:
```powershell
uvicorn main:app --reload --port 8001
```

### ImportError
Make sure you're in the `backend` directory:
```powershell
cd C:\GP\backend
```

And virtual environment is activated.
