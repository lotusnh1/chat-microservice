from fastapi import FastAPI,HTTPException,Depends, WebSocketDisconnect,WebSocket,status,Depends
from app import models, schemas
from app.db import engine, get_db
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio
from app import getcreateroom
from app.Middleware import JWTMiddleware
from sqlalchemy.orm import Session
from typing import List
import asyncio
from redis.asyncio import Redis
from redis.exceptions import ConnectionError
import requests
from redis import asyncio as aioredis
import json
from app.models import Room
from uuid import UUID
from sqlalchemy import any_
from sqlalchemy import select
from celery import Celery
import pika


app = FastAPI()
REDIS_CHANEL="chat_channel"
redis=None
app.add_middleware(JWTMiddleware) 

    # RabbitMQ connection details
RABBITMQ_HOST = "rabbitmq"
RABBITMQ_PORT = 5672
RABBITMQ_USER = "guest"
RABBITMQ_PASS = "guest"

celery = Celery(
    __name__,
    broker="redis://127.0.0.1:6379/0",
    backend="redis://127.0.0.1:6379/0"
)

@celery.task
def publish_notification(message: dict):
    print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
    serialized_message = json.dumps(message)
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    connection = pika.BlockingConnection(
            pika.ConnectionParameters(host=RABBITMQ_HOST, port=RABBITMQ_PORT, credentials=credentials)
    )
    channel = connection.channel()

    # Declare an exchange (e.g., 'notifications_exchange' of type 'fanout')
    channel.exchange_declare(exchange='notifications_exchange', exchange_type='fanout')

     # Publish the message to the exchange
    channel.basic_publish(exchange='notifications_exchange', routing_key='', body=serialized_message)
    print(f" [x] Sent '{message}'")
    connection.close()



class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)


manager = ConnectionManager()


# Create tables
@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)
    global redis
    redis=await aioredis.from_url("redis://redis:6379",encoding="utf8",decode_responses=True)
    asyncio.create_task(redis_listener())
async def redis_listener():
    pubsub=redis.pubsub()
    await pubsub.subscribe(REDIS_CHANEL)
    async for message in pubsub.listen():
        if message['type']=='message':
            data=message['data']
            await manager.broadcast(data)
        









# @app.post("/rooms/", response_model=schemas.Room)
# async def create(room: schemas.RoomCreate, db: AsyncSession = Depends(get_db)):
#     return await getcreateroom.create_room(db, room)

@app.post("/rooms/")
def create_room(room: schemas.RoomCreate, db: Session = Depends(get_db)):
    db_item = models.Room(**room.dict())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

@app.get("/rooms/", response_model=list[schemas.RoomCreate])
async def read_items(db: AsyncSession = Depends(get_db)):
    stmt = select(Room)
    result = await db.execute(stmt)
    items = result.scalars().all()
    return items


# @app.get("/rooms/{room_id}/{user_uuid}")   
# async def get_user(session: AsyncSession, room_id: id, user_uuid: uuid):
#     stmt = select(User).where(
#         and_(
#             User.name == name,
#             User.email == email
#         )
#     )
#     result = await session.execute(stmt)
#     user = result.scalar_one_or_none()
#     return user


# @app.get("/rooms/{room_id}")   
# async def get_user(session: AsyncSession, room_id: id):
#     stmt = select(schemas.Room).where(
        
#          schemas.Room.id == room_id
           
        
#     )
#     result = await session.execute(stmt)
#     room = result.scalar_one_or_none()
#     return room


# def userـhas_permission(id: int,useruuid:uuid):
#      stmt = select(User).where(
#         and_(
#             schemas.Room.id == id,
#             schemas.Room. == email
#         )
#     )
#     result = await session.execute(stmt)
#     user = result.scalar_one_or_none()
#     return user
online_users=[]




async def room_exists(user_uuid:UUID,room_id:UUID,db: AsyncSession):

    query = select(Room).where(Room.id == room_id).where(user_uuid == any_(Room.members))
    result = await db.execute(query)
    room = result.scalar_one_or_none()
    if room is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="ًRoom does not exists!")
    return True


async def user_has_permision(websocket: WebSocket,db: AsyncSession):
  

    headers = websocket.headers
    auth_header = headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        jwt_token = auth_header[7:]
        # try:raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid request data")
        print(jwt_token)
        auth_verify_path = 'http://account:8001/auth/api/jwt/verify/'  
        verification = requests.post(auth_verify_path,json = {'token':jwt_token})
        print("*********************************************")
        print(verification.status_code)
        if verification.status_code!=200:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid request data")
        return True
    



@app.websocket("/ws/chat/{room_id}/{user_uuid}")
async def chatroom(websocket: WebSocket,user_uuid:UUID,room_id:UUID,db: AsyncSession = Depends(get_db)):
   
    
    
      
        await user_has_permision(websocket,db)
        await room_exists(user_uuid, room_id, db)
            
        await manager.connect(websocket)
            
        online_users.append(user_uuid)
        try:
     
            while True:
                 
                data = await websocket.receive_text()
                data=json.loads(data)
                publish_notification(data)
                await redis.publish(REDIS_CHANEL,json.dumps(data))
        except WebSocketDisconnect:
            manager.disconnect(websocket)
              



@app.on_event("shutdown")
async def shutdown():
    await redis.close()











