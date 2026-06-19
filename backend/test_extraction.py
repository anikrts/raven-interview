import json
import os
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
import torch
from extractor import process_pdf
from matcher import heuristic_key_value_grouping

def test():
    pdf_path = "../pds-P818.pdf"
    if not os.path.exists(pdf_path):
        print("PDF not found!")
        return
        
    print("Processing PDF...")
    document_data = process_pdf(pdf_path)
    print(f"Extracted {len(document_data)} pages.")
    
    print("Grouping key-value pairs...")
    extracted_pairs = heuristic_key_value_grouping(document_data)
    
    print(f"Total extracted pairs: {len(extracted_pairs)}")
    for i, pair in enumerate(extracted_pairs):
        try:
            print(f"{i}. Key: '{pair['key']}' | Value: '{pair['value']}' (Conf: {pair['ocr_confidence']:.2f})")
        except:
            print(f"{i}. Key/Value contained unprintable characters")
        
if __name__ == "__main__":
    test()
