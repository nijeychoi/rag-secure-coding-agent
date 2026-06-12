import argparse
import os
import shutil

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


GUIDE_FILES = {
    "python": "Python_securecoding_guide_2023.pdf",
    "javascript": "Javascript_securecoding_guide_2023.pdf",
}

EMBEDDING_MODEL = "jhgan/ko-sroberta-multitask"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100


def prebuild_db(lang: str, force: bool = False) -> None:
    base_path = os.getcwd()
    db_path = os.path.join(base_path, f"db_{lang}_hf")
    pdf_path = os.path.join(base_path, GUIDE_FILES[lang])

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Guide PDF not found: {pdf_path}")

    if os.path.exists(db_path) and os.listdir(db_path):
        if not force:
            print(f"[skip] {lang}: existing DB found at {db_path}")
            return
        print(f"[rebuild] removing existing DB: {db_path}")
        shutil.rmtree(db_path)

    print(f"[load] {lang}: {pdf_path}")
    docs = PyPDFLoader(pdf_path).load()
    print(f"[split] {lang}: {len(docs)} pages")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    split_docs = splitter.split_documents(docs)
    print(f"[embed] {lang}: {len(split_docs)} chunks with {EMBEDDING_MODEL}")

    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    Chroma.from_documents(
        documents=split_docs,
        embedding=embeddings,
        persist_directory=db_path,
    )
    print(f"[done] {lang}: saved to {db_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prebuild local Chroma vector DBs for the Streamlit RAG app."
    )
    parser.add_argument(
        "langs",
        nargs="*",
        choices=sorted(GUIDE_FILES.keys()) + ["all"],
        default=["all"],
        help="Language DBs to build. Default: all",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rebuild DB folders even when they already exist.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    langs = list(GUIDE_FILES.keys()) if "all" in args.langs else args.langs

    for lang in langs:
        prebuild_db(lang, force=args.force)


if __name__ == "__main__":
    main()
