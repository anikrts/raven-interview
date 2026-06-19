import os
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
os.environ["FLAGS_use_mkldnn"] = "0"
os.environ["FLAGS_use_mkldnn_bfloat16"] = "0"
import pypdfium2 as pdfium
from paddleocr import PPStructure, PaddleOCR
import numpy as np

# Initialize PPStructure for advanced table extraction
table_engine = PPStructure(show_log=True, image_orientation=False, enable_mkldnn=False, layout=False)
# Initialize standard OCR for token confidences
ocr_engine = PaddleOCR(use_angle_cls=True, lang='en', enable_mkldnn=False)

def process_pdf(pdf_path: str):
    """
    Converts a PDF to images and extracts tables and text with bounding boxes.
    """
    pdf = pdfium.PdfDocument(pdf_path)
    
    document_data = []
    
    for page_num in range(len(pdf)):
        page = pdf[page_num]
        # Render page to PIL Image at 3x scale (~216 DPI) to ensure dense text is legible for OCR
        pil_image = page.render(scale=3).to_pil()
        
        open_cv_image = np.array(pil_image) 
        open_cv_image = open_cv_image[:, :, ::-1].copy() 
        
        # Run standard OCR to collect text regions and confidences
        page_tokens = []
        page_elements = []
        ocr_result = ocr_engine.ocr(open_cv_image, cls=True)
        if ocr_result and ocr_result[0]:
            for line in ocr_result[0]:
                box = line[0]
                text = line[1][0]
                conf = line[1][1]
                
                x_coords = [p[0] / 3.0 for p in box]
                y_coords = [p[1] / 3.0 for p in box]
                bbox = [min(x_coords), min(y_coords), max(x_coords), max(y_coords)]
                
                page_tokens.append({"text": text, "confidence": float(conf), "bbox": bbox})
                
                # Add text region for the heuristic spatial matcher
                page_elements.append({
                    "type": "text",
                    "bbox": bbox,
                    "text": text,
                    "confidence": float(conf)
                })
        
        # Run PPStructure specifically for table HTML
        result = table_engine(open_cv_image)
        
        if result:
            for region in result:
                region_type = region['type']
                bbox = [coord / 3.0 for coord in region['bbox']]
                
                if region_type == 'table':
                    # Extract HTML table from 'res'
                    html_table = region['res']['html']
                    page_elements.append({
                        "type": "table",
                        "bbox": bbox,
                        "html": html_table
                    })
                elif region_type == 'text' and 'res' in region:
                    # Text elements are already parsed above, ignore these
                    pass
                        
        document_data.append({
            "page": page_num + 1,
            "tokens": page_tokens,
            "elements": page_elements
        })
        
    return document_data
