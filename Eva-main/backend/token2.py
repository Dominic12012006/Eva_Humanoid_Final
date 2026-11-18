import os
import secrets
from dotenv import load_dotenv
from datetime import timedelta,timezone,datetime
from jose import JWTError,jwt
from . import schemas

# Set JWT_SECRET_KEY in .env. Without it a random key is made at each start,
# so logins stop being valid after a restart.
load_dotenv()
secret_key=os.getenv('JWT_SECRET_KEY') or secrets.token_hex(32)
my_algo='HS256'
access_token=30

def create_access_token(data:dict):
    to_encode=data.copy()
    expire=datetime.now(timezone.utc)+timedelta(minutes=access_token)
    to_encode.update({"exp":expire})
    encoded_jwt=jwt.encode(to_encode,secret_key,algorithm=my_algo)
    return encoded_jwt

def verify_token(token1:str,credentials_exception):
    try:
        payload=jwt.decode(token1,secret_key,algorithms=[my_algo])
        email:str=payload.get("sub")
        if email is None :
            raise credentials_exception
        token_data=schemas.TokenData(email=email)
        return token_data
    except JWTError:
        raise credentials_exception