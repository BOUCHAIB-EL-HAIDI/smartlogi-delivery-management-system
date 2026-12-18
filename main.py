
from fastapi import FastAPI

app = FastAPI(title="SmartLogi API")


@app.get("/")
def home():
    return {"message": "Welcome to SmartLogi API"}
