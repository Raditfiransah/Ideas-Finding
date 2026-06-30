from app.services.orchestrator.graph import build_deliberation_graph
from uuid import UUID
from datetime import datetime
import json
from loguru import logger

from app.db.session import async_session
from app.db.models.session import SessionModel, IdeaModel, ClusterModel, FinalOutputModel
from app.services.memory.session_memory import session_memory
from app.services.memory.long_term_memory import long_term_memory

class DeliberationRunner:
    """Executes the deliberation graph for a session and persists results."""

    def __init__(self, session_id: UUID, config: dict = None):
        self.session_id = session_id
        self.config = config or {}
        self.graph = build_deliberation_graph()

    async def run(self, user_prompt: str) -> dict:
        """Run the deliberation pipeline and write results to the database."""
        initial_state = {
            "session_id": self.session_id,
            "user_prompt": user_prompt,
            "iteration_count": 0,
            "max_iterations": self.config.get("max_iterations", 3),
            "ideas": [],
            "normalized_ideas": [],
            "duplicates": [],
            "clusters": [],
            "rankings": [],
            "cross_reviews": [],
            "fusions": [],
            "candidates": [],
            "current_stage": "pending",
            "error": None,
            "status": "running",
            "problem_understanding": None,
            "task_decomposition": None,
            "reflection_result": None,
            "judgment": None,
            "final_output": None
        }

        try:
            logger.info(f"Invoking deliberation graph for session: {self.session_id}")
            final_state = await self.graph.ainvoke(initial_state)
            
            # Persist all output data to the database
            await self._persist_results(final_state)
            
            return final_state["final_output"]
        except Exception as e:
            logger.exception(f"Deliberation runner failed for session {self.session_id}: {e}")
            await self._mark_failed(str(e))
            raise e

    async def _persist_results(self, state: dict):
        """Save ideas, clusters, and final output models to PostgreSQL."""
        async with async_session() as db:
            try:
                # 1. Update Session status and metadata
                session_db = await db.get(SessionModel, self.session_id)
                if session_db:
                    session_db.status = "completed"
                    session_db.problem_understanding = state.get("problem_understanding")
                    session_db.task_decomposition = state.get("task_decomposition")
                    session_db.completed_at = datetime.utcnow()
                
                # 2. Add Ideas
                for idea_data in state.get("ideas", []):
                    idea_db = IdeaModel(
                        id=UUID(idea_data["id"]),
                        session_id=self.session_id,
                        agent_type=idea_data["agent_type"],
                        title=idea_data["title"],
                        summary=idea_data["summary"],
                        reasoning=idea_data["reasoning"],
                        advantages=idea_data["advantages"],
                        disadvantages=idea_data["disadvantages"],
                        risks=idea_data["risks"],
                        assumptions=idea_data["assumptions"],
                        required_resources=idea_data["required_resources"],
                        confidence=idea_data["confidence"],
                        evidence=idea_data["evidence"],
                        references=idea_data["references"],
                        category=idea_data["category"],
                        status=idea_data["status"]
                    )
                    db.add(idea_db)

                # 3. Add Clusters
                for cluster_data in state.get("clusters", []):
                    # Check idea IDs are valid UUIDs
                    idea_uuids = [UUID(uid) for uid in cluster_data["idea_ids"]]
                    cluster_db = ClusterModel(
                        id=UUID(cluster_data["id"]),
                        session_id=self.session_id,
                        name=cluster_data["name"],
                        description=cluster_data["description"],
                        idea_ids=idea_uuids,
                        average_confidence=cluster_data["average_confidence"],
                        total_support=cluster_data["total_support"]
                    )
                    db.add(cluster_db)

                # 4. Add Final Output
                fo_data = state.get("final_output", {})
                if fo_data:
                    final_out_db = FinalOutputModel(
                        session_id=self.session_id,
                        executive_summary=fo_data["executive_summary"],
                        selected_solution=fo_data["selected_solution"],
                        reason=fo_data["reason"],
                        tradeoffs=fo_data["tradeoffs"],
                        implementation_plan=fo_data["implementation_plan"],
                        potential_risks=fo_data["potential_risks"],
                        confidence=fo_data["confidence"],
                        alternative_solutions=fo_data["alternative_solutions"],
                        deliberation_metadata=fo_data["deliberation_metadata"]
                    )
                    db.add(final_out_db)

                await db.commit()
                logger.info(f"Successfully persisted results for session: {self.session_id}")
                
                # Cache final state in Redis
                session_memory.set_state(str(self.session_id), state)
                
                # Save to Qdrant long-term memory
                if fo_data:
                    await long_term_memory.save_session_memory(
                        session_id=str(self.session_id),
                        prompt=state.get("user_prompt", ""),
                        summary=fo_data.get("executive_summary", "")
                    )
            except Exception as e:
                logger.error(f"Error persisting session data: {e}")
                await db.rollback()
                raise e

    async def _mark_failed(self, error_message: str):
        """Mark session status as failed in database."""
        async with async_session() as db:
            try:
                session_db = await db.get(SessionModel, self.session_id)
                if session_db:
                    session_db.status = "failed"
                    session_db.session_metadata = {"error": error_message}
                    await db.commit()
            except Exception as e:
                logger.error(f"Error marking session as failed: {e}")
