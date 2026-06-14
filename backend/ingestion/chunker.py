class Chunker:
    """Splits text into overlapping windows (~512 tokens, 64-token overlap)."""

    def __init__(self, size_chars=2048, overlap_chars=256):
        self.__size = size_chars
        self.__step = max(1, size_chars - overlap_chars)

    def chunk(self, text):
        length = max(1, len(text))
        starts = range(0, length, self.__step)
        windows = (text[start : start + self.__size].strip() for start in starts)
        return [window for window in windows if window]
