import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer


class EmbeddingService:
    def __init__(self, dimension: int) -> None:
        self.dimension = dimension
        self.vectorizer = HashingVectorizer(
            n_features=dimension,
            alternate_sign=False,
            norm=None,
            lowercase=True,
            ngram_range=(1, 2),
        )

    def embed(self, text: str) -> list[float]:
        matrix = self.vectorizer.transform([text])
        dense = matrix.toarray().astype(np.float32)[0]

        norm = np.linalg.norm(dense)
        if norm > 0:
            dense = dense / norm
        return dense.tolist()

