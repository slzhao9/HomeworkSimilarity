import os
import sys
import re
import jieba
from docx import Document
from io import BytesIO

# Add current directory to path if needed
sys.path.append(os.getcwd())

from document_processor import DocumentProcessor

def diagnostic(file_path):
    print(f"--- Diagnostic for: {file_path} ---")
    
    if not os.path.exists(file_path):
        print("ERROR: File does not exist!")
        return

    # 1. Check Raw Extraction
    print("\n[Step 1] Raw Text Extraction")
    try:
        doc = Document(file_path)
        paras = doc.paragraphs
        tables = doc.tables
        
        print(f"Number of paragraphs: {len(paras)}")
        print(f"Number of tables: {len(tables)}")
        
        raw_text = []
        for i, para in enumerate(paras):
            t = para.text.strip()
            if t:
                raw_text.append(t)
                if i < 5: # Show first 5 non-empty paragraphs
                    print(f"Para {i} snippet: {t[:50]}...")
        
        for i, table in enumerate(tables):
            print(f"Table {i} has {len(table.rows)} rows.")
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        raw_text.append(cell.text.strip())

        combined_raw = "".join(raw_text)
        print(f"Total raw characters extracted: {len(combined_raw)}")
        if len(combined_raw) > 0:
            print(f"Raw text sample (first 100 chars): {combined_raw[:100]}")
        else:
            print("WARNING: No text found in paragraphs or tables!")

    except Exception as e:
        print(f"CRITICAL ERROR during docx reading: {e}")
        return

    # 2. Check Image Extraction
    print("\n[Step 2] Image Extraction")
    images = DocumentProcessor.get_docx_images(file_path)
    print(f"Number of images found: {len(images)}")

    # 3. Check Pre-processing (Filtering)
    print("\n[Step 3] Pre-processing (Filtering alphanumerics)")
    text_no_alpha = re.sub(r'[0-9a-zA-Z]', '', combined_raw)
    print(f"Characters remaining after removing [0-9a-zA-Z]: {len(text_no_alpha)}")
    if len(combined_raw) > 0 and len(text_no_alpha) == 0:
        print("ALERT: All extracted text was alphanumeric! (e.g. only English code or numbers)")

    # 4. Check Segmentation
    print("\n[Step 4] Segmentation and Final Filtering")
    tokens = jieba.lcut(text_no_alpha)
    print(f"Total tokens from jieba: {len(tokens)}")
    
    filtered = [w.strip() for w in tokens if w.strip() and re.match(r'[\u4e00-\u9fa5]+', w)]
    print(f"Total tokens after Chinese-only filtering: {len(filtered)}")
    
    if len(filtered) > 0:
        print(f"Final token sample: {filtered[:10]}")
    else:
        print("RESULT: 0 valid words found for similarity calculation.")
        print("Reason: Document likely contains no Chinese characters.")

if __name__ == "__main__":
    target = "/Users/zhaoshiliang/work/HomeworkSimilarity/error/20230306238-陈雅静-单片机实验1.docx"
    diagnostic(target)
