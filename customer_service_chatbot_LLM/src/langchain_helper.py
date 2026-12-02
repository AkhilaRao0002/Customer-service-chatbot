
import csv
from pathlib import Path

from langchain_core.documents import Document
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


# ---------------------------------------------------------
# PATHS
# ---------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

CSV_FILE = PROJECT_DIR / "dataset" / "dataset.csv"
VECTOR_DB_PATH = PROJECT_DIR / "faiss_index"

# ---------------------------------------------------------
# EMBEDDING MODEL
# ---------------------------------------------------------

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)


# ---------------------------------------------------------
# LOAD FAQ DATA
# ---------------------------------------------------------

def load_faq_documents():
    """Load the original prompt-response FAQ CSV."""

    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"FAQ dataset not found: {CSV_FILE}"
        )

    documents = []

    try:
        file = open(
            CSV_FILE,
            "r",
            encoding="utf-8-sig",
            newline="",
        )
        # Validate the encoding before reading.
        file.read()
        file.seek(0)

    except UnicodeDecodeError:
        file = open(
            CSV_FILE,
            "r",
            encoding="cp1252",
            newline="",
        )

    with file:
        reader = csv.DictReader(file)

        if not {"prompt", "response"}.issubset(
            reader.fieldnames or []
        ):
            raise ValueError(
                "FAQ CSV must contain prompt and response columns."
            )

        for row in reader:
            question = (row.get("prompt") or "").strip()
            answer = (row.get("response") or "").strip()

            if not question or not answer:
                continue

            documents.append(
                Document(
                    page_content=(
                        f"Question: {question}\n"
                        f"Answer: {answer}"
                    ),
                    metadata={
                        "question": question,
                        "answer": answer,
                        "source": "Original FAQ CSV",
                    },
                )
            )

    if not documents:
        raise ValueError("No valid FAQ records were found.")

    return documents


# ---------------------------------------------------------
# CREATE AND SAVE FAISS DATABASE
# ---------------------------------------------------------

def create_vector_db():
    """Build the FAISS index from the original FAQ CSV."""

    documents = load_faq_documents()

    vector_db = FAISS.from_documents(
        documents=documents,
        embedding=embeddings,
    )

    vector_db.save_local(str(VECTOR_DB_PATH))

    return {
        "status": "created",
        "documents_indexed": len(documents),
        "location": str(VECTOR_DB_PATH),
    }


# ---------------------------------------------------------
# LOAD EXISTING FAISS DATABASE
# ---------------------------------------------------------

def get_vector_db():
    """Load the saved FAISS index."""

    if not VECTOR_DB_PATH.exists():
        raise FileNotFoundError(
            "FAISS index does not exist. "
            "Run create_vector_db() first."
        )

    return FAISS.load_local(
        str(VECTOR_DB_PATH),
        embeddings,
        allow_dangerous_deserialization=True,
    )


# ---------------------------------------------------------
# SEARCH FAQ DATABASE
# ---------------------------------------------------------

def search_faq(question: str, k: int = 3):
    """
    Retrieve the most relevant FAQ entries.

    Returns structured results for the chatbot to evaluate.
    """

    if not question or not question.strip():
        return []

    vector_db = get_vector_db()

    results = vector_db.similarity_search_with_score(
        question.strip(),
        k=k,
    )

    matches = []

    for document, distance in results:
        matches.append(
            {
                "question": document.metadata.get(
                    "question", ""
                ),
                "answer": document.metadata.get(
                    "answer", ""
                ),
                "source": document.metadata.get(
                    "source", "Original FAQ CSV"
                ),
                "distance": float(distance),
            }
        )

    return matches


# ---------------------------------------------------------
# INITIALIZE DATABASE WHEN RUN DIRECTLY
# ---------------------------------------------------------

if __name__ == "__main__":
    result = create_vector_db()

    print("FAISS database created successfully.")
    print(result)

    test_results = search_faq(
        "Can someone with no programming experience join?"
    )

    print("\nSample search results:")

    for item in test_results:
        print("\nQuestion:", item["question"])
        print("Answer:", item["answer"])
        print("Distance:", item["distance"])
