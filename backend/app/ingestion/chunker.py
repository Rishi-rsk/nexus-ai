
def create_chunks(
    pages: list[dict],
    chunk_size: int = 600,
    overlap: int = 100
) -> list[dict]:

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap.")

    chunks = []
    chunk_id = 0

    for page in pages:
        text = page["text"].strip()
        start = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "chunk_id": chunk_id,
                    "page_number": page["page_number"],
                    "text": chunk_text
                })
                chunk_id += 1

            if end == len(text):
                break

            start = end - overlap

    return chunks
