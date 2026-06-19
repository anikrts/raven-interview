from paddleocr import PPStructureV3
import numpy as np

try:
    engine = PPStructureV3()
    print("PPStructureV3 instantiated successfully")
except Exception as e:
    print(f"Failed: {e}")
