from enum import StrEnum
from database import Base
from sqlalchemy import Column,Integer,String,Date,DateTime,Time,ForeignKey,Enum,CheckConstraint
from datetime import timezone,UTC,datetime
from database import engine

class UserRole(StrEnum):
    ADMIN= "admin"
    AGENT="agent"
    DOCTOR="doctor"
    PATIENT="patient"
    
class GenderRole(StrEnum):
    MALE= 'male'
    FEMALE= 'female'
    
class WeekRole(StrEnum):
    SATURDAY="Saturday"
    SUNDAY="Sunday"
    MONDAY= "Monday"
    TUESDAY= "Tuesday"
    WEDNESDAY="Wednesday"
    THURSDAY="Thursday"
    FRIDAY= "Friday"
    
class StatusRole(StrEnum):
    AVILABLE = "avilable"
    CONFIRMED= "confirmed"
    CANCELLED= "cancelled"
    COMPLETED= "completed"
    


class Patients(Base):
    __tablename__ = "patients"
   
    id=Column(Integer,primary_key=True)
    first_name=Column(String(100),nullable=False)
    last_name=Column(String(100),nullable=False)
    gender=Column(Enum(GenderRole),nullable=False)
    address=Column(String(100),nullable=True)
    age=Column(Integer,nullable=True)
    phone=Column(String(20),unique=True,nullable=False)
    email=Column(String(100),unique=True,nullable=False)
    created_at=Column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(UTC))
    created_by=Column(Integer,ForeignKey("users.id"),index=True,nullable=True)
    
class Doctors(Base):
    __tablename__ = "doctors"
    
    id=Column(Integer,primary_key=True)
    first_name=Column(String(100),nullable=False)
    last_name=Column(String(100),nullable=False)
    speciality=Column(String(100),nullable=False)
    phone=Column(String(20),unique=True,nullable=False)
    email=Column(String(100),unique=True,nullable=True)
    fees=Column(Integer,nullable=False)
    created_at=Column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(UTC))
    user_id=Column(Integer,ForeignKey("users.id"),index=True,nullable=True)
    
class Users(Base):
    __tablename__ = "users"
    
    id=Column(Integer,primary_key=True)
    first_name=Column(String(100),nullable=False)
    last_name=Column(String(100),nullable=False)
    user_name=Column(String(100),unique=True,nullable=False)
    hashed_password=Column(String(255),nullable=False)
    role=Column(Enum(UserRole),nullable=False)
    email=Column(String(100),unique=True,nullable=False)
    phone=Column(String(20),unique=True,nullable=False)
    created_at=Column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(UTC))
    
class DoctorSchedule(Base):
    __tablename__ = "doctor_schedule"
    
    id=Column(Integer,primary_key=True)
    week_day=Column(Enum(WeekRole),nullable=False)
    start_time=Column(Time,nullable=False)
    end_time=Column(Time,nullable=False)
    time_slot=Column(Integer,nullable=False)
    created_at=Column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(UTC))
    doctor_id=Column(Integer,ForeignKey("doctors.id"),nullable=False)
    
    
class PatientAppointments(Base):
    __tablename__ = "patient_appoimtment"
    id=Column(Integer,primary_key=True)
    appointment_date=Column(Date,nullable=False)
    appointment_time=Column(Time,nullable=False)
    doctor_id=Column(Integer,ForeignKey("doctors.id"),nullable=False,index=True)
    patient_id=Column(Integer,ForeignKey("patients.id"),nullable=False,index=True)
    created_at=Column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(UTC))
    status=Column(Enum(StatusRole),nullable=False,index=True)
    
# Base.metadata.create_all(bind=engine)
    
    
    
    
    
    
        
        
    
    
    
    