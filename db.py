import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://3Px4wxqsoyTaXTD.root:vPp7Ll0z6ml5qLLm@gateway01.ap-northeast-1.prod.aws.tidbcloud.com:4000/test",
)
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args={
        "ssl":{
            "ssl":True
        }
    }
)

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()
