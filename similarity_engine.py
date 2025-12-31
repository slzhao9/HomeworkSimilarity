import math
import numpy as np
from PIL import Image
from scipy.fftpack import dct
import collections
import hashlib

class SimilarityEngine:
    @staticmethod
    def cosine_similarity(content1, content2):
        """Calculate cosine similarity between two lists of words (sparse approach)."""
        if not content1 or not content2:
            return 0.0
            
        counter1 = collections.Counter(content1)
        counter2 = collections.Counter(content2)
        
        # Only iterate over words present in both for the dot product
        intersection = set(counter1.keys()) & set(counter2.keys())
        dot_product = sum(counter1[w] * counter2[w] for w in intersection)
        
        magnitude1 = math.sqrt(sum(v**2 for v in counter1.values()))
        magnitude2 = math.sqrt(sum(v**2 for v in counter2.values()))
        
        if magnitude1 * magnitude2 == 0:
            return 0.0
        return dot_product / (magnitude1 * magnitude2)

    @staticmethod
    def jaccard_similarity(list1, list2):
        """Calculate Jaccard similarity between two lists of words."""
        set1 = set(list1)
        set2 = set(list2)
        intersection = set1.intersection(set2)
        union = set1.union(set2)
        if not union:
            return 0.0
        return len(intersection) / len(union)

    @staticmethod
    def get_simhash(word_list):
        """Calculate 64-bit SimHash fingerprint for a list of words."""
        if not word_list:
            return 0
        
        v = [0] * 64
        for word in word_list:
            # Use md5 to get a 64-bit hash (taking first 16 chars)
            h_str = hashlib.md5(word.encode('utf-8')).hexdigest()[:16]
            h = int(h_str, 16)
            for i in range(64):
                if (h >> i) & 1:
                    v[i] += 1
                else:
                    v[i] -= 1
        
        fingerprint = 0
        for i in range(64):
            if v[i] > 0:
                fingerprint += (1 << i)
        return fingerprint

    @staticmethod
    def simhash_similarity(list1, list2):
        """Calculate similarity based on Hamming distance of SimHash fingerprints."""
        h1 = SimilarityEngine.get_simhash(list1)
        h2 = SimilarityEngine.get_simhash(list2)
        
        if h1 == 0 or h2 == 0:
            return 0.0
            
        x = h1 ^ h2
        distance = 0
        while x:
            x &= x - 1
            distance += 1
            
        # Similarity = (64 - distance) / 64
        return (64 - distance) / 64.0

    @staticmethod
    def get_ngrams(word_list, n=2):
        """Generate N-Gram character sequences from word list."""
        full_text = "".join(word_list)
        if len(full_text) < n:
            return [full_text] if full_text else []
        return [full_text[i:i+n] for i in range(len(full_text)-n+1)]

    @staticmethod
    def ngram_jaccard_similarity(list1, list2, n=2):
        """Calculate Jaccard similarity using N-Gram character sequences."""
        ng1 = set(SimilarityEngine.get_ngrams(list1, n))
        ng2 = set(SimilarityEngine.get_ngrams(list2, n))
        
        intersection = ng1.intersection(ng2)
        union = ng1.union(ng2)
        
        if not union:
            return 0.0
        return len(intersection) / len(union)

    @staticmethod
    def get_phash(image_stream):
        """Calculate PHash for an image from a stream."""
        try:
            img = Image.open(image_stream).convert('L').resize((32, 32), Image.Resampling.LANCZOS)
            pixels = np.array(img, dtype=np.float32)
            
            # 2D DCT
            dct_matrix = dct(dct(pixels.T, norm='ortho').T, norm='ortho')
            
            # Top-left 8x8
            top_left = dct_matrix[:8, :8]
            avg = np.mean(top_left)
            
            bits = "".join(['1' if pixel >= avg else '0' for pixel in top_left.flatten()])
            return bits
        except Exception as e:
            print(f"PHash calculation error: {e}")
            return "0" * 64

    @staticmethod
    def phash_similarity(hash1, hash2):
        """Calculate PHash similarity with non-linear adjustment as in Java."""
        if len(hash1) != len(hash2) or len(hash1) == 0:
            return 0.0
        
        num = sum(1 for a, b in zip(hash1, hash2) if a == b)
        length = len(hash1)
        ratio = num / length
        
        # Java logic: switch (num / 10)
        tens = num // 10
        if tens == 6:
            sim = math.pow(ratio, 2)
        elif tens == 5:
            if num > 54:
                sim = math.pow(ratio, 3)
            else:
                sim = math.pow(ratio, 4)
        elif tens == 4:
            if num > 44:
                sim = math.pow(ratio, 3.5)
            else:
                sim = math.pow(ratio, 3)
        elif tens == 3:
            sim = math.pow(ratio, 2.5)
        else:
            sim = math.pow(ratio, 3)
        return sim

    @staticmethod
    def calculate_weighted_similarity(scores, weights):
        """
        Calculate final weighted similarity score.
        scores: dict of {method_name: score}
        weights: dict of {method_name: normalized_weight}
        """
        total_sim = 0.0
        for method, weight in weights.items():
            score = scores.get(method, 0.0)
            total_sim += score * weight
            
        return total_sim
