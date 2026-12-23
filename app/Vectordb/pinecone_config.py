import os
import time
import requests
from dotenv import load_dotenv
from langchain_core.embeddings import Embeddings
from langchain_pinecone.vectorstores import PineconeVectorStore
from pinecone import Pinecone, ServerlessSpec

load_dotenv()

HF_MODEL_NAME = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
HF_INFERENCE_URL = (
    f"https://router.huggingface.co/hf-inference/models/{HF_MODEL_NAME}"
    "/pipeline/feature-extraction"
)


def _mean_pool(token_vectors: list[list[float]]) -> list[float]:
    if not token_vectors:
        return []
    dim = len(token_vectors[0])
    n = len(token_vectors)
    return [sum(row[i] for row in token_vectors) / n for i in range(dim)]


class HFInferenceEmbeddings(Embeddings):
    """Lightweight 384-dim embeddings via Hugging Face Inference Router (no local PyTorch)."""

    def __init__(self, api_token: str | None = None, api_url: str = HF_INFERENCE_URL):
        self.api_token = api_token or os.getenv("HF_TOKEN")
        if not self.api_token:
            raise RuntimeError(
                "HF_TOKEN environment variable is required when EMBEDDING_BACKEND=hf_api"
            )
        self.api_url = api_url
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

    def _call(self, inputs: list[str], retries: int = 3) -> list[list[float]]:
        last_error = None
        for attempt in range(retries):
            try:
                resp = requests.post(
                    self.api_url,
                    headers=self.headers,
                    json={"inputs": inputs},
                    timeout=60,
                )
                if resp.status_code == 503 and attempt < retries - 1:
                    wait = 2 * (attempt + 1)
                    time.sleep(wait)
                    continue
                resp.raise_for_status()
                data = resp.json()
                # Normalize response shape to list[list[float]]
                if not data:
                    raise RuntimeError("Empty embedding response from Hugging Face API")
                if isinstance(data[0], (int, float)):
                    return [data]
                if isinstance(data[0][0], list):
                    return [_mean_pool(vec) for vec in data]
                return data
            except Exception as e:
                last_error = e
                if attempt < retries - 1:
                    time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Hugging Face embedding request failed: {last_error}")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        results: list[list[float]] = []
        batch_size = 32
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            results.extend(self._call(batch))
        return results

    def embed_query(self, text: str) -> list[float]:
        return self._call([text])[0]


def get_embeddings() -> Embeddings:
    backend = os.getenv("EMBEDDING_BACKEND", "hf_api").strip().lower()
    if backend == "local":
        try:
            import torch
            from langchain_huggingface import HuggingFaceEmbeddings

            device = "cuda" if torch.cuda.is_available() else "cpu"
            return HuggingFaceEmbeddings(
                model_name=HF_MODEL_NAME, model_kwargs={"device": device}
            )
        except Exception as e:
            raise RuntimeError(f"Failed to initialize local model weights: {e}")
    return HFInferenceEmbeddings()


model = get_embeddings()

_vectorstore = None


def pineconevectorstore():
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore

    api_key = os.getenv("PINECONE_API_KEY")
    if not api_key:
        raise RuntimeError("PINECONE_API_KEY environment variable is not set")

    pc = Pinecone(api_key)

    index_name = os.getenv("PINECONE_INDEX", "course-chat-bot")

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
