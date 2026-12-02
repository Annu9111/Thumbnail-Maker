
from sqlmodel import SQLModel, create_engine, Session

# Database connection URL
DATABASE_URL = "sqlite:///./thumbnail_maker.db"

# Create database engine
engine = create_engine(
    DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False}
)


# Create all database tables
def create_tables():
    from models import Job, Thumbnail

    SQLModel.metadata.create_all(engine)


# Provide database session
def get_session():
    with Session(engine) as session:
        yield session
