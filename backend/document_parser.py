"""
增强文档解析模块
支持：PDF(含扫描件)、Word、图片OCR、TXT、MD、Excel、CSV、HTML
"""

import os
import io
import re
import json
from typing import Optional, Dict, List, Tuple, Any
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ParsedDocument:
    """解析后的文档"""
    text: str
    source: str
    page_count: int = 1
    is_scanned: bool = False
    metadata: Dict = field(default_factory=dict)
    sections: List[Dict] = field(default_factory=list)  # 文档章节结构
    tables: List[List[List[str]]] = field(default_factory=list)  # 表格数据


@dataclass
class DocumentChunk:
    """文档分块"""
    content: str
    chunk_type: str  # 'text', 'table', 'heading', 'list'
    page: int
    section: str = ""  # 所属章节
    metadata: Dict = field(default_factory=dict)


class DocumentParser:
    """增强文档解析器 - 支持多格式"""
    
    SUPPORTED_EXTS = [
        '.txt', '.md', '.pdf', '.docx', '.doc', 
        '.png', '.jpg', '.jpeg', '.bmp', '.tiff',
        '.xlsx', '.xls', '.csv', '.html', '.htm',
        '.json', '.xml'
    ]
    
    def __init__(self):
        self.metadata = {}
        self._ocr_engine = None
        self._pdf_engine = None
    
    def _get_ocr_engine(self):
        """懒加载OCR引擎"""
        if self._ocr_engine is None:
            try:
                from paddleocr import PaddleOCR
                self._ocr_engine = PaddleOCR(
                    use_angle_cls=True, 
                    lang='ch', 
                    show_log=False,
                    use_gpu=False
                )
            except ImportError:
                raise ValueError("OCR需要安装 PaddleOCR: pip install paddleocr")
        return self._ocr_engine
    
    def parse(self, file_path: str, extract_structure: bool = True) -> ParsedDocument:
        """
        解析文档
        
        Args:
            file_path: 文件路径
            extract_structure: 是否提取文档结构（章节、表格等）
            
        Returns:
            ParsedDocument: 解析结果
        """
        ext = os.path.splitext(file_path)[1].lower()
        source = os.path.basename(file_path)
        
        if ext not in self.SUPPORTED_EXTS:
            raise ValueError(f"不支持的文件格式: {ext}。支持的格式: {', '.join(self.SUPPORTED_EXTS)}")
        
        # 根据文件类型选择解析器
        parsers = {
            '.txt': self._parse_text,
            '.md': self._parse_markdown,
            '.pdf': self._parse_pdf_enhanced,
            '.docx': self._parse_word_enhanced,
            '.doc': self._parse_word_legacy,
            '.png': self._parse_image,
            '.jpg': self._parse_image,
            '.jpeg': self._parse_image,
            '.bmp': self._parse_image,
            '.tiff': self._parse_image,
            '.xlsx': self._parse_excel,
            '.xls': self._parse_excel,
            '.csv': self._parse_csv,
            '.html': self._parse_html,
            '.htm': self._parse_html,
            '.json': self._parse_json,
            '.xml': self._parse_xml,
        }
        
        parser = parsers.get(ext)
        if parser:
            return parser(file_path, source, extract_structure)
        else:
            raise ValueError(f"无法解析的文件格式: {ext}")
    
    def _parse_text(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """解析文本文件"""
        # 尝试多种编码
        encodings = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'utf-16', 'latin-1']
        text = None
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    text = f.read()
                    break
            except (UnicodeDecodeError, UnicodeError):
                continue
        
        if text is None:
            raise ValueError(f"无法识别文件编码: {source}")
        
        sections = []
        if extract_structure:
            sections = self._extract_text_structure(text)
        
        return ParsedDocument(
            text=text,
            source=source,
            page_count=1,
            is_scanned=False,
            metadata={'format': 'text', 'encoding': encoding},
            sections=sections
        )
    
    def _parse_markdown(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """解析Markdown文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        sections = []
        if extract_structure:
            # 提取标题结构
            heading_pattern = r'^(#{1,6}\s+.+)$'
            lines = text.split('\n')
            current_section = {"title": "正文", "content": [], "level": 0}
            
            for line in lines:
                match = re.match(heading_pattern, line)
                if match:
                    if current_section["content"]:
                        sections.append(current_section)
                    level = len(match.group(1).split()[0])
                    title = match.group(1).lstrip('#').strip()
                    current_section = {"title": title, "content": [], "level": level}
                else:
                    current_section["content"].append(line)
            
            if current_section["content"]:
                sections.append(current_section)
            
            # 合并内容
            for section in sections:
                section["content"] = '\n'.join(section["content"]).strip()
        
        return ParsedDocument(
            text=text,
            source=source,
            page_count=1,
            is_scanned=False,
            metadata={'format': 'markdown'},
            sections=sections
        )
    
    def _parse_pdf_enhanced(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """增强版PDF解析 - 优先使用 PyMuPDF"""
        try:
            import fitz  # PyMuPDF
            return self._parse_with_pymupdf(file_path, source, extract_structure)
        except ImportError:
            pass
        
        # 回退到 PyPDF2
        try:
            import PyPDF2
            return self._parse_with_pypdf2(file_path, source)
        except ImportError:
            raise ValueError("读取 PDF 需要安装 PyMuPDF: pip install pymupdf")
    
    def _parse_with_pymupdf(self, file_path: str, source: str, extract_structure: bool) -> ParsedDocument:
        """使用 PyMuPDF 解析PDF - 支持扫描件检测和OCR"""
        import fitz
        
        doc = fitz.open(file_path)
        text_parts = []
        tables = []
        sections = []
        scanned_pages = 0
        page_count = len(doc)
        
        for page_num in range(page_count):
            page = doc[page_num]
            
            # 提取文本
            page_text = page.get_text()
            
            # 检测是否为扫描页（文字太少）
            if len(page_text.strip()) < 50:
                scanned_pages += 1
                # 尝试OCR
                ocr_text = self._ocr_pdf_page_enhanced(page)
                if ocr_text:
                    page_text = ocr_text
            
            if page_text.strip():
                text_parts.append(f"\n--- 第{page_num+1}页 ---\n{page_text}")
            
            # 提取表格
            if extract_structure:
                page_tables = page.find_tables()
                if page_tables and page_tables.tables:
                    for table in page_tables.tables:
                        tables.append(table.extract())
        
        doc.close()
        
        full_text = '\n'.join(text_parts)
        is_scanned = scanned_pages > page_count / 2
        
        # 提取章节结构
        if extract_structure and full_text:
            sections = self._extract_legal_structure(full_text)
        
        return ParsedDocument(
            text=full_text,
            source=source,
            page_count=page_count,
            is_scanned=is_scanned,
            metadata={
                'format': 'pdf',
                'parser': 'PyMuPDF',
                'scanned_pages': scanned_pages,
                'has_tables': len(tables) > 0
            },
            sections=sections,
            tables=tables
        )
    
    def _parse_with_pypdf2(self, file_path: str, source: str) -> ParsedDocument:
        """使用 PyPDF2 解析PDF"""
        import PyPDF2
        
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            page_count = len(reader.pages)
            text = ''
            
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text += f"\n--- 第{i+1}页 ---\n" + page_text
            
            # 检测是否为扫描件
            is_scanned = len(text.strip()) < page_count * 50
            
            return ParsedDocument(
                text=text,
                source=source,
                page_count=page_count,
                is_scanned=is_scanned,
                metadata={'format': 'pdf', 'parser': 'PyPDF2'}
            )
    
    def _ocr_pdf_page_enhanced(self, page) -> Optional[str]:
        """对PDF页面进行OCR（增强版）"""
        try:
            import fitz
            import numpy as np
            from PIL import Image
            
            # 高分辨率渲染
            mat = fitz.Matrix(3, 3)  # 3x缩放提高清晰度
            pix = page.get_pixmap(matrix=mat)
            
            # 转换为PIL Image
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            
            # 图像预处理
            img = self._preprocess_image(img)
            
            # 保存临时文件
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                img.save(tmp.name, 'PNG')
                tmp_path = tmp.name
            
            # OCR识别
            ocr = self._get_ocr_engine()
            result = ocr.ocr(tmp_path, cls=True)
            
            # 清理临时文件
            os.unlink(tmp_path)
            
            # 提取文本
            texts = []
            if result and result[0]:
                for line in result[0]:
                    if line:
                        texts.append(line[1][0])
            
            return '\n'.join(texts) if texts else None
            
        except Exception as e:
            print(f"OCR失败: {e}")
            return None
    
    def _preprocess_image(self, img) -> Any:
        """图像预处理 - 提高OCR准确率"""
        try:
            from PIL import ImageEnhance, ImageFilter
            
            # 转为灰度图
            if img.mode != 'L':
                img = img.convert('L')
            
            # 增强对比度
            enhancer = ImageEnhance.Contrast(img)
            img = enhancer.enhance(1.5)
            
            # 轻微锐化
            img = img.filter(ImageFilter.SHARPEN)
            
            return img
        except Exception:
            return img
    
    def _parse_word_enhanced(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """增强版Word解析"""
        try:
            import docx
            from docx.table import Table
            
            doc = docx.Document(file_path)
            
            text_parts = []
            tables = []
            sections = []
            current_section = {"title": "正文", "content": [], "level": 0}
            
            # 遍历所有元素
            for element in doc.element.body:
                if element.tag.endswith('p'):  # 段落
                    para = docx.text.paragraph.Paragraph(element, doc)
                    
                    # 检测标题
                    if para.style.name.startswith('Heading'):
                        if current_section["content"]:
                            sections.append(current_section)
                        level = int(para.style.name.replace('Heading ', '')) if para.style.name != 'Heading' else 1
                        current_section = {"title": para.text, "content": [], "level": level}
                    elif para.text.strip():
                        text_parts.append(para.text)
                        current_section["content"].append(para.text)
                
                elif element.tag.endswith('tbl'):  # 表格
                    table = docx.table.Table(element, doc)
                    table_data = []
                    for row in table.rows:
                        row_data = [cell.text for cell in row.cells]
                        table_data.append(row_data)
                    tables.append(table_data)
                    
                    # 表格也作为文本
                    table_text = '\n'.join([' | '.join(row) for row in table_data])
                    text_parts.append(f"\n[表格]\n{table_text}\n")
            
            if current_section["content"]:
                sections.append(current_section)
            
            # 合并章节内容
            for section in sections:
                section["content"] = '\n'.join(section["content"]).strip()
            
            text = '\n\n'.join(text_parts)
            
            return ParsedDocument(
                text=text,
                source=source,
                page_count=len(doc.sections),
                is_scanned=False,
                metadata={'format': 'docx', 'has_tables': len(tables) > 0},
                sections=sections,
                tables=tables
            )
            
        except ImportError:
            raise ValueError("读取 Word 需要安装 python-docx: pip install python-docx")
    
    def _parse_word_legacy(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """解析旧版 .doc 文件"""
        try:
            import textract
            text = textract.process(file_path).decode('utf-8')
            return ParsedDocument(
                text=text,
                source=source,
                page_count=1,
                is_scanned=False,
                metadata={'format': 'doc', 'parser': 'textract'}
            )
        except ImportError:
            # 回退：尝试用 antiword
            import subprocess
            try:
                result = subprocess.run(['antiword', file_path], capture_output=True, text=True)
                text = result.stdout
                return ParsedDocument(
                    text=text,
                    source=source,
                    page_count=1,
                    is_scanned=False,
                    metadata={'format': 'doc', 'parser': 'antiword'}
                )
            except Exception:
                raise ValueError("读取 .doc 需要安装 textract 或 antiword: pip install textract")
    
    def _parse_excel(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """解析Excel文件"""
        try:
            import pandas as pd
            
            # 读取所有sheet
            xl = pd.ExcelFile(file_path)
            text_parts = []
            all_tables = []
            
            for sheet_name in xl.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                
                # 添加sheet标题
                text_parts.append(f"\n=== Sheet: {sheet_name} ===\n")
                
                # 转换为文本
                table_data = df.fillna('').astype(str).values.tolist()
                all_tables.append(table_data)
                
                # 表格文本表示
                for row in table_data:
                    text_parts.append(' | '.join(row))
            
            return ParsedDocument(
                text='\n'.join(text_parts),
                source=source,
                page_count=len(xl.sheet_names),
                is_scanned=False,
                metadata={'format': 'excel', 'sheets': xl.sheet_names},
                tables=all_tables
            )
            
        except ImportError:
            raise ValueError("读取 Excel 需要安装 pandas 和 openpyxl: pip install pandas openpyxl")
    
    def _parse_csv(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """解析CSV文件"""
        try:
            import pandas as pd
            
            # 尝试多种编码
            encodings = ['utf-8', 'gbk', 'gb2312', 'gb18030']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise ValueError("无法识别CSV编码")
            
            table_data = df.fillna('').astype(str).values.tolist()
            
            # 转换为文本
            text_parts = []
            text_parts.append(' | '.join(df.columns.astype(str)))
            for row in table_data:
                text_parts.append(' | '.join(row))
            
            return ParsedDocument(
                text='\n'.join(text_parts),
                source=source,
                page_count=1,
                is_scanned=False,
                metadata={'format': 'csv', 'encoding': encoding, 'rows': len(df)},
                tables=[table_data]
            )
            
        except ImportError:
            raise ValueError("读取 CSV 需要安装 pandas: pip install pandas")
    
    def _parse_html(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """解析HTML文件"""
        try:
            from bs4 import BeautifulSoup
            
            with open(file_path, 'r', encoding='utf-8') as f:
                soup = BeautifulSoup(f.read(), 'html.parser')
            
            # 移除script和style
            for script in soup(["script", "style"]):
                script.decompose()
            
            # 提取文本
            text = soup.get_text()
            
            # 清理空白
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            # 提取标题
            title = ""
            if soup.title:
                title = soup.title.string
            elif soup.h1:
                title = soup.h1.get_text()
            
            return ParsedDocument(
                text=text,
                source=source,
                page_count=1,
                is_scanned=False,
                metadata={'format': 'html', 'title': title}
            )
            
        except ImportError:
            raise ValueError("读取 HTML 需要安装 beautifulsoup4: pip install beautifulsoup4")
    
    def _parse_json(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """解析JSON文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 将JSON转换为可读的文本格式
        text = self._json_to_text(data)
        
        return ParsedDocument(
            text=text,
            source=source,
            page_count=1,
            is_scanned=False,
            metadata={'format': 'json', 'type': type(data).__name__}
        )
    
    def _json_to_text(self, data, indent=0) -> str:
        """将JSON数据转换为文本"""
        text_parts = []
        prefix = "  " * indent
        
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, (dict, list)):
                    text_parts.append(f"{prefix}{key}:")
                    text_parts.append(self._json_to_text(value, indent + 1))
                else:
                    text_parts.append(f"{prefix}{key}: {value}")
        elif isinstance(data, list):
            for i, item in enumerate(data):
                if isinstance(item, (dict, list)):
                    text_parts.append(f"{prefix}[{i}]:")
                    text_parts.append(self._json_to_text(item, indent + 1))
                else:
                    text_parts.append(f"{prefix}[{i}] {item}")
        else:
            text_parts.append(f"{prefix}{data}")
        
        return '\n'.join(text_parts)
    
    def _parse_xml(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """解析XML文件"""
        try:
            import xml.etree.ElementTree as ET
            
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            # 提取所有文本内容
            text_parts = []
            for elem in root.iter():
                if elem.text and elem.text.strip():
                    text_parts.append(elem.text.strip())
            
            return ParsedDocument(
                text='\n'.join(text_parts),
                source=source,
                page_count=1,
                is_scanned=False,
                metadata={'format': 'xml', 'root': root.tag}
            )
            
        except Exception as e:
            raise ValueError(f"XML解析失败: {e}")
    
    def _parse_image(self, file_path: str, source: str, extract_structure: bool = True) -> ParsedDocument:
        """解析图片（OCR）"""
        try:
            from PIL import Image
            
            # 打开并预处理图片
            img = Image.open(file_path)
            img = self._preprocess_image(img)
            
            # 保存临时文件
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                img.save(tmp.name, 'PNG')
                tmp_path = tmp.name
            
            # OCR识别
            ocr = self._get_ocr_engine()
            result = ocr.ocr(tmp_path, cls=True)
            
            # 清理临时文件
            os.unlink(tmp_path)
            
            # 提取文本
            texts = []
            confidences = []
            if result and result[0]:
                for line in result[0]:
                    if line:
                        texts.append(line[1][0])
                        confidences.append(line[1][1])
            
            text = '\n'.join(texts) if texts else "[图片中未识别到文字]"
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            return ParsedDocument(
                text=text,
                source=source,
                page_count=1,
                is_scanned=True,
                metadata={
                    'format': 'image',
                    'ocr': 'PaddleOCR',
                    'lines': len(texts),
                    'confidence': round(avg_confidence, 2)
                }
            )
            
        except ImportError:
            raise ValueError("图片OCR需要安装 PaddleOCR 和 Pillow: pip install paddleocr Pillow")
    
    def _extract_legal_structure(self, text: str) -> List[Dict]:
        """提取法律文档结构（章节、条款等）"""
        sections = []
        
        # 匹配章节和条款
        patterns = [
            (r'第[一二三四五六七八九十百千零]+章[^\n]*', 'chapter'),  # 第X章
            (r'第\s*\d+\s*章[^\n]*', 'chapter'),  # 第 X 章
            (r'第[一二三四五六七八九十百千零]+条[^\n]*', 'article'),  # 第X条
            (r'第\s*\d+\s*条[^\n]*', 'article'),  # 第 X 条
            (r'\([一二三四五六七八九十]+\)', 'sub_section'),  # （一）（二）
            (r'\(\d+\)', 'sub_section'),  # (1)(2)
        ]
        
        lines = text.split('\n')
        current_section = {"title": "正文", "content": [], "type": "body", "level": 0}
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            matched = False
            for pattern, section_type in patterns:
                if re.match(pattern, line):
                    if current_section["content"]:
                        sections.append(current_section)
                    
                    level = 1 if section_type == 'chapter' else 2 if section_type == 'article' else 3
                    current_section = {
                        "title": line,
                        "content": [],
                        "type": section_type,
                        "level": level
                    }
                    matched = True
                    break
            
            if not matched:
                current_section["content"].append(line)
        
        if current_section["content"]:
            sections.append(current_section)
        
        # 合并内容
        for section in sections:
            section["content"] = '\n'.join(section["content"]).strip()
        
        return sections
    
    def _extract_text_structure(self, text: str) -> List[Dict]:
        """提取普通文本的结构"""
        sections = []
        
        # 按空行分段
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        current_section = {"title": "正文", "content": [], "level": 0}
        
        for para in paragraphs:
            # 检测可能的标题（短行、结尾没有标点）
            is_title = len(para) < 50 and not para[-1] in '。，！？.!?,' and para[0].isalnum()
            
            if is_title and len(current_section["content"]) > 0:
                sections.append(current_section)
                current_section = {"title": para, "content": [], "level": 1}
            else:
                current_section["content"].append(para)
        
        if current_section["content"]:
            sections.append(current_section)
        
        # 合并内容
        for section in sections:
            section["content"] = '\n'.join(section["content"])
        
        return sections
    
    def chunk_document(self, doc: ParsedDocument, chunk_size: int = 800, chunk_overlap: int = 100) -> List[DocumentChunk]:
        """将解析的文档分块"""
        chunks = []
        
        # 如果有结构，按结构分块
        if doc.sections:
            for section in doc.sections:
                section_chunks = self._chunk_section(section, doc.source, chunk_size, chunk_overlap)
                chunks.extend(section_chunks)
        else:
            # 按段落分块
            chunks = self._chunk_by_paragraphs(doc.text, doc.source, chunk_size, chunk_overlap)
        
        return chunks
    
    def _chunk_section(self, section: Dict, source: str, chunk_size: int, chunk_overlap: int) -> List[DocumentChunk]:
        """分块章节"""
        chunks = []
        content = section.get("content", "")
        title = section.get("title", "")
        
        if len(content) <= chunk_size:
            chunks.append(DocumentChunk(
                content=f"{title}\n{content}" if title else content,
                chunk_type='text',
                page=1,
                section=title,
                metadata={"level": section.get("level", 0)}
            ))
        else:
            # 需要分割
            start = 0
            chunk_index = 0
            while start < len(content):
                end = start + chunk_size
                chunk_text = content[start:end]
                
                # 添加章节上下文
                full_text = f"{title}\n{chunk_text}" if title else chunk_text
                
                chunks.append(DocumentChunk(
                    content=full_text,
                    chunk_type='text',
                    page=1,
                    section=title,
                    metadata={"level": section.get("level", 0), "chunk_index": chunk_index}
                ))
                
                start = end - chunk_overlap
                chunk_index += 1
        
        return chunks
    
    def _chunk_by_paragraphs(self, text: str, source: str, chunk_size: int, chunk_overlap: int) -> List[DocumentChunk]:
        """按段落分块"""
        chunks = []
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        current_chunk = []
        current_size = 0
        chunk_index = 0
        
        for para in paragraphs:
            para_size = len(para)
            
            if current_size + para_size > chunk_size and current_chunk:
                # 保存当前块
                chunk_text = '\n\n'.join(current_chunk)
                chunks.append(DocumentChunk(
                    content=chunk_text,
                    chunk_type='text',
                    page=1,
                    section="",
                    metadata={"chunk_index": chunk_index}
                ))
                
                # 保留重叠
                overlap_chunk = []
                overlap_size = 0
                for item in reversed(current_chunk):
                    if overlap_size + len(item) > chunk_overlap:
                        break
                    overlap_chunk.insert(0, item)
                    overlap_size += len(item)
                
                current_chunk = overlap_chunk
                current_size = overlap_size
                chunk_index += 1
            
            current_chunk.append(para)
            current_size += para_size
        
        # 添加最后一个块
        if current_chunk:
            chunks.append(DocumentChunk(
                content='\n\n'.join(current_chunk),
                chunk_type='text',
                page=1,
                section="",
                metadata={"chunk_index": chunk_index}
            ))
        
        return chunks


# ============ 合同审查相关功能 ============

class ContractAnalyzer:
    """合同风险分析器 - 增强版"""
    
    # 风险条款关键词 - 扩展版
    RISK_PATTERNS = {
        '不公平条款': [
            r'(?:甲方|乙方|我方|对方|出卖人|买受人|委托人|受托人|出租人|承租人).*?(?:有权|可以|有权单方|可以单方).*?(?:单方|单方面|随时|立即).*?(?:解除|终止|变更|修改|调整)',
            r'(?:甲方|乙方).*?(?:不承担|免除|概不承担|无需承担|免于承担).*?(?:任何|全部|一切)?.*?责任',
            r'(?:最终|所有|一切|全部).*?解释[权]?.*?(?:归|属于|由.*?享有)',
            r'(?:不得|禁止).*?起诉|(?:不得|禁止).*?仲裁|(?:放弃|丧失).*?诉讼[权]?|(?:放弃|丧失).*?仲裁[权]?',
            r'(?:甲方|乙方).*?(?:保留|拥有).*?(?:最终|绝对|完全|单方).*?(?:决定|解释|变更)',
        ],
        '模糊条款': [
            r'(?:合理|适当|必要|相应|相关|有关|类似|同类|其他|等等|等|包括但不限于).*?(?:时间|期限|费用|价格|报酬|金额)',
            r'(?:尽快|及时|尽早|适时|视情况|根据情况|按实际情况)',
            r'(?:大约|左右|上下|前后|以内|以上|以下|之内|之余)',
            r'(?:等等|等|及其他|及类似|等相关).*?(?:费用|损失|责任|情况)',
        ],
        '违约责任不明': [
            r'违约金.*?(?:按|依照|根据|按照|依据).*?法律.*?(?:规定|法规|条文)',
            r'赔偿.*?(?:相应|合理|相关|适当|必要|有关).*?损失',
            r'(?:未|没有|无).*?(?:明确|约定|规定|载明).*?违约金',
            r'违约金.*?(?:过低|过高|明显不合理)',
            r'(?:损失|赔偿).*?由.*?承担',
        ],
        '管辖条款不利': [
            r'管辖.*?(?:由|为).*?(?:甲方|乙方|我方|对方).*?(?:所在地|住所地|注册地)',
            r'管辖法院.*?(?:未|没有|无).*?(?:明确|约定|载明)',
            r'(?:由|提交).*?(?:被告|原告|甲方|乙方).*?(?:所在地|住所地).*?(?:法院|仲裁委)',
        ],
        '争议解决': [
            r'争议.*?(?:协商|协调|调解).*?(?:不成|无法|未能).*?(?:未|没有|无).*?(?:约定|确定|载明)',
            r'(?:仲裁|诉讼).*?(?:二选一|选择|由.*?选择).*?(?:未|没有|无).*?(?:明确)',
        ],
        '保密条款缺失': [
            r'(?<!保密)(?<!保密义务)(?<!保密责任)(?<!保密协议)',
        ],
        '知识产权': [
            r'知识产权.*?(?:归|属于).*?(?:甲方|乙方|单方).*?(?:所有|享有)',
        ],
    }
    
    # 关键条款检查 - 扩展版
    KEY_CLAUSES = {
        '主体信息': {
            'keywords': ['甲方', '乙方', '名称', '姓名', '法定代表人', '身份证号', '统一社会信用代码', '地址', '联系方式'],
            'importance': 'critical',
            'description': '合同双方的基本身份信息'
        },
        '标的条款': {
            'keywords': ['标的', '货物', '服务', '工作内容', '权利', '义务', '范围', '数量', '质量', '规格', '型号'],
            'importance': 'critical',
            'description': '合同交易的标的物或服务内容'
        },
        '价款条款': {
            'keywords': ['价款', '金额', '费用', '报酬', '付款', '支付', '结算', '单价', '总价', '含税'],
            'importance': 'critical',
            'description': '合同金额和支付方式'
        },
        '期限条款': {
            'keywords': ['期限', '开始', '结束', '截止', '交付', '履行', '有效期', '起始', '终止'],
            'importance': 'high',
            'description': '合同履行的时间要求'
        },
        '违约责任': {
            'keywords': ['违约', '违约金', '赔偿', '责任', '损害赔偿', '滞纳金', '罚则'],
            'importance': 'high',
            'description': '违约情形的处理'
        },
        '争议解决': {
            'keywords': ['争议', '仲裁', '诉讼', '管辖', '法院', '仲裁委', '调解', '协商'],
            'importance': 'high',
            'description': '纠纷解决方式'
        },
        '保密条款': {
            'keywords': ['保密', '商业秘密', '机密', '不得泄露', '保密义务'],
            'importance': 'medium',
            'description': '信息保密要求'
        },
        '不可抗力': {
            'keywords': ['不可抗力', '天灾', '政府行为', '战争', '自然灾害'],
            'importance': 'medium',
            'description': '不可抗力情形的处理'
        },
    }
    
    # 合同类型识别
    CONTRACT_TYPES = {
        '劳动合同': ['劳动合同', '用人单位', '劳动者', '工资', '社会保险', '试用期'],
        '买卖合同': ['买卖', '出卖人', '买受人', '货物', '交付', '所有权'],
        '租赁合同': ['租赁', '出租人', '承租人', '租金', '租赁物', '押金'],
        '借款合同': ['借款', '贷款', '出借人', '借款人', '利息', '本金', '还款'],
        '服务合同': ['服务', '委托', '服务费', '服务内容', '服务期限'],
        '承揽合同': ['承揽', '定作人', '承揽人', '工作成果', '材料'],
        '技术合同': ['技术', '开发', '转让', '许可', '专利', '知识产权'],
        '建设工程': ['工程', '建设', '施工', '发包人', '承包人', '工程款'],
    }
    
    def analyze(self, text: str, contract_type: str = None) -> Dict:
        """
        分析合同风险
        
        Args:
            text: 合同文本
            contract_type: 合同类型（可选，自动识别）
            
        Returns:
            分析结果
        """
        result = {
            'contract_type': contract_type or self._detect_contract_type(text),
            'risk_score': 0,  # 0-100，越高风险越大
            'risk_level': 'low',  # low, medium, high, critical
            'risks': [],
            'missing_clauses': [],
            'suggestions': [],
            'summary': '',
            'key_info': {}
        }
        
        # 1. 识别合同类型
        result['contract_type'] = self._detect_contract_type(text)
        
        # 2. 提取关键信息
        result['key_info'] = self._extract_key_info(text)
        
        # 3. 检测风险条款
        risks = self._detect_risks(text)
        result['risks'] = risks
        
        # 4. 检查缺失的关键条款
        missing = self._check_missing_clauses(text)
        result['missing_clauses'] = missing
        
        # 5. 计算风险分数
        risk_score = self._calculate_risk_score(risks, missing)
        result['risk_score'] = risk_score
        result['risk_level'] = self._get_risk_level(risk_score)
        
        # 6. 生成建议
        result['suggestions'] = self._generate_suggestions(risks, missing, result['contract_type'])
        
        # 7. 生成总结
        result['summary'] = self._generate_summary(result)
        
        return result
    
    def _detect_contract_type(self, text: str) -> str:
        """自动识别合同类型"""
        scores = {}
        text_lower = text.lower()
        
        for contract_type, keywords in self.CONTRACT_TYPES.items():
            score = 0
            for keyword in keywords:
                if keyword in text:
                    score += 1
            scores[contract_type] = score / len(keywords)
        
        # 返回得分最高的类型
        if scores:
            best_match = max(scores.items(), key=lambda x: x[1])
            if best_match[1] > 0.3:  # 阈值
                return best_match[0]
        
        return "未知类型"
    
    def _extract_key_info(self, text: str) -> Dict:
        """提取合同关键信息"""
        info = {
            'parties': [],
            'amount': None,
            'dates': [],
            'subject': None
        }
        
        # 提取金额
        amount_pattern = r'(?:人民币|￥|\$|美元)?\s*(\d{1,3}(?:,\d{3})*|\d+)(?:\.\d{1,2})?\s*(?:元|万元|万元整|元整)'
        amounts = re.findall(amount_pattern, text)
        if amounts:
            info['amount'] = amounts[0]
        
        # 提取日期
        date_pattern = r'\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日'
        info['dates'] = re.findall(date_pattern, text)[:3]  # 最多3个
        
        return info
    
    def _detect_risks(self, text: str) -> List[Dict]:
        """检测风险条款"""
        risks = []
        
        for risk_type, patterns in self.RISK_PATTERNS.items():
            for pattern in patterns:
                try:
                    matches = re.finditer(pattern, text, re.IGNORECASE)
                    for match in matches:
                        # 获取上下文（前后各50字符）
                        start = max(0, match.start() - 50)
                        end = min(len(text), match.end() + 50)
                        context = text[start:end]
                        
                        risks.append({
                            'type': risk_type,
                            'content': match.group(),
                            'context': context,
                            'position': match.start(),
                            'severity': 'high' if risk_type in ['不公平条款', '违约责任不明'] else 'medium'
                        })
                except re.error:
                    continue
        
        # 去重
        seen = set()
        unique_risks = []
        for risk in risks:
            key = (risk['type'], risk['content'])
            if key not in seen:
                seen.add(key)
                unique_risks.append(risk)
        
        return unique_risks
    
    def _check_missing_clauses(self, text: str) -> List[Dict]:
        """检查缺失的关键条款"""
        missing = []
        
        for clause_name, clause_info in self.KEY_CLAUSES.items():
            keywords = clause_info['keywords']
            found = False
            
            for keyword in keywords:
                if keyword in text:
                    found = True
                    break
            
            if not found:
                missing.append({
                    'clause': clause_name,
                    'importance': clause_info['importance'],
                    'description': clause_info['description']
                })
        
        return missing
    
    def _calculate_risk_score(self, risks: List[Dict], missing: List[Dict]) -> int:
        """计算风险分数"""
        score = 0
        
        # 风险条款扣分
        for risk in risks:
            if risk['severity'] == 'high':
                score += 12
            else:
                score += 6
        
        # 缺失条款扣分
        for miss in missing:
            if miss['importance'] == 'critical':
                score += 15
            elif miss['importance'] == 'high':
                score += 10
            else:
                score += 5
        
        return min(score, 100)
    
    def _get_risk_level(self, score: int) -> str:
        """获取风险等级"""
        if score >= 70:
            return 'critical'
        elif score >= 50:
            return 'high'
        elif score >= 25:
            return 'medium'
        return 'low'
    
    def _generate_suggestions(self, risks: List[Dict], missing: List[Dict], contract_type: str) -> List[str]:
        """生成修改建议"""
        suggestions = []
        
        # 针对风险条款的建议
        risk_types = set(r['type'] for r in risks)
        if '不公平条款' in risk_types:
            suggestions.append("建议删除或修改不公平条款，确保双方权利义务对等，避免单方享有绝对权利")
        if '模糊条款' in risk_types:
            suggestions.append("建议明确模糊表述，如将'合理时间'改为具体天数，'相关费用'改为具体金额或计算方式")
        if '违约责任不明' in risk_types:
            suggestions.append("建议明确约定违约金数额或计算方式，建议参考合同总价的10%-30%")
        if '管辖条款不利' in risk_types:
            suggestions.append("建议约定中立的争议管辖地，或选择对双方都便利的法院/仲裁机构")
        if '争议解决' in risk_types:
            suggestions.append("建议明确约定争议解决方式：选择诉讼或仲裁，并明确具体的管辖法院/仲裁委")
        
        # 针对缺失条款的建议
        for miss in missing:
            if miss['importance'] == 'critical':
                suggestions.append(f"【重要】建议补充{miss['clause']}条款 - {miss['description']}")
            else:
                suggestions.append(f"建议补充{miss['clause']}条款 - {miss['description']}")
        
        # 根据合同类型的特定建议
        if contract_type == '劳动合同':
            suggestions.append("劳动合同建议明确：工作内容、工作地点、工作时间、休息休假、社会保险等条款")
        elif contract_type == '买卖合同':
            suggestions.append("买卖合同建议明确：质量标准、验收方式、运输方式、风险转移、所有权保留等条款")
        elif contract_type == '借款合同':
            suggestions.append("借款合同建议明确：借款用途、还款方式、提前还款、逾期利息、担保方式等条款")
        
        return suggestions
    
    def _generate_summary(self, result: Dict) -> str:
        """生成分析总结"""
        level_text = {
            'low': '风险较低，合同较为规范',
            'medium': '存在中等风险，建议完善',
            'high': '存在较高风险，需要修改',
            'critical': '存在严重风险，强烈建议重新审查'
        }
        
        summary_parts = [
            f"合同类型：{result['contract_type']}",
            f"风险评估：{level_text[result['risk_level']]}（风险分：{result['risk_score']}/100）"
        ]
        
        if result['risks']:
            summary_parts.append(f"发现{len(result['risks'])}处风险条款")
        if result['missing_clauses']:
            summary_parts.append(f"缺少{len(result['missing_clauses'])}项关键条款")
        
        summary_parts.append("建议根据系统提示进行修改完善")
        
        return "；".join(summary_parts)


# ============ 智能推荐系统 ============

class SmartRecommender:
    """智能推荐系统 - 相关问题推荐"""
    
    # 问题分类和推荐映射
    QUESTION_CATEGORIES = {
        '劳动纠纷': {
            'keywords': ['工资', '拖欠', '加班', '加班费', '试用期', '辞退', '开除', '离职', '辞职', '劳动', '工伤', '社保', '公积金', '经济补偿', '赔偿金', '合同到期', '不续签'],
            'related_questions': [
                '公司拖欠工资怎么维权？',
                '加班费怎么计算？',
                '试用期被辞退有赔偿吗？',
                '公司不缴社保怎么办？',
                '工伤认定需要什么材料？',
                '经济补偿金怎么计算？',
                '被公司违法辞退怎么维权？',
                '劳动合同到期不续签有补偿吗？'
            ],
            'contract_types': ['劳动合同']
        },
        '婚姻家庭': {
            'keywords': ['离婚', '结婚', '抚养权', '抚养费', '财产分割', '夫妻共同财产', '婚前财产', '婚后财产', '出轨', '家暴', '赡养', '继承', '遗嘱', '遗产'],
            'related_questions': [
                '离婚财产怎么分割？',
                '孩子抚养权怎么判定？',
                '抚养费一般给多少？',
                '婚前财产婚后算共同财产吗？',
                '对方出轨离婚能多分财产吗？',
                '立遗嘱需要见证人吗？',
                '法定继承顺序是怎样的？',
                '遭遇家暴怎么申请人身保护令？'
            ],
            'contract_types': ['离婚协议', '婚前协议']
        },
        '合同纠纷': {
            'keywords': ['合同', '违约', '违约金', '赔偿', '履行', '解除', '终止', '效力', '无效', '撤销', '定金', '订金', '押金'],
            'related_questions': [
                '合同违约要赔多少钱？',
                '定金和订金有什么区别？',
                '合同什么情况下无效？',
                '签了合同能反悔吗？',
                '对方违约怎么解除合同？',
                '口头合同有法律效力吗？',
                '格式条款有效吗？',
                '合同诈骗怎么报案？'
            ],
            'contract_types': ['买卖合同', '服务合同', '租赁合同']
        },
        '债务纠纷': {
            'keywords': ['欠钱', '借钱', '债务', '债权', '欠条', '借条', '诉讼时效', '起诉', '执行', '老赖'],
            'related_questions': [
                '欠钱不还怎么起诉？',
                '借条怎么写才有效？',
                '诉讼时效是几年？',
                '对方是老赖怎么执行财产？',
                '没有借条能起诉吗？',
                '债务担保人有什么责任？',
                '欠债人失踪了怎么办？',
                '民间借贷利息多少合法？'
            ],
            'contract_types': ['借款合同']
        },
        '交通事故': {
            'keywords': ['交通事故', '车祸', '肇事', '责任认定', '赔偿', '保险', '交强险', '三者险', '逃逸', '醉驾'],
            'related_questions': [
                '交通事故对方全责怎么赔偿？',
                '交强险赔偿范围是多少？',
                '肇事逃逸怎么处罚？',
                '交通事故责任怎么认定？',
                '车祸误工费怎么计算？',
                '醉驾怎么处罚？',
                '交通事故私了后能反悔吗？',
                '行人闯红灯被撞谁负责？'
            ],
            'contract_types': []
        },
        '消费者权益': {
            'keywords': ['退货', '退款', '七天无理由', '假货', '虚假宣传', '欺诈', '消费者', '三包', '质量'],
            'related_questions': [
                '七天无理由退货有条件吗？',
                '买到假货怎么维权？',
                '商家虚假宣传怎么赔偿？',
                '产品质量问题谁负责？',
                '网购纠纷怎么起诉？',
                '消费者权益受损怎么投诉？',
                '预付卡不退款合法吗？',
                '医疗美容纠纷怎么处理？'
            ],
            'contract_types': ['服务合同']
        },
        '房产纠纷': {
            'keywords': ['买房', '卖房', '租房', '房东', '租客', '中介', '房产证', '过户', '物业费', '拆迁'],
            'related_questions': [
                '租房押金不退怎么办？',
                '房东涨房租有限制吗？',
                '二手房过户需要什么手续？',
                '物业费可以拒交吗？',
                '房产继承怎么办理？',
                '房屋质量问题谁负责？',
                '拆迁补偿标准是什么？',
                '小产权房能买吗？'
            ],
            'contract_types': ['租赁合同', '买卖合同']
        },
        '刑事咨询': {
            'keywords': ['犯罪', '拘留', '逮捕', '判刑', '量刑', '取保候审', '缓刑', '自首', '立功', '盗窃', '诈骗', '抢劫', '故意伤害'],
            'related_questions': [
                '被刑事拘留多久会判刑？',
                '取保候审需要什么条件？',
                '自首能减刑多少？',
                '盗窃罪怎么量刑？',
                '诈骗罪立案标准是多少？',
                '打架致人轻伤怎么判？',
                '缓刑期间要注意什么？',
                '刑事案件请律师多少钱？'
            ],
            'contract_types': []
        },
        '知识产权': {
            'keywords': ['商标', '专利', '著作权', '版权', '侵权', '盗版', '抄袭', '发明', '实用新型'],
            'related_questions': [
                '商标被侵权怎么维权？',
                '专利申请需要什么材料？',
                '作品著作权怎么登记？',
                '专利侵权怎么认定？',
                '商业秘密怎么保护？',
                '网络转载算侵权吗？',
                '知识产权赔偿怎么计算？',
                '职务发明归谁所有？'
            ],
            'contract_types': ['技术合同']
        }
    }
    
    # 通用推荐问题
    GENERAL_QUESTIONS = [
        '如何免费申请法律援助？',
        '请律师一般需要多少钱？',
        '怎么写起诉状？',
        '法院诉讼费怎么计算？',
        '哪些情况可以申请财产保全？',
        '判决书生效后怎么执行？',
        '上诉期限是多久？',
        '怎么申请强制执行？'
    ]
    
    def analyze_question(self, question: str) -> Dict:
        """
        分析问题并生成推荐
        
        Args:
            question: 用户问题
            
        Returns:
            推荐结果
        """
        result = {
            'category': None,
            'confidence': 0,
            'related_questions': [],
            'suggested_contracts': [],
            'legal_resources': []
        }
        
        # 1. 分类问题
        category, confidence = self._classify_question(question)
        result['category'] = category
        result['confidence'] = confidence
        
        # 2. 生成相关问题推荐
        result['related_questions'] = self._generate_related_questions(question, category)
        
        # 3. 推荐合同类型
        if category and category in self.QUESTION_CATEGORIES:
            result['suggested_contracts'] = self.QUESTION_CATEGORIES[category]['contract_types']
        
        # 4. 推荐法律资源
        result['legal_resources'] = self._recommend_resources(category)
        
        return result
    
    def _classify_question(self, question: str) -> Tuple[str, float]:
        """对问题进行分类"""
        question_lower = question.lower()
        scores = {}
        
        for category, info in self.QUESTION_CATEGORIES.items():
            score = 0
            for keyword in info['keywords']:
                if keyword in question_lower:
                    score += 1
            # 归一化
            if info['keywords']:
                scores[category] = score / len(info['keywords']) * 10
        
        if scores:
            best_category = max(scores.items(), key=lambda x: x[1])
            if best_category[1] > 0:
                return best_category[0], min(best_category[1], 1.0)
        
        return None, 0.0
    
    def _generate_related_questions(self, question: str, category: str) -> List[str]:
        """生成相关问题推荐"""
        recommendations = []
        
        # 基于分类的推荐
        if category and category in self.QUESTION_CATEGORIES:
            category_questions = self.QUESTION_CATEGORIES[category]['related_questions']
            
            # 排除与用户问题过于相似的
            for q in category_questions:
                similarity = self._text_similarity(question, q)
                if similarity < 0.5:  # 相似度阈值
                    recommendations.append(q)
        
        # 如果推荐不够，补充通用问题
        if len(recommendations) < 3:
            for q in self.GENERAL_QUESTIONS:
                if q not in recommendations:
                    recommendations.append(q)
                if len(recommendations) >= 5:
                    break
        
        return recommendations[:5]  # 最多返回5个
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """计算两段文本的相似度（简单版）"""
        # 提取关键词
        words1 = set(self._extract_keywords(text1))
        words2 = set(self._extract_keywords(text2))
        
        if not words1 or not words2:
            return 0.0
        
        # Jaccard相似度
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return intersection / union if union > 0 else 0.0
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词"""
        # 简单的关键词提取
        words = []
        for i in range(len(text) - 1):
            # 提取双字词
            if '\u4e00' <= text[i] <= '\u9fff' and '\u4e00' <= text[i+1] <= '\u9fff':
                words.append(text[i:i+2])
        return words
    
    def _recommend_resources(self, category: str) -> List[Dict]:
        """推荐相关法律资源"""
        resources = {
            '劳动纠纷': [
                {'name': '《劳动合同法》', 'type': 'law'},
                {'name': '《劳动争议调解仲裁法》', 'type': 'law'},
                {'name': '当地劳动仲裁委员会', 'type': 'organization'}
            ],
            '婚姻家庭': [
                {'name': '《民法典》婚姻家庭编', 'type': 'law'},
                {'name': '《民法典》继承编', 'type': 'law'},
                {'name': '民政局婚姻登记处', 'type': 'organization'}
            ],
            '合同纠纷': [
                {'name': '《民法典》合同编', 'type': 'law'},
                {'name': '《消费者权益保护法》', 'type': 'law'}
            ],
            '债务纠纷': [
                {'name': '《民法典》合同编', 'type': 'law'},
                {'name': '《民事诉讼法》', 'type': 'law'}
            ],
            '交通事故': [
                {'name': '《道路交通安全法》', 'type': 'law'},
                {'name': '《民法典》侵权责任编', 'type': 'law'},
                {'name': '交警部门事故认定', 'type': 'organization'}
            ],
            '消费者权益': [
                {'name': '《消费者权益保护法》', 'type': 'law'},
                {'name': '消费者协会', 'type': 'organization'}
            ],
            '房产纠纷': [
                {'name': '《民法典》物权编', 'type': 'law'},
                {'name': '《城市房地产管理法》', 'type': 'law'}
            ],
            '刑事咨询': [
                {'name': '《刑法》', 'type': 'law'},
                {'name': '《刑事诉讼法》', 'type': 'law'}
            ],
            '知识产权': [
                {'name': '《专利法》', 'type': 'law'},
                {'name': '《商标法》', 'type': 'law'},
                {'name': '《著作权法》', 'type': 'law'}
            ]
        }
        
        return resources.get(category, [
            {'name': '《民法典》', 'type': 'law'},
            {'name': '当地法律援助中心', 'type': 'organization'}
        ])
    
    def get_contract_template_recommendation(self, contract_type: str) -> Dict:
        """
        根据合同类型获取模板推荐
        
        Args:
            contract_type: 合同类型
            
        Returns:
            模板推荐
        """
        templates = {
            '劳动合同': {
                'checklist': ['必备条款', '试用期约定', '工资标准', '工作地点', '保密条款'],
                'tips': '注意约定试用期期限、工资标准、工作地点等核心条款',
                'risk_level': 'medium'
            },
            '买卖合同': {
                'checklist': ['标的描述', '质量标准', '价格条款', '交付方式', '验收标准', '违约责任'],
                'tips': '明确质量标准、验收方式和违约责任',
                'risk_level': 'medium'
            },
            '租赁合同': {
                'checklist': ['租赁物描述', '租金标准', '租赁期限', '押金条款', '维修责任', '转租约定'],
                'tips': '明确维修责任归属和押金退还条件',
                'risk_level': 'low'
            },
            '借款合同': {
                'checklist': ['借款金额', '借款用途', '利率约定', '还款方式', '担保条款', '违约责任'],
                'tips': '利率不得超过LPR的4倍，否则不受法律保护',
                'risk_level': 'high'
            },
            '服务合同': {
                'checklist': ['服务内容', '服务标准', '服务期限', '费用标准', '验收标准', '知识产权'],
                'tips': '明确服务标准和验收方式，避免后续争议',
                'risk_level': 'medium'
            }
        }
        
        return templates.get(contract_type, {
            'checklist': ['主体信息', '权利义务', '违约责任', '争议解决'],
            'tips': '建议咨询专业律师审核合同',
            'risk_level': 'medium'
        })


# 全局实例
document_parser = DocumentParser()
contract_analyzer = ContractAnalyzer()
smart_recommender = SmartRecommender()


# 便捷函数
def parse_document(file_path: str, extract_structure: bool = True) -> ParsedDocument:
    """解析文档的便捷函数"""
    return document_parser.parse(file_path, extract_structure)


def analyze_contract(text: str, contract_type: str = None) -> Dict:
    """分析合同的便捷函数"""
    return contract_analyzer.analyze(text, contract_type)


def get_recommendations(question: str) -> Dict:
    """获取推荐的便捷函数"""
    return smart_recommender.analyze_question(question)
