from fastapi import FastAPI

app = FastAPI(
    title="Camp Operations Manager",
    description="Company-wide operational management platform",
    version="0.1.0",
)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "application": "Camp Operations Manager",
        "version": "0.1.0",
    }


@app.get("/")
async def root():
    return {
        "message": "Camp Operations Manager API",
        "documentation": "/docs",
    }
