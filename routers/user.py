from routers.auth import db_dependency,user_dependency,bcrypt_context
from fastapi import HTTPException,status,APIRouter,Path
from model import Users,UserRole
from pydantic import BaseModel,EmailStr,Field
from passlib.context import CryptContext
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


router=APIRouter(prefix='/user',tags=['User'])
bcrypt_context=CryptContext(schemes=['bcrypt'],deprecated='auto')

def admin_primary_check(db:Session,user:dict):
    if not user:
        raise HTTPException(status_code=401,detail="not authenticated")
    user_model=db.query(Users).filter(Users.id == user.get('id')).first()
    if not user_model :
        raise HTTPException(status_code=401,detail="user not found")
    if user_model.role != UserRole.ADMIN:
        raise HTTPException(status_code=401,detail="not authorized")
    
def general_primary_check(db:Session,admin_agent:dict):
    if not admin_agent:
        raise HTTPException(status_code=401,detail="not authenticated")
    admin_agent_check=db.query(Users).filter(Users.id == admin_agent.get('id')).first()
    if not admin_agent_check :
        raise HTTPException(status_code=401,detail="user not found")

        
class UserDataValidation(BaseModel):
    first_name:str=Field(min_length=1,max_length=10)
    last_name:str=Field(min_length=1,max_length=10)
    user_name:str=Field(min_length=1,max_length=20)
    password:str=Field(min_length=8,max_length=30)
    phone:str=Field(min_length=1,max_length=30)
    email:EmailStr
    role:UserRole
    
class PassWordValidation(BaseModel):

    old_password:str=Field(min_length=8,max_length=30)
    new_password:str=Field(min_length=8,max_length=30)
    

    
class UserResponse(BaseModel):
    id:int
    first_name:str
    last_name:str
    user_name:str
    phone:str
    email:EmailStr
    role:UserRole
    

@router.post("/create_user",status_code=status.HTTP_201_CREATED,response_model=UserResponse)
def create_user (db:db_dependency,user_request:UserDataValidation,user:user_dependency):
    admin_primary_check(db,user)
    check_username= db.query(Users).filter(Users.user_name== user_request.user_name).first()
    if check_username:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="username is already exist")
    check_mail= db.query(Users).filter(Users.email== user_request.email).first()
    if check_mail:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="the mail is already exist")
    check_phone= db.query(Users).filter(Users.phone == user_request.phone).first()
    if check_phone:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="the phone is already exist")
    if user_request.role == UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="not authorization")
        
    

    new_user=Users(
        user_name=user_request.user_name,
        first_name=user_request.first_name,
        last_name=user_request.last_name,
        phone=user_request.phone,
        email=user_request.email,
        role=user_request.role,
        hashed_password=bcrypt_context.hash(user_request.password)
    )
    try:
        db.add(new_user)
        db.commit() 
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail='user already exist')
    db.refresh(new_user)
    return new_user


@router.get("/read_all",response_model=list[UserResponse])
async def read_all(db:db_dependency,user:user_dependency):
    general_primary_check(db,user)
    return db.query(Users).filter(Users.role != UserRole.ADMIN).all()

@router.get("/read_user/{user_id}",response_model=UserResponse)
async def read_user(db:db_dependency,user:user_dependency,user_id:int=Path(gt=0)):
    general_primary_check(db,user)
    user_model=db.query(Users).filter(Users.id == user_id).first()
    if user_model is None :
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")
    if user_model.role == UserRole.ADMIN :
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="not authorized")
    return user_model

@router.put('/update_user/{user_id}',response_model=UserResponse)
async def update_user(db:db_dependency,user:user_dependency,user_update:UserDataValidation,user_id:int=Path(gt=0)):
    admin_primary_check(db,user)
    user_model=db.query(Users).filter(Users.id == user_id).first()
    if user_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")
    if user_model.role == UserRole.ADMIN :
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="not authorized")
    
    user_model.first_name = user_update.first_name
    user_model.last_name = user_update.last_name
    user_model.user_name = user_update.user_name
    user_model.email = user_update.email
    user_model.phone = user_update.phone
    user_model.role = user_update.role
    user_model.hashed_password = bcrypt_context.hash(user_update.password)                                                                            
    
    return user_model


@router.delete("/delete_user/{user_id}",status_code=status.HTTP_200_OK)
async def delete_user(db:db_dependency,user:user_dependency,user_id:int=Path(gt=0)):
    admin_primary_check(db,user)
    user_model=db.query(Users).filter(Users.id == user_id).first()
    if user_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")
    if user_model.role == UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="not authorized")
    db.delete(user_model)
    try:
        db.commit()
    except IntegrityError :
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="can not deleted , related records exist")
    return {'message':'user deleted succesfully'}

# change user password (not authenticated to change admin password)

@router.put('/update_password/{user_id}',)
async def update_password(db:db_dependency,user:user_dependency,
                          password_update:PassWordValidation,user_id:int=Path(gt=0)):
    admin_primary_check(db,user)
    user_model=db.query(Users).filter(Users.id == user_id).first()
    if user_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")
    
    if user_model.role == UserRole.ADMIN :
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="not authorized")
    
    if not bcrypt_context.verify(password_update.old_password,user_model.hashed_password):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="old password not correct")
        

    user_model.hashed_password = bcrypt_context.hash(password_update.new_password)
    db.commit()
    db.refresh(user_model)                                                                            
    
    return {'message':'password updated successufully'}

                                                                                  
    
        
    
    
        
    
            
