# processor/services.py

import re
from PIL import Image
from transformers import pipeline
import pytesseract

# This is essential for Tesseract to work
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Your rounding logic (no changes needed)
def apply_custom_rounding(amount):
    if amount is None:
        return None
    a = int(amount)
    f = a % 10
    if f == 0:
        return a
    elif 1 <= f <= 5:
        return a - f + 5
    else:  # 6 to 9
        return a - f + 10

# The AI-powered function (Using Text Extraction and Post-Processing)
def extract_bill_data(image_path):
    """
    Extracts bill data using LayoutLM, with a Tesseract fallback that extracts 
    full text from the area and uses regex to find the parcel count.
    """
    bill_image = None
    try:
        # Load the pre-trained AI model
        qa_pipeline = pipeline(
            "document-question-answering",
            model="impira/layoutlm-document-qa"
        )

        # Open the image (used by both VQA and Tesseract)
        bill_image = Image.open(image_path)

        # --- VQA for TOTAL (Primary Extraction - No Change) ---
        question_total = "What is the TOTAL (Rs.)?"
        total_result = qa_pipeline(image=bill_image, question=question_total)
        total_answer = total_result[0]['answer'] if total_result else None
        
        total = None
        if total_answer:
            match = re.search(r'(\d+\.?\d*)', total_answer)
            if match:
                total = float(match.group(1))

        # --- VQA for PARCELS (Attempt) ---
        # Still run the VQA for parcels as a primary, fast attempt
        question_parcels = "What is the value for No. of parcels?"
        parcels_result = qa_pipeline(image=bill_image, question=question_parcels)
        parcels_answer = parcels_result[0]['answer'] if parcels_result else None
        
        parcels = None
        if parcels_answer:
            match = re.search(r'(\d+)', parcels_answer)
            if match:
                parcels = int(match.group(1))

        # --- TESSERACT FALLBACK (If VQA fails) ---
        if parcels is None and bill_image:
            print("🔍 Initiating Text Extraction & Regex Fallback...")
            
            # 1. Define a wider crop area to reliably capture the key and value
            # This area covers the entire section where the key-value pair is located.
            crop_area = (500, 480, 850, 650)
            
            # 2. Crop the image
            cropped_image = bill_image.crop(crop_area)
            
            # 3. Run Tesseract to get all text from this region (PSM 6: Assume a uniform block)
            tesseract_config = '--psm 6'
            tesseract_text = pytesseract.image_to_string(cropped_image, config=tesseract_config)
            
            # Clean the text (remove newlines, replace with spaces for easier searching)
            tesseract_text_clean = tesseract_text.replace('\n', ' ').strip()
            
            print(f"   Tesseract extracted text: '{tesseract_text_clean}'")

            # 4. Use REGEX to find the number immediately following "No. of parcels"
            # This regex is highly flexible to capture No. of parcels or No of parcels, 
            # with or without a colon, and captures the following digit.
            regex_pattern = r'[Nn]o[\. ]of[\s]parcels[\s]?:[\s]*(\d+)'
            match = re.search(regex_pattern, tesseract_text_clean, re.IGNORECASE)
            
            if match:
                parcels = int(match.group(1))
                print(f"   ✅ Regex Match Found: {parcels}")
            else:
                print("   ⚠️ Regex could not find 'No. of parcels' followed by a number.")

        # --- Final Output ---
        print(f"\n✅ AI Answer for Total: '{total_answer}' -> Extracted: {total}")
        print(f"✅ Final Parcels (VQA/Fallback): '{parcels_answer if parcels_answer else 'N/A'}' -> Extracted: {parcels}\n")

        return {"total": total, "parcels": parcels}

    except Exception as e:
        print(f"⚠️ Error processing image: {e}")
        return {"total": None, "parcels": None}