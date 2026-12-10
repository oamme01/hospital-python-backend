from fastapi import APIRouter,status,HTTPException,Path
from model import DoctorSchedule,Doctors,WeekRole,Users,UserRole
from sqlalchemy.orm import Session
from routers.auth import db_dependency,user_dependency
from pydantic import BaseModel,Field
from datetime import time,date,datetime
from sqlalchemy.exc import IntegrityError


router=APIRouter(prefix="/doctor_schedule",tags=["Doctor_Schedule"])

def primary_check(db:Session,user:dict):
    user_check=db.query(Users).filter(Users.id == user['id']).first()
    if not user_check :
        raise HTTPException(status_code=401,detail="user not found")
    if user_check.role not in [UserRole.ADMIN,UserRole.AGENT]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="not authorized")
    

class ScheduleDataValidation(BaseModel):
    week_day:WeekRole
    start_time:time
    end_time:time
    time_slot:int=Field(gt=0,description='slot length in minutes')
    doctor_id:int


class UpdateScheduleDataValidation(BaseModel):
    week_day:WeekRole
    start_time:time
    end_time:time
    time_slot:int=Field(gt=0,description='slot length in minutes')
 

@router.post("/create_schedule",status_code=status.HTTP_201_CREATED)
async def create_schedule (db:db_dependency,user:user_dependency,schedule_data:ScheduleDataValidation):
    primary_check(db,user)
    doctor_check=db.query(Doctors).filter(Doctors.id == schedule_data.doctor_id).first()
    if not doctor_check:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor not found")
    
    overlab_check=db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == schedule_data.doctor_id,
                                                   DoctorSchedule.week_day == schedule_data. week_day,
                                                   DoctorSchedule.end_time > schedule_data.start_time,
                                                   DoctorSchedule.start_time < schedule_data.end_time).first()
    if overlab_check :
        raise HTTPException(status_code=409,detail="overlaping with old schedule")
    doctor_schedule=DoctorSchedule(** schedule_data.model_dump())
    try:
        db.add(doctor_schedule)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409,detail="doctor already exist")
    db.refresh(doctor_schedule)
    return doctor_schedule

@router.get("/read_all",status_code=200)
async def read_all(db:db_dependency,user:user_dependency):
    primary_check(db,user)
    schedules=db.query(DoctorSchedule).all()
    if not schedules:
        raise HTTPException(status_code=404,detail="schedules not found")
    return schedules

@router.get("/read_schedule/{doctor_id}",status_code=200)
async def read_schedule(db:db_dependency,user:user_dependency,doctor_id:int=Path(gt=0)):
    primary_check(db,user)
    doctor_check=db.query(Doctors).filter(Doctors.id == doctor_id).first()
    if not doctor_check:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor not found")
    schedules=db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == doctor_id).all()
    if not schedules:
        raise HTTPException(status_code=404,detail="schedules not found")
    return schedules

@router.put("/update_schedule/{doctor_id}/{schedule_id}",status_code=200)
async def update_schedule(db:db_dependency,user:user_dependency,schedule_data:UpdateScheduleDataValidation,
                          doctor_id:int=Path(gt=0),schedule_id:int=Path(gt=0)):
    primary_check(db,user)
    doctor=db.query(Doctors).filter(Doctors.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor not found")
    schedule=db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == doctor_id,
                                                   DoctorSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="schedule not found")
    
    for key , value in schedule_data.model_dump().items():
        setattr (schedule,key,value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409,detail="schedule already exist")
    db.refresh(schedule)    
    return schedule

@router.delete("/delete_schedule/{doctor_id}/{schedule_id}",status_code=200)
async def delete_schedule(db:db_dependency,user:user_dependency,
                          doctor_id:int=Path(gt=0),schedule_id:int=Path(gt=0)):
    primary_check(db,user)
    doctor=db.query(Doctors).filter(Doctors.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor not found")
    schedule=db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == doctor_id,
                                                   DoctorSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="schedule not found")
    
    try:
        db.delete(schedule)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409,detail="schedule already exist")
     
    return {"message":"schedule deleted successfully"}
    
    
    
