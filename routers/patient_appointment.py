from fastapi import APIRouter,HTTPException,status,Path
from pydantic import BaseModel,Field
from routers.auth import user_dependency,db_dependency
from sqlalchemy.orm import Session
from model import Users,Patients,Doctors,DoctorSchedule,StatusRole,UserRole,PatientAppointments,WeekRole
from sqlalchemy.exc import IntegrityError
from datetime import date,time,datetime,timedelta

router=APIRouter(prefix="/patient_appointments",tags=["Patient_Appointment"])

def primary_check(db:Session,user:dict):
    user_check=db.query(Users).filter(Users.id == user['id']).first()
    if not user_check :
        raise HTTPException(status_code=401,detail="user not found")
    if user_check.role not in [UserRole.ADMIN,UserRole.AGENT]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="not authorized")

class RequestValidationData(BaseModel):
    appointment_date:date
    appointment_time:time
    doctor_id:int=Field(gt=0)
    patient_id:int=Field(gt=0)
    status:StatusRole

week_index={'Monday':0,'Tuesday':1,'Wednesday':2,'Thursday':3,'Friday':4,'Saturday':5,'Sunday':6}

def get_session_date(week_day:WeekRole,weeks_ahead:int):
    
    today=date.today()
    today_index=today.weekday()
    target_index=week_index[week_day]
    days_ahead=(target_index-today_index)%7
    days_ahead=days_ahead if days_ahead!=0 else 7
    target_date= today + timedelta(days=days_ahead)+timedelta(weeks=weeks_ahead)
    return target_date

def generate_session(db:Session,appointment_date:date,doctor_id:int,
                     start_time:time,end_time:time,time_slot:int):
    booked_sessions_list=[]
    booked_sessions=db.query(PatientAppointments).filter(PatientAppointments.doctor_id == doctor_id,
                                                         PatientAppointments.appointment_date == appointment_date).all()
    for session in booked_sessions:
        booked_sessions_list.append(session.appointment_time)
        
    start_time=datetime.combine(appointment_date,start_time)
    end_time=datetime.combine(appointment_date,end_time)
    sessions=[]
    current_time = start_time
    while current_time + timedelta(minutes=time_slot) <= end_time:
        sessions.append({'start_time':current_time.time(),
                         'status':'booked' if current_time.time() in booked_sessions_list else 'avilable'})
        current_time += timedelta(minutes=time_slot)
    return sessions
            

@ router.get('/session_date/{weeks_ahead}/{doctor_id}',status_code=200)
async def session_date(db:db_dependency,user:user_dependency,
                           weeks_ahead:int=Path(ge=0),doctor_id:int=Path(gt=0)):
    primary_check(db,user)
    doctor=db.query(Doctors).filter(Doctors.id == doctor_id). first()
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor not found")
    doctor_schedules=db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == doctor_id).all()
    if not doctor_schedules:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor has no Schedule")
    
    session_list=[]
    for schedule in doctor_schedules:
        appointment_date=get_session_date(schedule.week_day,weeks_ahead)
        session_slots= generate_session(db,appointment_date,doctor.id,
                         schedule.start_time,schedule.end_time,schedule.time_slot)
        
        session_list.append({"week_day":schedule.week_day,
                            'appointment_date':appointment_date,
                            'sessions':session_slots})
    return session_list
    
    
  
@router.post("/create_appointmrnt",status_code=201)
def create_appointment(db:db_dependency,user:user_dependency,appointment_request:RequestValidationData):
    primary_check(db,user)
    # check doctor registeration in database
    doctor=db.query(Doctors).filter(Doctors.id == appointment_request.doctor_id). first()
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor not found")
    # check doctor registeration in doctor_schedule
    doctor_schedules=db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == appointment_request.doctor_id).all()
    if not doctor_schedules:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor has no Schedule")
    # check patient registeration in database
    patient=db.query(Patients).filter(Patients.id == appointment_request.patient_id). first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="patient not found")
    
    #check appointment to be located in doctor working hours
    check_appointment_in_working_hours = db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == appointment_request.doctor_id,
                                                                         DoctorSchedule.week_day == appointment_request.appointment_date.strftime("%A"),
                                                                         DoctorSchedule.start_time <= appointment_request.appointment_time,
                                                                         DoctorSchedule.end_time > appointment_request.appointment_time).first()
    if not check_appointment_in_working_hours :
        raise HTTPException (status_code=status.HTTP_409_CONFLICT,detail="booking is out of workin hours")
    
    # check duplication 
    appointment_duplication=db.query(PatientAppointments).filter(PatientAppointments.doctor_id == appointment_request.doctor_id,
                                                     PatientAppointments.patient_id == appointment_request.patient_id,
                                                     PatientAppointments.appointment_date == appointment_request.appointment_date).first()
    if appointment_duplication:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='not allowed to duplicate appointment')
    

    # check ovelapping with exciting appointment
    overlapping=db.query(PatientAppointments).filter(PatientAppointments.doctor_id == appointment_request.doctor_id,
                                                     PatientAppointments.appointment_date == appointment_request.appointment_date,
                                                     PatientAppointments.appointment_time == appointment_request.appointment_time ).first()
    if overlapping:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='overlapping with exiting appointment')
        
    new_appointment=PatientAppointments(**appointment_request.model_dump())
    db.add(new_appointment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409,detail="appointment already exist")
    db.refresh(new_appointment)
    return new_appointment

@router.get("/read_all",status_code=200)
async def read_all(db:db_dependency,user:user_dependency):
    appointments=db.query(PatientAppointments).all()
    if not appointments:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="there is no appointments")
        
    if not appointments:
        raise HTTPException(status_code=404,detail='no appointments found')
    return appointments

    
@router.get("/read_patient_appointement",status_code=200)
async def read_patient_appointment(db:db_dependency,user:user_dependency,patient_phone:str):
    primary_check(db,user)
    patient=db.query(Patients).filter(Patients.phone == patient_phone).first()
    if patient is None:
         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="patient not found")
    appointments=db.query(PatientAppointments).filter(PatientAppointments.patient_id == patient.id).all()
    if not appointments :
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="no appointments")
    return appointments

class UpdateValidationData(BaseModel):
    appointment_date:date
    appointment_time:time
    doctor_id:int=Field(gt=0)
  

@router.put("/update_appointment/{appointment_id}",status_code=status.HTTP_200_OK)
async def update_appointment(db:db_dependency,user:user_dependency,
                             appointment_request:UpdateValidationData,appointment_id:int):
    primary_check(db,user)
    # check doctor registeration in database
    doctor=db.query(Doctors).filter(Doctors.id == appointment_request.doctor_id). first()
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor not found")
    # check doctor registeration in doctor_schedule
    doctor_schedules=db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == appointment_request.doctor_id).all()
    if not doctor_schedules:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="doctor has no Schedule")
    
    patient_appointment=db.query(PatientAppointments).filter(PatientAppointments.id == appointment_id).first()
    if not patient_appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="appointment not found")
        
    # check patient registeration in database
    patient=db.query(Patients).filter(Patients.id == patient_appointment.patient_id). first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="patient not found")
    
    #check appointment to be located in doctor working hours
    check_appointment_in_working_hours = db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == appointment_request.doctor_id,
                                                                            DoctorSchedule.week_day == appointment_request.appointment_date.strftime("%A"),
                                                                            DoctorSchedule.start_time <= appointment_request.appointment_time,
                                                                            DoctorSchedule.end_time > appointment_request.appointment_time).first()
    if not check_appointment_in_working_hours :
        raise HTTPException (status_code=status.HTTP_409_CONFLICT,detail="booking is out of workin hours")
     
    # check duplication 
    appointment_duplication=db.query(PatientAppointments).filter(PatientAppointments.id != patient_appointment.id,
                                                        PatientAppointments.doctor_id == appointment_request.doctor_id,
                                                        PatientAppointments.patient_id == patient.id,
                                                        PatientAppointments.appointment_date == appointment_request.appointment_date).first()
    if appointment_duplication:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='not allowed to duplicate appointment')
    

    # check ovelapping with exciting appointment
    overlapping=db.query(PatientAppointments).filter(PatientAppointments.doctor_id == appointment_request.doctor_id,
                                                        PatientAppointments.appointment_date == appointment_request.appointment_date,
                                                        PatientAppointments.appointment_time == appointment_request.appointment_time ).first()
    if overlapping:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='overlapping with exiting appointment')
    
    
    
    patient_appointment.appointment_date = appointment_request.appointment_date
    patient_appointment.appointment_time = appointment_request.appointment_time
    patient_appointment.doctor_id = appointment_request.doctor_id
    patient_appointment.status = StatusRole.CONFIRMED
    
    db.commit()
    db.refresh(patient_appointment)
    return patient_appointment
    

   
    
    
    
        
        
    
    
    
