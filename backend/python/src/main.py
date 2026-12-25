from fastapi import FastAPI, HTTPException, File, UploadFile #Uploadio,
from pydantic import BaseModel
import logic
import io

app = FastAPI()

class ScanRequest(BaseModel):
    folder_path: str
    threshold: int

@app.post("/analyze")
async def analyze_images(request: ScanRequest):
    try:
        duplicates = logic.find_duplicates(
            folder_path = request.folder_path,
            threshold = request.threshold
        )
        return {
            "status": "success",
            "data": duplicates
        }
    except Exception as e:
        raise HTTPException(status_code = 500, detail = str(e))


# class SimilarToRequest(BaseModel):
#     source_path: str
#     folder_path: str
#     threshold: int

# @app.post("/find-similar")
# async def find_similar(request: SimilarToRequest):
#     results = logic.find_similar_to_image(request.source_path, request.folder_path, request.threshold)
#     return {"status": "success", "data": results}


# @app.post("/find-similar-by-upload")
# async def find_similar_by_upload(folder_path: str, threshold: int = 8, file: UploadFile = File(...)):
#     contents = await file.read()
#     image = Image.open(io.BytesIO(contents))
#     source_hash = imagehash.phash(image)

#     results = logic.search_by_hash(source_hash, folder_path, threshold)

#     return {"status": "success", "data": results}
