with open("ai_notes.txt", "r", encoding="utf-8") as file:
    text = file.read()

chunks = text.strip().split("\n\n")

for i, chunk in enumerate(chunks, start=1):
    print(f"\nChunk {i}:")
    print(chunk)
