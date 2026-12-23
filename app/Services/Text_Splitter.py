from langchain_text_splitters import RecursiveCharacterTextSplitter
from dotenv import load_dotenv

load_dotenv()


class Textsplit:
    def __init__(self):
        pass

    def split(self, docs):
        splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=200)
        chunks = splitter.split_documents([docs])
        if not chunks:
            raise ValueError(
                "Recursive Character Text Splitter Failed to generate chunks"
            )
        return chunks
