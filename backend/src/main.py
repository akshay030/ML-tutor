from contextlib import asynccontextmanager
from fastapi import FastAPI

from src.database import Base, engine



from src.user.routes import router as user_router
from src.chat.routes import router as chat_router

from src.ai.retriever import initialize_retriever
from src.ai.workflow import build_graph
from fastapi.middleware.cors import CORSMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        app.state.graph = build_graph(initialize_retriever())

        yield
    finally:
        await engine.dispose()


app = FastAPI(
    title="ML Tutor API",
    description="Agentic RAG based ML Tutor",
    version="1.0.0",
    lifespan=lifespan
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(user_router)
app.include_router(chat_router)


@app.get("/")
async def root():
    return {"message": "ML Tutor API is running"}