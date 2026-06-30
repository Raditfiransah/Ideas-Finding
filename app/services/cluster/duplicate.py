from app.db.models.session import IdeaModel
from app.services.memory.vector_memory import vector_memory
from app.services.llm import LLMFactory
from app.services.llm.base import LLMConfig
from app.core.config import settings
from typing import List, Set, Tuple
from loguru import logger

class DuplicateDetector:
    """Detects duplicates in generated ideas using keyword Jaccard overlap and Qdrant semantic similarity."""

    @staticmethod
    def _get_jaccard_similarity(set1: Set[str], set2: Set[str]) -> float:
        if not set1 or not set2:
            return 0.0
        return len(set1.intersection(set2)) / len(set1.union(set2))

    async def detect_duplicates(
        self,
        ideas: List[IdeaModel],
        jaccard_threshold: float = 0.50,
        semantic_threshold: float = 0.85
    ) -> List[Tuple[IdeaModel, IdeaModel, str]]:
        """
        Compares ideas within a list. Returns pairs of (idea_a, idea_b, detection_type).
        Only compares ideas from different agents or later points in time.
        """
        duplicates = []
        n = len(ideas)
        
        # 1. Keyword matching via Jaccard similarity
        for i in range(n):
            for j in range(i + 1, n):
                idea_a = ideas[i]
                idea_b = ideas[j]
                
                # Get keywords from raw_output
                k1 = set(idea_a.raw_output.get("keywords", [])) if idea_a.raw_output else set()
                k2 = set(idea_b.raw_output.get("keywords", [])) if idea_b.raw_output else set()
                
                jaccard = self._get_jaccard_similarity(k1, k2)
                if jaccard >= jaccard_threshold:
                    duplicates.append((idea_a, idea_b, f"Keyword match (Jaccard: {jaccard:.2f})"))
                    continue

        # 2. Semantic matching via Qdrant Vector search
        try:
            config = LLMConfig(model=settings.LLM_DEFAULT_MODEL, temperature=0.0)
            provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)
            
            for idea in ideas:
                # Generate embedding for checking semantic similarity
                text = f"{idea.title}\n{idea.content}"
                embedding = await provider.get_embedding(text)
                
                # Search similar in Qdrant
                similar = await vector_memory.search_similar_ideas(
                    embedding=embedding,
                    limit=3,
                    threshold=semantic_threshold
                )
                
                for sim in similar:
                    # Ignore comparing with itself
                    if sim["idea_id"] == str(idea.id):
                        continue
                    
                    # Find matching idea in local list
                    matching_idea = next((x for x in ideas if str(x.id) == sim["idea_id"]), None)
                    if matching_idea and matching_idea.id != idea.id:
                        # Prevent duplicate pairs
                        pair_exists = any(
                            (x[0].id == idea.id and x[1].id == matching_idea.id) or
                            (x[0].id == matching_idea.id and x[1].id == idea.id)
                            for x in duplicates
                        )
                        if not pair_exists:
                            duplicates.append((idea, matching_idea, f"Semantic match (Score: {sim['score']:.2f})"))
        except Exception as e:
            logger.warning(f"Failed semantic duplicate check: {e}")

        return duplicates

# Singleton detector instance
duplicate_detector = DuplicateDetector()
