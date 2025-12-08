from typing import List, Optional
import json
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from psycopg import AsyncConnection # 用於 PostgreSQL 非同步操作
from redis import Redis # 用於 Redis 操作

# 假設這些依賴函數定義在 api/db.py 中
# 注意：這裡使用相對路徑，假設 items.py 與 db.py 在同一個父目錄下
from ..db import get_db_connection_from_pool, get_redis_client_dependency 

# --- Pydantic 模型定義 ---

class ItemBase(BaseModel):
    """商品基礎資料模型 (用於建立/更新)"""
    name: str
    description: Optional[str] = None
    price: float
    is_offer: Optional[bool] = None

class Item(ItemBase):
    """完整的商品資料模型 (包含 ID)"""
    id: int
    
    class Config:
        # 允許從 ORM 物件或資料庫查詢結果轉換
        from_attributes = True 

# --- APIRouter 實例化 ---

router = APIRouter(
    prefix="/items", # 所有路由都會以 /items 開頭
    tags=["items"], # 在 Swagger UI 中歸類
)

# --- 路由與邏輯 ---

### 1. 建立商品 (CREATE)

@router.post("/", response_model=Item, status_code=status.HTTP_201_CREATED)
async def create_item(
    item: ItemBase,
    conn: AsyncConnection = Depends(get_db_connection_from_pool)
):
    """
    建立新的商品項目。
    """
    try:
        query = """
        INSERT INTO items (name, description, price, is_offer) 
        VALUES (%s, %s, %s, %s) 
        RETURNING id, name, description, price, is_offer;
        """
        async with conn.cursor() as cur:
            await cur.execute(query, (item.name, item.description, item.price, item.is_offer))
            # 獲取插入後回傳的資料
            inserted_item_data = await cur.fetchone()
            if not inserted_item_data:
                raise HTTPException(status_code=500, detail="Failed to create item.")
                
            # 將結果轉換為 Item Pydantic 模型
            keys = [desc[0] for desc in cur.description]
            inserted_item_dict = dict(zip(keys, inserted_item_data))
            
            return Item(**inserted_item_dict)
    except Exception as e:
        # 實務上應記錄錯誤並回傳更友善的訊息
        raise HTTPException(status_code=500, detail=f"Database error during item creation: {e}")

### 2. 讀取單一商品 (READ - 搭配 Redis 快取)

@router.get("/{item_id}", response_model=Item)
async def read_item(
    item_id: int,
    conn: AsyncConnection = Depends(get_db_connection_from_pool),
    r: Redis = Depends(get_redis_client_dependency)
):
    """
    根據 ID 讀取商品，優先從 Redis 快取中獲取。
    """
    # 🌟 第一步: 嘗試從 Redis 快取中讀取
    cache_key = f"item:{item_id}"
    cached_data = r.get(cache_key)
    
    if cached_data:
        # 如果快取命中，直接返回快取結果
        print(f"Cache HIT for {cache_key}")
        item_dict = json.loads(cached_data)
        return Item(**item_dict)

    # 🌟 第二步: 快取未命中，從 PostgreSQL 讀取
    print(f"Cache MISS for {cache_key}, querying DB...")
    try:
        query = "SELECT id, name, description, price, is_offer FROM items WHERE id = %s;"
        async with conn.cursor() as cur:
            await cur.execute(query, (item_id,))
            item_data = await cur.fetchone()

            if item_data is None:
                raise HTTPException(status_code=404, detail="Item not found")

            # 將結果轉換為字典
            keys = [desc[0] for desc in cur.description]
            item_dict = dict(zip(keys, item_data))

            # 🌟 第三步: 將結果存入 Redis 快取 (設定 TTL，例如 60 秒)
            r.set(cache_key, json.dumps(item_dict), ex=60) 
            
            return Item(**item_dict)
            
    except HTTPException:
        # 確保 404 錯誤能正常傳遞
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error during item read: {e}")

### 3. 更新商品 (UPDATE - 搭配快取失效)

@router.put("/{item_id}", response_model=Item)
async def update_item(
    item_id: int,
    item: ItemBase,
    conn: AsyncConnection = Depends(get_db_connection_from_pool),
    r: Redis = Depends(get_redis_client_dependency)
):
    """
    更新商品資料，並清除 Redis 快取 (快取失效/Cache Invalidation)。
    """
    try:
        query = """
        UPDATE items SET name=%s, description=%s, price=%s, is_offer=%s 
        WHERE id = %s 
        RETURNING id, name, description, price, is_offer;
        """
        async with conn.cursor() as cur:
            await cur.execute(query, (item.name, item.description, item.price, item.is_offer, item_id))
            updated_item_data = await cur.fetchone()

            if updated_item_data is None:
                raise HTTPException(status_code=404, detail="Item not found")
            
            # 🌟 執行快取失效：刪除 Redis 中的舊快取
            cache_key = f"item:{item_id}"
            r.delete(cache_key)
            print(f"Cache invalidated for {cache_key}")

            keys = [desc[0] for desc in cur.description]
            updated_item_dict = dict(zip(keys, updated_item_data))
            
            return Item(**updated_item_dict)
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error during item update: {e}")

# ... 您可以繼續新增 /items/ 的 GET 列表、DELETE 刪除等路由 ...