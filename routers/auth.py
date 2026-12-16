from fastapi import APIRouter,Depends,HTTPException,Path
from starlette import status
from datetime import timedelta,datetime,UTC
from jose import jwt ,JWTError
from typing import Annotated
from fastapi.security import OAuth2PasswordRequestForm,OAuth2PasswordBearer
from database import SessionLocal
from sqlalchemy.orm import Session
from model import Users,UserRole
from passlib.context import CryptContext
from pydantic import BaseModel,Field,EmailStr
from sqlalchemy.exc import IntegrityError
import os
from dotenv import load_dotenv


load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM=os.getenv("ALGORITHM")


router=APIRouter(prefix="/auth",tags=["Auth"])
oauth2_bearer=OAuth2PasswordBearer(tokenUrl="/auth/token")
bcrypt_context=CryptContext(schemes=['bcrypt'],deprecated='auto')

def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency=Annotated[Session,Depends(get_db)]


    
    
def authenticate_user(username:str,password:str,db):
    user=db.query(Users).filter(Users.user_name == username).first()
    if not user:
        return False
    if not bcrypt_context.verify(password,user.hashed_password):
        return False
    return user
    

def create_access_token(user_name:str,use_role:str,user_id:int,time_delta:timedelta):
    expire_time=datetime.now(UTC)+time_delta
    paylod={
        'sub':user_name,
        'id':user_id,
        'role':use_role,
        'exp':expire_time    
    }
    
    token=jwt.encode(paylod,SECRET_KEY,algorithm=ALGORITHM)
    return token

def get_current_user(token:Annotated[str,Depends(oauth2_bearer)]):
    try:
        payload=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="not authorized")
    user_name=payload.get('sub')
    user_id=payload.get('id')
    user_role=payload.get('role')
    if not user_name or not user_id or not user_role :
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="not authorized")
    return{'sub':user_name,'id':user_id,'role':user_role}

user_dependency=Annotated[str,Depends(get_current_user)]

class AdminDataValidation(BaseModel):
    first_name:str=Field(min_length=1,max_length=10)
    last_name:str=Field(min_length=1,max_length=10)
    user_name:str=Field(min_length=1,max_length=20)
    password:str=Field(min_length=8,max_length=30)
    phone:str=Field(min_length=1,max_length=30)
    email:EmailStr
    
class AdminResponse(BaseModel):
    id:int
    first_name:str
    last_name:str
    user_name:str
    phone:str
    email:EmailStr
    role:UserRole
    

@router.post("/create_admin",status_code=status.HTTP_201_CREATED,response_model=AdminResponse)
def create_admin (db:db_dependency,user_request:AdminDataValidation,user:user_dependency):
    if user.get('role') != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="not authorized")
    check_username= db.query(Users).filter(Users.user_name== user_request.user_name).first()
    if check_username:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="username is already exist")
    check_mail= db.query(Users).filter(Users.email== user_request.email).first()
    if check_mail:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="the mail is already exist")
    check_phone= db.query(Users).filter(Users.phone == user_request.phone).first()
    if check_phone:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="the phone is already exist")
    

    new_admin=Users(
        user_name=user_request.user_name,
        first_name=user_request.first_name,
        last_name=user_request.last_name,
        phone=user_request.phone,
        email=user_request.email,
        role=UserRole.ADMIN,
        hashed_password=bcrypt_context.hash(user_request.password)
    )
    try:
        db.add(new_admin)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='user already exist')
    db.refresh(new_admin)
    return new_admin

class Token(BaseModel):
    access_token:str
    token_type:str

@router.post("/token",response_model=Token)
async def login_access_token(db:db_dependency,user_form:Annotated[OAuth2PasswordRequestForm,Depends()]):
    user=authenticate_user(user_form.username,user_form.password,db)
    if user is None:
        raise HTTPException(status_code=401,detail="not authorized")
    token= create_access_token(user.user_name,user.role.value,user.id,timedelta(minutes=30))
    return {'access_token':token,'token_type':'bearer'}

@router.get("/read_admin",status_code=status.HTTP_200_OK)
async def read_all_admins(db:db_dependency,user:user_dependency):
    admins=db.query(Users).all()
    if not admins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="no admins found")
    return admins

@router.delete("/delete_admin/{admin_id}",status_code=200)
async def delete_admin(db:db_dependency,user:user_dependency,admin_id:int=Path(gt=0)):
    admin=db.query(Users).filter(Users.id == admin_id).first()
    if not admin:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="admin not found")
    db.delete(admin)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="can not delete admin")
    return {'message':'admin is deleted successfully'}
    
    

    

    
    





    
    
    
    