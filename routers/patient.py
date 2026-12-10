from fastapi import APIRouter,HTTPException,status,Path
from pydantic import BaseModel,Field,EmailStr
from routers.auth import user_dependency,db_dependency
from sqlalchemy.orm import Session
from model import Users,GenderRole,Patients,UserRole
from sqlalchemy.exc import IntegrityError

router=APIRouter(prefix="/patient",tags=["Patient"])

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
        



class PatientDataValidation(BaseModel):
    first_name:str=Field(min_length=1,max_length=10)
    last_name:str=Field(min_length=1,max_length=10)
    gender:str=GenderRole
    address:str=Field(min_length=1,max_length=100)
    phone:str=Field(min_length=1,max_length=15)
    email:EmailStr
    age:int=Field(gt=0,lt=150)
    
    

@router.post("/create_Patient",status_code=status.HTTP_201_CREATED)
def create_Patient (db:db_dependency,patient_request:PatientDataValidation,user:user_dependency):
    primary_check(db,user)
    check_mail= db.query(Patients).filter(Patients.email== patient_request.email).first()
    if check_mail:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="the mail is already exist")
    check_phone= db.query(Patients).filter(Patients.phone == patient_request.phone).first()
    if check_phone:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="the phone is already exist")
   
    new_patient=Patients(**patient_request.model_dump())
        
    try:
        db.add(new_patient)
        db.commit() 
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='Patients already exist')
    db.refresh(new_patient)
    return new_patient


@router.get("/read_all",status_code=status.HTTP_200_OK)
async def read_all(db:db_dependency,user:user_dependency):
    primary_check(db,user)
    patients= db.query(Patients).all()
    if not patients:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="No patients exist")
    return patients

@router.get('/read_patient/{patient_id}')
async def read_patient(db:db_dependency,user:user_dependency,patient_id:int=Path(gt=0)):
    primary_check(db,user)
    patient_model=db.query(Patients).filter(Patients.id == patient_id).first()
    if patient_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='patient not found')
    return patient_model

@router.put("/update_patient/{patient_id}")
async def update_patient(db:db_dependency,user:user_dependency,
                         patient_data:PatientDataValidation,patient_id:int=Path(gt=0)):
    primary_check(db,user)
    patient_model=db.query(Patients).filter(Patients.id == patient_id).first()
    if patient_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='patient not found')
    
    for key,value in patient_data.model_dump().items():
        setattr (patient_model,key,value)
    
    try:
        db.commit() 
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='Patients already exist')
    db.refresh(patient_model)
    return patient_model

@router.delete("/delete_patient/{patient_id}")
async def delete_patient(db:db_dependency,user:user_dependency,patient_id:int=Path(gt=0)):
    admin_primary_check(db,user)
    patient_model=db.query(Patients).filter(Patients.id == patient_id).first()
    if patient_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='patient not found')
    db.delete(patient_model)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='can not delete')
    return {'message':'patient is deleted successfully'}
    
    
    
    
