from fastapi import FastAPI

app = FastAPI(title="accounting_service")


@app.get("/health")
async def health():
    return {"status": "ok"}
