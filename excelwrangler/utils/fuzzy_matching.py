"""
High-performance fuzzy matching utilities using RapidFuzz.
"""

from typing import List, Tuple, Optional, Union, Dict, Any
from abc import ABC, abstractmethod
import pandas as pd

try:
    from rapidfuzz import fuzz, process
    RAPIDFUZZ_AVAILABLE = True
except ImportError:
    RAPIDFUZZ_AVAILABLE = False

from ..config.manager import get_config
from ..utils.logging import get_logger, performance_monitor
from ..utils.exceptions import ExcelWranglerError


class FuzzyMatchingEngine(ABC):
    """Abstract base class for fuzzy matching engines."""
    
    @abstractmethod
    def similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings."""
        pass
    
    @abstractmethod
    def find_best_match(
        self, 
        query: str, 
        choices: List[str], 
        threshold: float = 0.8
    ) -> Optional[Tuple[str, float]]:
        """Find the best match for a query in a list of choices."""
        pass
    
    @abstractmethod
    def find_all_matches(
        self, 
        query: str, 
        choices: List[str], 
        threshold: float = 0.8
    ) -> List[Tuple[str, float]]:
        """Find all matches above threshold for a query."""
        pass


class RapidFuzzEngine(FuzzyMatchingEngine):
    """High-performance fuzzy matching using RapidFuzz."""
    
    def __init__(self, scorer=None):
        """
        Initialize RapidFuzz engine.
        
        Args:
            scorer: RapidFuzz scorer function (default: fuzz.WRatio)
        """
        if not RAPIDFUZZ_AVAILABLE:
            raise ExcelWranglerError(
                "RapidFuzz is not available. Install with: pip install rapidfuzz",
                error_code="RAPIDFUZZ_NOT_AVAILABLE",
                suggestions=[
                    "Install RapidFuzz: pip install rapidfuzz",
                    "Use the builtin fuzzy matching engine instead"
                ]
            )
        
        self.scorer = scorer or fuzz.WRatio
        self.logger = get_logger("fuzzy_matching")
    
    @performance_monitor("fuzzy_similarity")
    def similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings using RapidFuzz."""
        if not str1 or not str2:
            return 0.0
        
        # Normalize strings
        str1_norm = str(str1).strip().lower()
        str2_norm = str(str2).strip().lower()
        
        if str1_norm == str2_norm:
            return 1.0
        
        # Use RapidFuzz scorer
        score = self.scorer(str1_norm, str2_norm)
        return score / 100.0  # Convert to 0-1 range
    
    @performance_monitor("fuzzy_best_match")
    def find_best_match(
        self, 
        query: str, 
        choices: List[str], 
        threshold: float = 0.8
    ) -> Optional[Tuple[str, float]]:
        """Find the best match using RapidFuzz process.extractOne."""
        if not query or not choices:
            return None
        
        query_norm = str(query).strip().lower()
        choices_norm = [str(choice).strip().lower() for choice in choices]
        
        try:
            result = process.extractOne(
                query_norm, 
                choices_norm, 
                scorer=self.scorer,
                score_cutoff=threshold * 100  # RapidFuzz uses 0-100 scale
            )
            
            if result:
                match_text, score, index = result
                original_choice = choices[index]
                return (original_choice, score / 100.0)
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error in fuzzy matching: {e}")
            return None
    
    @performance_monitor("fuzzy_all_matches")
    def find_all_matches(
        self, 
        query: str, 
        choices: List[str], 
        threshold: float = 0.8
    ) -> List[Tuple[str, float]]:
        """Find all matches above threshold using RapidFuzz process.extract."""
        if not query or not choices:
            return []
        
        query_norm = str(query).strip().lower()
        choices_norm = [str(choice).strip().lower() for choice in choices]
        
        try:
            results = process.extract(
                query_norm,
                choices_norm,
                scorer=self.scorer,
                score_cutoff=threshold * 100,
                limit=None  # Return all matches above threshold
            )
            
            # Convert back to original choices and normalize scores
            matches = []
            for match_text, score, index in results:
                original_choice = choices[index]
                matches.append((original_choice, score / 100.0))
            
            # Sort by score descending
            matches.sort(key=lambda x: x[1], reverse=True)
            return matches
            
        except Exception as e:
            self.logger.error(f"Error in fuzzy matching: {e}")
            return []


class BuiltinFuzzyEngine(FuzzyMatchingEngine):
    """Fallback fuzzy matching using built-in Levenshtein distance."""
    
    def __init__(self):
        self.logger = get_logger("fuzzy_matching")
    
    def similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity using Levenshtein distance."""
        if not str1 or not str2:
            return 0.0
        
        str1_norm = str(str1).strip().lower()
        str2_norm = str(str2).strip().lower()
        
        if str1_norm == str2_norm:
            return 1.0
        
        # Calculate Levenshtein distance
        distance = self._levenshtein_distance(str1_norm, str2_norm)
        max_len = max(len(str1_norm), len(str2_norm))
        
        if max_len == 0:
            return 1.0
        
        return 1.0 - (distance / max_len)
    
    def find_best_match(
        self, 
        query: str, 
        choices: List[str], 
        threshold: float = 0.8
    ) -> Optional[Tuple[str, float]]:
        """Find best match using built-in similarity."""
        if not query or not choices:
            return None
        
        best_match = None
        best_score = 0.0
        
        for choice in choices:
            score = self.similarity(query, choice)
            if score >= threshold and score > best_score:
                best_score = score
                best_match = choice
        
        return (best_match, best_score) if best_match else None
    
    def find_all_matches(
        self, 
        query: str, 
        choices: List[str], 
        threshold: float = 0.8
    ) -> List[Tuple[str, float]]:
        """Find all matches above threshold."""
        if not query or not choices:
            return []
        
        matches = []
        for choice in choices:
            score = self.similarity(query, choice)
            if score >= threshold:
                matches.append((choice, score))
        
        # Sort by score descending
        matches.sort(key=lambda x: x[1], reverse=True)
        return matches
    
    def _levenshtein_distance(self, str1: str, str2: str) -> int:
        """Calculate Levenshtein distance between two strings."""
        len1, len2 = len(str1), len(str2)
        
        # Create distance matrix
        matrix = [[0] * (len2 + 1) for _ in range(len1 + 1)]
        
        # Initialize first row and column
        for i in range(len1 + 1):
            matrix[i][0] = i
        for j in range(len2 + 1):
            matrix[0][j] = j
        
        # Fill the matrix
        for i in range(1, len1 + 1):
            for j in range(1, len2 + 1):
                cost = 0 if str1[i-1] == str2[j-1] else 1
                matrix[i][j] = min(
                    matrix[i-1][j] + 1,      # deletion
                    matrix[i][j-1] + 1,      # insertion
                    matrix[i-1][j-1] + cost  # substitution
                )
        
        return matrix[len1][len2]


class FuzzyMatcher:
    """High-level fuzzy matching interface."""
    
    def __init__(self, engine: Optional[FuzzyMatchingEngine] = None):
        """
        Initialize fuzzy matcher.
        
        Args:
            engine: Fuzzy matching engine to use (auto-detected if None)
        """
        self.config = get_config()
        self.logger = get_logger("fuzzy_matching")
        
        if engine:
            self.engine = engine
        else:
            self.engine = self._create_engine()
    
    def _create_engine(self) -> FuzzyMatchingEngine:
        """Create appropriate fuzzy matching engine based on config and availability."""
        engine_type = self.config.get_profile().extraction.fuzzy_engine
        
        if engine_type == "rapidfuzz" and RAPIDFUZZ_AVAILABLE:
            self.logger.info("Using RapidFuzz engine for fuzzy matching")
            return RapidFuzzEngine()
        elif engine_type == "rapidfuzz" and not RAPIDFUZZ_AVAILABLE:
            self.logger.warning("RapidFuzz requested but not available, falling back to builtin")
            return BuiltinFuzzyEngine()
        else:
            self.logger.info("Using builtin fuzzy matching engine")
            return BuiltinFuzzyEngine()
    
    def find_in_dataframe(
        self, 
        df: pd.DataFrame, 
        query: str, 
        threshold: float = None
    ) -> Optional[Tuple[int, int, float]]:
        """
        Find query text in DataFrame using fuzzy matching.
        
        Args:
            df: DataFrame to search in
            query: Text to search for
            threshold: Similarity threshold (uses config default if None)
            
        Returns:
            Tuple of (row, col, score) if found, None otherwise
        """
        if threshold is None:
            threshold = self.config.get_profile().extraction.fuzzy_threshold
        
        best_match = None
        best_score = 0.0
        
        for row_idx in range(len(df)):
            for col_idx in range(len(df.columns)):
                cell_value = df.iloc[row_idx, col_idx]
                
                if pd.isna(cell_value):
                    continue
                
                cell_str = str(cell_value).strip()
                if not cell_str:
                    continue
                
                score = self.engine.similarity(query, cell_str)
                
                if score >= threshold and score > best_score:
                    best_score = score
                    best_match = (row_idx, col_idx, score)
        
        return best_match
    
    def find_similar_columns(
        self, 
        df: pd.DataFrame, 
        target_columns: List[str], 
        threshold: float = None
    ) -> Dict[str, Optional[str]]:
        """
        Find similar column names in DataFrame.
        
        Args:
            df: DataFrame to search in
            target_columns: List of target column names to find
            threshold: Similarity threshold
            
        Returns:
            Dictionary mapping target columns to found columns (or None)
        """
        if threshold is None:
            threshold = self.config.get_profile().extraction.fuzzy_threshold
        
        available_columns = [str(col) for col in df.columns]
        result = {}
        
        for target in target_columns:
            match = self.engine.find_best_match(target, available_columns, threshold)
            result[target] = match[0] if match else None
        
        return result
    
    def similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings."""
        return self.engine.similarity(str1, str2)
    
    def find_best_match(
        self, 
        query: str, 
        choices: List[str], 
        threshold: float = None
    ) -> Optional[Tuple[str, float]]:
        """Find best match for query in choices."""
        if threshold is None:
            threshold = self.config.get_profile().extraction.fuzzy_threshold
        
        return self.engine.find_best_match(query, choices, threshold)


# Global fuzzy matcher instance
_global_matcher: Optional[FuzzyMatcher] = None


def get_fuzzy_matcher() -> FuzzyMatcher:
    """Get global fuzzy matcher instance."""
    global _global_matcher
    if _global_matcher is None:
        _global_matcher = FuzzyMatcher()
    return _global_matcher


def reset_fuzzy_matcher():
    """Reset global fuzzy matcher (mainly for testing)."""
    global _global_matcher
    _global_matcher = None