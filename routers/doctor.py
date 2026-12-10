from fastapi import APIRouter,HTTPException,status,Path
from pydantic import BaseModel,Field,EmailStr
from routers.auth import user_dependency,db_dependency
from sqlalchemy.orm import Session
from model import Users,GenderRole,UserRole,Doctors
from sqlalchemy.exc import IntegrityError

router=APIRouter(prefix="/doctor",tags=['Doctor'])

def primary_check(db:Session,user:dict):
    user_check=db.query(Users).filter(Users.id == user['id']).first()
    if not user_check :
        raise HTTPException(status_code=401,detail="user not found")
    if user_check.role not in [UserRole.ADMIN,UserRole.AGENT]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="not authorized")
    
def admin_primary_check(db:Session,user:dict):

    user_model=db.query(Users).filter(Users.id == user.get('id')).first()
    if not user_model :
        raise HTTPException(status_code=401,detail="user not found")
    if user_model.role != UserRole.ADMIN:
        raise HTTPException(status_code=401,detail="not authorized")
    
class DoctorDataValidation(BaseModel):
    first_name:str=Field(min_length=1,max_length=10)
    last_name:str=Field(min_length=1,max_length=10)
    speciality:str=Field(min_length=1,max_length=10)
    phone:str=Field(min_length=1,max_length=15)
    email:EmailStr
    fees:int=Field(gt=0,lt=5000)
    
    

@router.post("/create_Doctor",status_code=status.HTTP_201_CREATED)
def create_doctor (db:db_dependency,doctor_request:DoctorDataValidation,user:user_dependency):
    primary_check(db,user)
    check_mail= db.query(Doctors).filter(Doctors.email== doctor_request.email).first()
    if check_mail:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="the mail is already exist")
    check_phone= db.query(Doctors).filter(Doctors.phone == doctor_request.phone).first()
    if check_phone:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="the phone is already exist")
   
    new_doctor=Doctors(**doctor_request.model_dump())
        
    try:
        db.add(new_doctor)
        db.commit() 
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='doctor already exist')
    db.refresh(new_doctor)
    return new_doctor

@router.get("/read_all",status_code=status.HTTP_200_OK)
async def read_all(db:db_dependency,user:user_dependency):
    primary_check(db,user)
    doctors= db.query(Doctors).all()
    if not doctors:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="No doctors exist")
    return doctors

@router.get('/read_doctor/{doctor_id}')
async def read_doctor(db:db_dependency,user:user_dependency,doctor_id:int=Path(gt=0)):
    primary_check(db,user)
    doctor_model=db.query(Doctors).filter(Doctors.id == doctor_id).first()
    if doctor_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='doctor not found')
    return doctor_model
 
@router.put("/update_doctor/{doctor_id}")
async def update_doctor(db:db_dependency,user:user_dependency,
                         doctor_data:DoctorDataValidation,doctor_id:int=Path(gt=0)):
    primary_check(db,user)
    doctor_model=db.query(Doctors).filter(Doctors.id == doctor_id).first()
    if doctor_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='doctor not found')
    
    for key,value in doctor_data.model_dump().items():
        setattr (doctor_model,key,value)
    
    try:
        db.commit() 
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='doctor already exist')
    db.refresh(doctor_model)
    return doctor_model

@router.delete("/delete_doctor/{doctor_id}")
async def delete_doctor(db:db_dependency,user:user_dependency,doctor_id:int=Path(gt=0)):
    admin_primary_check(db,user)
    doctor_model=db.query(Doctors).filter(Doctors.id == doctor_id).first()
    if doctor_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='doctor not found')
    db.delete(doctor_model)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='can not delete')
    return {'message':'doctor is deleted successfully'}
    
    