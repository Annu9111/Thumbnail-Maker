from fastapi import FastAPI
import logging
from contextlib import asynccontextmanager
from database import create_tables 
from fastapi.middleware.cors import CORSMiddleware
from routes import router 

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield

app = FastAPI(lifespan=lifespan,title="Thumbnail Generator API", description="API for generating thumbnails from headshots and prompts.", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)