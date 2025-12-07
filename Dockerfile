FROM python:3.13-slim

# 🌟 關鍵修正：將工作目錄設置為 /app (api 的父目錄)
WORKDIR /app

# 複製並安裝依賴
COPY api/requirements.txt /app/requirements.txt 
RUN pip install --no-cache-dir -r requirements.txt

# 複製整個 api 套件到 /app/api
# 這樣 /app/ 下就有一個名為 api/ 的套件目錄
COPY api /app/api

# 啟動命令保持不變，因為它現在可以正確找到 /app/api
CMD ["uvicorn", "api.main:api", "--host", "0.0.0.0", "--port", "8000"]
