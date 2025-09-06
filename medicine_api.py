from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import csv
import os
from fastapi import UploadFile, File
from PIL import Image
import pytesseract
import io

app = FastAPI()

FILENAME = "medicines.csv"

# --- Data model ---
class Medicine(BaseModel):
    name: str
    usage: str
    symptoms: List[str]

# --- Helper functions ---
def init_csv():
    if not os.path.exists(FILENAME):
        with open(FILENAME, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "Usage", "Symptoms"])

def load_medicines() -> List[Medicine]:
    medicines = []
    if not os.path.exists(FILENAME):
        return medicines

    with open(FILENAME, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            medicines.append(Medicine(
                name=row["Name"],
                usage=row["Usage"],
                symptoms=[s.strip() for s in row["Symptoms"].split(',') if s.strip()]
            ))
    return medicines

def save_medicine(med: Medicine):
    with open(FILENAME, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([med.name, med.usage, ", ".join(med.symptoms)])

# Initialize CSV
init_csv()

# --- API Endpoints ---
@app.get("/")
def home():
    return {"message": "Welcome to the Medicine API"}

@app.get("/medicines")
def get_medicines(q: Optional[str] = None):
    medicines = load_medicines()
    if q:
        q = q.lower()
        medicines = [m for m in medicines if q in m.name.lower() or any(q in s.lower() for s in m.symptoms)]
    return medicines

@app.post("/medicines")
def add_medicine(med: Medicine):
    save_medicine(med)
    return {"message": f"{med.name} added successfully!"}

@app.get("/medicines/{name}")
def get_medicine(name: str):
    medicines = load_medicines()
    for m in medicines:
        if m.name.lower() == name.lower():
            return m
    raise HTTPException(status_code=404, detail="Medicine not found")

@app.delete("/medicines/{name}")
def delete_medicine(name: str):
    medicines = load_medicines()
    new_list = [m for m in medicines if m.name.lower() != name.lower()]

    if len(new_list) == len(medicines):
        raise HTTPException(status_code=404, detail="Medicine not found")

    # overwrite the file
    with open(FILENAME, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "Usage", "Symptoms"])
        for m in new_list:
            writer.writerow([m.name, m.usage, ", ".join(m.symptoms)])

    return {"message": f"{name} deleted successfully!"}

@app.post("/extract-text")
async def extract_text_api(file: UploadFile = File(...)):
    try:
        # Read uploaded image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))

        # Extract text using OCR
        text = pytesseract.image_to_string(image)

        return {"extracted_text": text.strip()}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR failed: {str(e)}")