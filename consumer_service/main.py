from fastapi import FastAPI

app = FastAPI(title="consumer_service")


@app.get("/health")
async def health():
    return {"status": "ok"}
