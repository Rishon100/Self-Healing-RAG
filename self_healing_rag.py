import os

import chromadb
from dotenv import load_dotenv
from google import genai
from sentence_transformers import SentenceTransformer

import time
from google.genai import errors

# 1. Load the Gemini API key
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY was not found in the .env file.")

ai_client = genai.Client(api_key=api_key)

# 2. Load the embedding model
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

# 3. Connect to our existing cosine collection
db_client = chromadb.PersistentClient(path="./chroma_db")
collection = db_client.get_collection(name="my_documents_cosine")

threshold = 0.90


class GeminiTemporarilyUnavailable(Exception):
    """Raised when Gemini remains unavailable after retries."""


def generate_content_with_retry(prompt):
    transient_errors = {429, 500, 502, 503, 504}

    for attempt in range(3):
        try:
            return ai_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )

        except errors.APIError as error:
            status_code = getattr(error, "code", None)
            error_text = str(error).lower()

            if (
                status_code == 429
                and (
                     "per day limit exceeded" in error_text
                      or "requestsperday" in error_text
                )
            ):
                raise GeminiTemporarilyUnavailable(
                    "Gemini's daily free-tier quota has been reached. "
                    "Please try again after the quota resets."
                ) from error

            if status_code not in transient_errors:
                raise

            if attempt == 2:
                raise GeminiTemporarilyUnavailable(
                    "Gemini is temporarily busy or unavailable. "
                    "Please try again shortly."
                ) from error

            # Use Gemini's suggested retry delay when available.
            retry_delay = None
            for detail in getattr(error, "details", []) or []:
                if isinstance(detail, dict):
                    retry_info = detail.get("retryDelay")
                    if retry_info:
                        try:
                            retry_delay = float(
                                retry_info.removesuffix("s")
                            )
                            break
                        except (ValueError, AttributeError):
                            pass

            # Fallback when Gemini doesn't provide a usable delay.
            if retry_delay is None:
                retry_delay = 2 ** (attempt + 1)

            print(
                f"Gemini error {status_code}. "
                f"Retrying in {retry_delay} seconds..."
            )
            time.sleep(retry_delay)

# 4. Retrieve and filter relevant chunks
def retrieve_relevant_chunks(search_query, chat_id):
    query_embedding = embedding_model.encode(search_query).tolist()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=4,
        where={"chat_id": chat_id},
    )

    documents = results["documents"][0] if results["documents"] else []
    distances = results["distances"][0] if results["distances"] else []

    relevant_chunks = []

    print(f"\nSearching with: {search_query}")
    print(f"Active chat ID: {chat_id}")

    for document, distance in zip(documents, distances):
        print(f"Cosine distance: {distance:.4f}")

        if distance <= threshold:
            relevant_chunks.append(document)

    return relevant_chunks


# 5. Main function called by FastAPI
def answer_question(question, chat_id):
    question = question.strip()

    if not question:
        return {
            "answer": None,
            "verified": False,
            "message": "Please provide a question.",
        }

    # Retrieve using the original question
    relevant_chunks = retrieve_relevant_chunks(question, chat_id)

    # 6. Rewrite the query and retry once if retrieval fails
    if not relevant_chunks:
        print("\nRetrieval failed. Trying query rewriting...")

        rewrite_prompt = f"""
        Rewrite the user's question as a short alternative search query
        for finding relevant information in a document collection.

        Preserve the original meaning.
        Do not answer the question.
        Return only the rewritten search query.

        User question: {question}
        """

        rewrite_response = generate_content_with_retry(rewrite_prompt)

        rewritten_query = (rewrite_response.text or "").strip()

        if not rewritten_query:
            return {
                "answer": None,
                "verified": False,
                "message": "Query rewriting failed.",
            }

        print(f"Rewritten query: {rewritten_query}")
        relevant_chunks = retrieve_relevant_chunks(rewritten_query, chat_id)

    # 7. Stop if both retrieval attempts fail
    if not relevant_chunks:
        return {
            "answer": None,
            "verified": False,
            "message": "No sufficiently relevant information was found.",
        }

    # 8. Build context from relevant chunks
    context = "\n\n".join(relevant_chunks)

    # 9. Generate an answer
    prompt = f"""
    Answer the user's question using only the provided context.

    Write in natural, clear, conversational language.
    Do not copy sentences word-for-word unless the user asks for an exact quote.
    Paraphrase the information while preserving its meaning.
    Keep the answer concise and directly answer the question.
    Do not add facts that are not supported by the context.
    If the context does not contain the answer, say that the information is not available. 

    Context:
    {context}

    Question:
    {question}
    """

    response = generate_content_with_retry(prompt)

    answer = (response.text or "").strip()

    if not answer:
        return {
            "answer": None,
            "verified": False,
            "message": "Answer generation failed.",
        }

    print("\nGenerated answer:")
    print(answer)

    # 10. Verify the answer
    verification_prompt = f"""
    Check whether the answer is supported by the provided context.

    Return only SUPPORTED or NOT_SUPPORTED.

    Context:
    {context}

    Question:
    {question}

    Answer:
    {answer}
    """

    verification_response = generate_content_with_retry(verification_prompt)

    verification_result = (
        (verification_response.text or "").strip().upper()
    )

    # 11. Correct the answer if verification fails
    if verification_result != "SUPPORTED":
        print("Verification failed. Trying to correct the answer...")

        correction_prompt = f"""
        Answer the question using only the provided context.

        Do not add facts that are not supported by the context.
        If the context does not contain the answer, say:
        "I couldn't find that information in the provided notes."

        Context:
        {context}

        Question:
        {question}

        Previous answer that failed verification:
        {answer}

        Return only the corrected answer.
        """

        correction_response = generate_content_with_retry(correction_prompt)

        corrected_answer = (correction_response.text or "").strip()

        if not corrected_answer:
            return {
                "answer": None,
                "verified": False,
                "message": "Correction failed. No verified answer is available.",
            }

        # Verify the corrected answer once
        corrected_verification_prompt = f"""
        Check whether the answer is supported by the provided context.

        Return only SUPPORTED or NOT_SUPPORTED.

        Context:
        {context}

        Question:
        {question}

        Answer:
        {corrected_answer}
        """

        corrected_verification_response = generate_content_with_retry(corrected_verification_prompt)

        verification_result = (
            (corrected_verification_response.text or "")
            .strip()
            .upper()
        )

        answer = corrected_answer

    # 12. Return the result to FastAPI
    if verification_result == "SUPPORTED":
        return {
            "answer": answer,
            "verified": True,
            "message": "Verification passed.",
        }

    return {
        "answer": None,
        "verified": False,
        "message": "Verification failed after correction. No verified answer is available.",
    }
