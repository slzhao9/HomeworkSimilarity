from similarity_engine import SimilarityEngine
from document_processor import DocumentProcessor
import os

def test_similarity_logic():
    print("Testing Advanced Similarity Logic...")
    words1 = ["我", "喜欢", "编程", "Python"]
    words2 = ["我", "非常", "喜欢", "使用", "Python"]
    
    # Test individual methods
    cos = SimilarityEngine.cosine_similarity(words1, words2)
    jac = SimilarityEngine.jaccard_similarity(words1, words2)
    simh = SimilarityEngine.simhash_similarity(words1, words2)
    ngram = SimilarityEngine.ngram_jaccard_similarity(words1, words2, n=2)
    
    print(f"Cosine: {cos:.4f}")
    print(f"Jaccard: {jac:.4f}")
    print(f"SimHash: {simh:.4f}")
    print(f"N-Gram(2): {ngram:.4f}")
    
    # Test weighted calculation
    scores = {'cos': cos, 'jac': jac, 'simhash': simh, 'ngram': ngram}
    weights = {'cos': 0.4, 'jac': 0.3, 'simhash': 0.2, 'ngram': 0.1}
    
    weighted = SimilarityEngine.calculate_weighted_similarity(scores, weights)
    print(f"Final Weighted Sim (Text only): {weighted:.4f}")

    print("\nTesting Segmentation...")
    text = "这是一个测试文本123abc"
    words = DocumentProcessor.segment(text, use_smart=True)
    print(f"Segmented (Smart): {words}")
    
    print("\nTesting PHash Logic...")
    h1 = "1" * 64
    h2 = "1" * 60 + "0" * 4
    sim = SimilarityEngine.phash_similarity(h1, h2)
    print(f"PHash Similarity (60/64 match): {sim:.4f}")

if __name__ == "__main__":
    test_similarity_logic()
