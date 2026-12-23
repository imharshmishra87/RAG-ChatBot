from app.Vectordb.pinecone_config import pineconevectorstore

vectorstore = pineconevectorstore()


def get_pinecone_namespace(tenant_id: str | None) -> str:
    if not tenant_id or tenant_id == "default":
        return ""
    return tenant_id


class BaseVectorstore:
    def adddocuments(self, documents, tenant_id: str = "default"):
        pass

    def similarity_search(
        self, query: str, course_id: str, video_id: str, tenant_id: str = "default"
    ):
        pass

    def deletecourse(self, course_id: str, tenant_id: str = "default"):
        pass

    def updatecourse(self, documents, tenant_id: str = "default"):
        pass

    def deletevideocourse(
        self, course_id: str, video_id: str, tenant_id: str = "default"
    ):
        pass


class Repository(BaseVectorstore):

    def adddocuments(self, documents, tenant_id: str = "default"):
        if not documents:
            raise ValueError("Chunks not found")

        ns = get_pinecone_namespace(tenant_id)
        vectorstore.add_documents(documents=documents, namespace=ns)

        return {
            "Status": "Success",
            "Message": "Embeddings are successfully stored in the Database",
        }

    def similarity_search(
        self, query: str, course_id: str, video_id: str, tenant_id: str = "default"
    ):
        ns = get_pinecone_namespace(tenant_id)
        match = vectorstore.similarity_search(
            query=query,
            filter={"course_id": course_id, "video_id": video_id},
            namespace=ns,
        )
        if not match:
            raise ValueError(
                "Could not find the content either the particular video or course does not exists in the database"
            )
        return match

    def deletevideocourse(
        self, course_id: str, video_id: str, tenant_id: str = "default"
    ):
        ns = get_pinecone_namespace(tenant_id)
        vectorstore.delete(
            filter={"video_id": video_id, "course_id": course_id},
            namespace=ns,
        )

    def deletecourse(self, course_id: str, tenant_id: str = "default"):
        ns = get_pinecone_namespace(tenant_id)
        match = vectorstore.similarity_search(
            query=".",
            k=1,
            filter={"course_id": course_id},
            namespace=ns,
        )

        if not match:
            raise ValueError(
                "Could not find the desired course, it does not exists in the database"
            )

        vectorstore.delete(
            filter={"course_id": course_id},
            namespace=ns,
        )
