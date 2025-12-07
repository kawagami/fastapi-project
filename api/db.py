# api\db.py

import os
# 從 psycopg_pool 引入非同步連線池
from psycopg_pool import AsyncConnectionPool
from redis import Redis

# 設定變數
DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_URL = os.getenv("REDIS_URL")

# 全域連線池變數
pool: AsyncConnectionPool | None = None

# --- PostgreSQL 連線池 ---

# 1. 初始化連線池 (在應用程式啟動時呼叫)
async def initialize_db_pool(): # 🌟 修正: 加上 async
    global pool
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL environment variable not set.")
        
    # 創建 AsyncConnectionPool (現在是實例化，還沒開啟連線)
    pool = AsyncConnectionPool(
        conninfo=DATABASE_URL,
        min_size=5, 
        max_size=20,
        timeout=5, 
    )
    # 🌟 關鍵修正: 顯式地開啟連線池
    await pool.open()
    print("Database connection pool initialized.")

# 2. 實作 FastAPI 的依賴注入生成器
async def get_db_connection_from_pool():
    """
    用於 FastAPI Dependency Injection，從連線池獲取非同步連線。
    """
    if pool is None:
        raise RuntimeError("Database pool not initialized.")

    # 🌟 使用 'async with pool.connection()' 自動獲取和釋放連線
    async with pool.connection() as conn:
        try:
            yield conn  # 將連線提供給路由
        finally:
            # 退出時連線會自動返回連線池 (無需手動 conn.close())
            pass

# --- Redis 客戶端 ---

# 將 Redis 客戶端設為全域單例
redis_client: Redis | None = None

def initialize_redis_client():
    global redis_client
    if not REDIS_URL:
        raise ValueError("REDIS_URL environment variable not set.")
    
    # 創建 Redis 客戶端
    redis_client = Redis.from_url(REDIS_URL)
    print("Redis client initialized.")
    
# 實作 Redis 依賴
def get_redis_client_dependency() -> Redis:
    if redis_client is None:
        raise RuntimeError("Redis client not initialized.")
    return redis_client
