"""ShopSight API - Main FastAPI application."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from routers import health, search, sales, insight, planner, ops, mcp, sql, feedback
from db.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database connection on startup."""
    init_db()
    yield


app = FastAPI(
    title="ShopSight API",
    description="Search products, view sales history, and get LLM insights",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(health.router, tags=["health"])
app.include_router(search.router, prefix="/api", tags=["search"])
app.include_router(sales.router, prefix="/api", tags=["sales"])
app.include_router(insight.router, prefix="/api", tags=["insight"])
app.include_router(planner.router, prefix="/api", tags=["planner"])
app.include_router(ops.router, prefix="/api", tags=["ops"])
app.include_router(mcp.router, prefix="/api", tags=["mcp"])
app.include_router(sql.router, prefix="/api", tags=["sql"])
app.include_router(feedback.router, prefix="/api", tags=["feedback"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
