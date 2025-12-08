# api\main.py

from fastapi import FastAPI
# 引入更新後的依賴函數和初始化函數
from .db import (
    initialize_db_pool, 
    pool, # 引入全域連線池變數
    initialize_redis_client,
    redis_client # 引入全域 Redis 變數
)
from .routers import users, items # 假設你新增了 users.py 和 items.py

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

# --- 路由掛載 (新增這一塊) ---

# 將各個模組的路由掛載到應用程式中
api.include_router(users.router)
api.include_router(items.router)
