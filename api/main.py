# api\main.py

from fastapi import FastAPI, Depends, HTTPException
from psycopg import AsyncConnection
from redis import Redis
# 引入更新後的依賴函數和初始化函數
from .db import (
    initialize_db_pool, 
    get_db_connection_from_pool, 
    pool, # 引入全域連線池變數
    initialize_redis_client,
    get_redis_client_dependency,
    redis_client # 引入全域 Redis 變數
)

api = FastAPI()

# --- 應用程式生命週期管理 ---

@api.on_event("startup")
async def startup_event():
    """在應用程式啟動時執行：初始化連線池和 Redis 客戶端"""
    await initialize_db_pool() # 🌟 修正: 加上 await
    initialize_redis_client()
    
    # 驗證連線池是否能獲取連線 (可選)
    if pool:
        try:
            # 預先建立一個連線以確保設定正確
            async with pool.connection():
                print("Database pool connection verified.")
        except Exception as e:
            print(f"Failed to verify database pool connection: {e}")
            # 可以在這裡決定是否讓應用程式啟動失敗
            # raise RuntimeError("Database connection verification failed.")

@api.on_event("shutdown")
async def shutdown_event():
    """在應用程式關閉時執行：關閉連線池"""
    if pool:
        await pool.close()
        print("Database connection pool closed.")
    if redis_client:
        # 註：Redis 客戶端通常不需要顯式關閉，但如果有長連線 (如 PubSub) 則需要
        pass 

# --- 路由與依賴注入 ---

@api.get("/")
def root():
    return {"message": "FastAPI is running!"}

# 🌟 PostgreSQL 測試路由 (已改為非同步)
@api.get("/db-test")
async def db_test(
    # 透過 Depends 注入一個從連線池取得的非同步連線
    conn: AsyncConnection = Depends(get_db_connection_from_pool)
):
    try:
        # 使用非同步連線執行操作
        async with conn.cursor() as cur:
            # 執行非同步查詢
            await cur.execute("SELECT NOW();")
            time = await cur.fetchone()
            
            # 連線 (conn) 會在請求結束後自動返回連線池
            return {"postgres_time": time[0]}
    except Exception as e:
        # 處理資料庫錯誤
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

# 🌟 Redis 測試路由
@api.get("/redis-test")
def redis_test(
    # 透過 Depends 注入單例的 Redis 客戶端
    r: Redis = Depends(get_redis_client_dependency)
):
    try:
        # Redis 客戶端通常是同步操作，可以直接使用
        r.set("hello", "world")
        # .decode() 是必要的，因為 Redis 會以 bytes 形式返回
        return {"redis": r.get("hello").decode()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Redis error: {e}")