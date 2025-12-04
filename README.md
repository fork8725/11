# AeroNetB Traceability Dashboard

This is a FastAPI-based dashboard for AeroNetB Aerospace to manage three core tables:
- Clients (客户表)
- Production Orders (生产订单表)
- Core Entity Relations (核心实体关联表)

It includes authentication with an admin seed user, a simple HTML/JS frontend, and SQLite storage.

## Prerequisites
- Windows, PowerShell 5.1+
- Python 3.8+
- A virtual environment with dependencies from `requirements.txt`
- For packaging to .exe: PyInstaller installed

## Quick Start (Dev)
1. Install dependencies
```powershell
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
2. Run the app
```powershell
python .\main.py
```
3. Open the dashboard
- Navigate to http://127.0.0.1:8000/dashboard

4. Login
- Username: admin
- Password: admin123

5. Use the tabs to view and manage data
- 客户表: /clients
- 生产订单表: /production-orders
- 核心实体关联表: /core-entity-relations

## API Overview
- Auth
  - POST /auth/login (OAuth2 password) -> Token
  - GET /me -> Current user
- Clients
  - GET /clients -> list
  - POST /clients (admin) -> create
  - DELETE /clients/{clientid} (admin) -> delete
- Production Orders
  - GET /production-orders -> list
  - POST /production-orders (admin) -> create
  - DELETE /production-orders/{orderid} (admin) -> delete
- Core Entity Relations
  - GET /core-entity-relations -> list
  - POST /core-entity-relations (admin) -> create
  - DELETE /core-entity-relations/{relationid} (admin) -> delete

## Build .exe
This repo includes `build_exe.py` which wraps PyInstaller with required data directories and hidden imports.

### Steps
1. Ensure PyInstaller is installed
```powershell
pip install pyinstaller
```
2. Run the build script
```powershell
python .\build_exe.py
```
3. Output
- The generated `main.exe` will be in the `dist` folder.
- The script also copies `static/` and `templates/` into `dist` for runtime access.

### Run the packaged app
```powershell
.\dist\main.exe
```
Then open http://127.0.0.1:8000/dashboard.

## Troubleshooting
- If `passlib` algorithms error in the packaged exe, ensure hidden import `passlib.handlers.pbkdf2` is included (it is in `build_exe.py`).
- If the dashboard cannot find `static` or `templates`, verify the directories exist in `dist` and that you run `main.exe` from `dist`.
- For port conflicts on 8000, stop other services or change the host/port in `main.py`.

## Notes
- SQLite DB file `app.db` is created alongside the executable when running.
- Admin seed happens at startup if no admin user exists.
- Minimal validation is enforced server-side; expand as needed.

