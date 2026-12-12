from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(title="职引 · UniCareer", description="示例模式，岗位均为虚构数据。")
app.include_router(router)
