from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone.vectorstores import PineconeVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from dotenv import load_dotenv
import os

import torch

load_dotenv()

device = "cuda" if torch.cuda.is_available() else "cpu"

try:
    model=HuggingFaceEmbeddings(model_name='sentence-transformers/all-MiniLM-L6-v2',model_kwargs={'device':device})
except Exception as e:
    raise RuntimeError(f"Failed to initialize local model weights: {e}")
    

_vectorstore = None


def pineconevectorstore():
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore

    api_key = os.getenv("PINECONE_API_KEY")
    if not api_key:
        raise RuntimeError("PINECONE_API_KEY environment variable is not set")

    pc = Pinecone(api_key)

    index_name = "course-chat-bot"

    if index_name not in pc.list_indexes().names():
        pc.create_index(
            name=index_name,
            dimension=384,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
    index = pc.Index(index_name)
    _vectorstore = PineconeVectorStore(index=index, embedding=model)
    return _vectorstore
    