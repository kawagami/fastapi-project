import os
import psycopg
from redis import Redis

DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_URL = os.getenv("REDIS_URL")


def get_db_connection():
    return psycopg.connect(DATABASE_URL)


def get_redis_client():
    return Redis.from_url(REDIS_URL)
