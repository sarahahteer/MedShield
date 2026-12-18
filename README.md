# MedShield – Hospital Data Privacy Prototype

Educational prototype only. Do not enter real patient or employee data.

## Features
- Flask / Python web application
- Fernet encryption for patient and employee sensitive fields in SQLite
- Password hashing, login, CSRF protection
- Role-based access controls (Admin, Doctor, Nurse, HR, Receptionist)
- Audit log for important actions and denied access
- Admin-only privacy demo showing ciphertext and decrypted demo record

## Setup (Windows PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Demo logins
| Role | Username | Password |
|---|---|---|
| Admin | admin | admin12345 |
| Doctor | doctor | doctor12345 |
| Nurse | nurse | nurse12345 |
| HR | hr | hr12345 |
| Reception | reception | reception12345 |

Change these demo credentials before any presentation that exposes the application to other people.

## Important limitations
This is not a production healthcare system and is not HIPAA-certified or otherwise compliance-certified. Demo encryption key and secret are locally generated / development defaults, key management is not hardened, and the app is not designed for deployment with real data. Do not use real patient records.
