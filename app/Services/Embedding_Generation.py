from app.Vectordb.pinecone_config import pineconevectorstore

vectorstore = pineconevectorstore()


class Repository:
    def add_documents(self, documents):
        if not documents:
            raise ValueError("No text chunks generated")
        vectorstore.add_documents(documents=documents)
        return {"status": "success", "chunks_stored": len(documents)}

    def find_video(self, course_id: str, video_id: str):
        matches = vectorstore.similarity_search(
            query=".",
            k=1,
            filter={"course_id": course_id, "video_id": video_id},
        )
        if not matches:
            raise ValueError(f"Video '{video_id}' in course '{course_id}' not found")
        return matches

    def delete_video(self, course_id: str, video_id: str):
        vectorstore.delete(filter={"course_id": course_id, "video_id": video_id})

    def delete_course(self, course_id: str):
        matches = vectorstore.similarity_search(
            query=".",
            k=1,
            filter={"course_id": course_id},
        )
        if not matches:
            raise ValueError(f"Course '{course_id}' not found")
        vectorstore.delete(filter={"course_id": course_id})
