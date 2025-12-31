import os
import chardet
from docx import Document
from io import BytesIO
import jieba

class DocumentProcessor:
    @staticmethod
    def read_txt(file_path):
        """Read txt file with automatic encoding detection."""
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read()
                result = chardet.detect(raw_data)
                encoding = result['encoding']
                if encoding is None:
                    encoding = 'utf-8'
                return raw_data.decode(encoding).replace('\r', '').replace('\n', '')
        except Exception as e:
            raise Exception(f"读取 txt 文件出错: {e}")

    @staticmethod
    def read_docx_text(file_path):
        """Read text from .docx file including tables."""
        try:
            doc = Document(file_path)
            full_text = []
            for para in doc.paragraphs:
                full_text.append(para.text)
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        full_text.append(cell.text)
            return "".join(full_text).replace('\r', '').replace('\n', '')
        except Exception as e:
            error_msg = str(e)
            if "Bad CRC-32" in error_msg or "File is not a zip file" in error_msg:
                raise Exception(f"警告: 文件损坏或格式异常 ({error_msg})")
            else:
                raise Exception(f"读取 docx 文件出错: {e}")

    @staticmethod
    def get_docx_images(file_path):
        """Extract images from .docx file as BytesIO streams."""
        images = []
        try:
            doc = Document(file_path)
            for rel in doc.part.rels.values():
                if "image" in rel.target_ref:
                    image_data = rel.target_part.blob
                    images.append(BytesIO(image_data))
        except Exception as e:
            # Corrupted images shouldn't crash the whole process
            pass 
        return images

    @staticmethod
    def read_file_text(file_path):
        """General file text reader supporting .txt and .docx."""
        if file_path.lower().endswith('.txt'):
            return DocumentProcessor.read_txt(file_path)
        elif file_path.lower().endswith('.docx'):
            return DocumentProcessor.read_docx_text(file_path)
        elif file_path.lower().endswith('.doc'):
            raise Exception(f"警告: 暂不支持旧版 .doc 格式 (仅支持 .docx 和 .txt)")
        return ""

    @staticmethod
    def segment(text, use_smart=True):
        """Segment Chinese text using jieba and filter tokens."""
        # Clean numeric and alpha characters to match Java logic
        import re
        text = re.sub(r'[0-9a-zA-Z]', '', text)
        
        if use_smart:
            tokens = jieba.lcut(text, cut_all=False)
        else:
            tokens = jieba.lcut(text, cut_all=True)
            
        # Filter tokens: remove whitespace and common punctuation
        # This matches the behavior where IK Analyzer usually ignores symbols
        filtered = [w.strip() for w in tokens if w.strip() and re.match(r'[\u4e00-\u9fa5]+', w)]
        return filtered
