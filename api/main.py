from fastapi import FastAPI
from db import get_db_connection, get_redis_client

api = FastAPI()

@api.get("/")
def root():
    return {"message": "FastAPI is running!"}

@api.get("/db-test")
def db_test():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT NOW();")
    time = cur.fetchone()
    cur.close()
    conn.close()
    return {"postgres_time": time}

@api.get("/redis-test")
def redis_test():
    r = get_redis_client()
    r.set("hello", "world")
    return {"redis": r.get("hello").decode()}
