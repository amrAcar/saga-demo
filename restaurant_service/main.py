from fastapi import FastAPI

app = FastAPI(title="restaurant_service")


@app.get("/health")
async def health():
    return {"status": "ok"}
