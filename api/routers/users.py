# api/routers/users.py
from fastapi import APIRouter, Depends, HTTPException
from psycopg import AsyncConnection
from ..db import get_db_connection_from_pool # 假設 db.py 是一個級別

router = APIRouter(
    prefix="/users",
    tags=["users"],
)

@router.get("/me")
async def read_user_me(conn: AsyncConnection = Depends(get_db_connection_from_pool)):
    # 這裡只處理 /users/me 的邏輯
    # 使用 conn 查詢使用者資料
    return {"user": "current_user_data"}

# 其他所有 /users/ 相關的路由都放在這個檔案