from fastapi import FastAPI

app = FastAPI(title="Image Relevance Engine")


@app.get("/health")
def health():
    return {"status": "ok"}
