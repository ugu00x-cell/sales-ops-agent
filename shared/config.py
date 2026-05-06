"""共通設定値の一元管理モジュール。"""

from pathlib import Path

# RAG関連の設定
CHUNK_SIZE: int = 500
CHUNK_OVERLAP: int = 100
TOP_K: int = 3

# Claude APIの既定モデル
DEFAULT_MODEL: str = "claude-opus-4-7"
MAX_TOKENS: int = 1000

# 埋め込みモデル（多言語対応）
EMBEDDING_MODEL: str = "paraphrase-multilingual-mpnet-base-v2"

# ChromaDB保存先
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
CHROMA_DB_DIR: Path = PROJECT_ROOT / "chroma_db"
CHROMA_COLLECTION: str = "sales_ops_docs"

# Phase別データ配置
PHASE1_DOCS_DIR: Path = PROJECT_ROOT / "phase1_rag" / "data" / "sample_docs"
PHASE2_DATA_DIR: Path = PROJECT_ROOT / "phase2_minutes" / "data"
PHASE2_OUTPUT_DIR: Path = PHASE2_DATA_DIR / "output"
