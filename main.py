from fastapi import FastAPI
from routers import user ,auth,patient,doctor,doctor_schedule,patient_appointment



app=FastAPI()
app.include_router(auth.router)
app.include_router(user.router)
app.include_router(patient.router)
app.include_router(doctor.router)
app.include_router(doctor_schedule.router)
app.include_router(patient_appointment.router)

@app.get("/")
async def health_check():
    return {"healthy":200}
