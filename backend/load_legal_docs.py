"""
将法律文档加载到RAG知识库
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from rag import RAGManager
from config import get_documents_path

def load_all_docs():
    rag = RAGManager()
    
    # 获取已加载的文档列表
    existing = {d["source"] for d in rag.list_documents()}
    print(f"当前知识库已有 {len(existing)} 个文档来源，{len(rag.chunks)} 个chunks")
    
    docs_path = get_documents_path()
    txt_files = sorted([f for f in os.listdir(docs_path) if f.endswith('.txt')])
    print(f"发现 {len(txt_files)} 个文本文件待加载")
    
    new_files = [f for f in txt_files if f not in existing]
    print(f"其中 {len(new_files)} 个为新文档需要加载")
    
    for i, filename in enumerate(new_files, 1):
        filepath = os.path.join(docs_path, filename)
        try:
            result = rag.add_document(filepath)
            print(f"[{i}/{len(new_files)}] 已加载: {filename} -> {result['chunks_added']} chunks")
        except Exception as e:
            print(f"[{i}/{len(new_files)}] 加载失败: {filename} -> {e}")
    
    stats = rag.get_stats()
    print(f"\n加载完成！")
    print(f"总chunks: {stats['total_chunks']}")
    print(f"总文档来源: {stats['unique_sources']}")

if __name__ == "__main__":
    load_all_docs()
