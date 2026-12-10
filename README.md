# Hospital Management Backend

A backend API for managing doctors, patients, and appointments, built with FastAPI and PostgreSQL.

## Features

- User registration and login with token-based authentication
- Doctor and patient management
- Doctor schedules
- Patient appointment booking

## Tech Stack

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Uvicorn

## Project Structure

```
.
├── main.py
├── database.py
├── model.py
├── requirements.txt
├── .env.example
└── routers/
    ├── auth.py
    ├── user.py
    ├── doctor.py
    ├── doctor_schedule.py
    ├── patient.py
    └── patient_appointment.py
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/oamme01/hospital-python-backend.git
cd hospital-python-backend
```

### 2. Create and activate a virtual environment

```bash
python -m venv fastapivenv
fastapivenv\Scripts\activate
```

On macOS or Linux, use `source fastapivenv/bin/activate` instead.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up environment variables

Copy `.env.example` to `.env` and fill in your own values:

```bash
copy .env.example .env
```

```env
DATABASE_URL=postgresql://username:password@localhost:5432/database_name
SECRET_KEY=your_secret_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### 5. Run the server

```bash
uvicorn main:app --reload
```

## API Documentation

After starting the server, open:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Author

Osama Ahmed
