import hashlib
import logging
from autopilotai.llm.base import BaseLLM
from autopilotai.llm.embeddings import EmbeddingService
from autopilotai.db.repositories.answer_repo import AnswerRepository
from autopilotai.schemas import AnswerRequest, CachedAnswer, AnswerResult
from datetime import datetime

logger = logging.getLogger(__name__)

ANSWER_SYSTEM_PROMPT = """You are a professional job applicant writing application answers.
Write answers that are authentic, professional, and tailored to the specific job.
Keep answers concise but compelling. Use first person."""


class AnswerEngine:
    def __init__(
        self,
        llm: BaseLLM,
        answer_repo: AnswerRepository,
        similarity_threshold: float = 0.85,
    ):
        self.llm = llm
        self.answer_repo = answer_repo
        self.embedding_service = EmbeddingService(llm)
        self.similarity_threshold = similarity_threshold

    def _hash_question(self, question: str) -> str:
        return hashlib.sha256(question.lower().strip().encode()).hexdigest()[:16]

    async def generate_answer(self, request: AnswerRequest) -> AnswerResult:
        q_hash = self._hash_question(request.question)

        # Check exact cache hit
        cached = await self.answer_repo.find_by_hash(q_hash)
        if cached and cached.success_score >= 0.4:
            logger.debug(f"Answer cache exact hit for: {request.question[:50]}")
            return AnswerResult(
                answer=cached.answer,
                confidence=cached.success_score,
                from_cache=True,
                question_hash=q_hash,
            )

        # Check similar answers via embeddings
        try:
            query_embedding = await self.embedding_service.embed(request.question)
            all_answers = await self.answer_repo.get_all_with_embeddings()
            candidates = [(a.question_hash, a.embedding) for a in all_answers if a.embedding]

            best_match = self.embedding_service.find_most_similar(
                query_embedding, candidates, self.similarity_threshold
            )
            if best_match:
                match_hash, score = best_match
                matched = await self.answer_repo.find_by_hash(match_hash)
                if matched and matched.success_score >= 0.4:
                    logger.debug(f"Answer cache similarity hit (score: {score:.2f})")
                    return AnswerResult(
                        answer=matched.answer,
                        confidence=score * matched.success_score,
                        from_cache=True,
                        question_hash=q_hash,
                    )
        except Exception as e:
            logger.warning(f"Embedding similarity check failed: {e}")
            query_embedding = []

        # Generate new answer
        answer = await self._generate_new_answer(request)

        # Cache it
        cached_answer = CachedAnswer(
            question_hash=q_hash,
            normalized_question=request.question.lower().strip(),
            answer=answer,
            embedding=query_embedding if query_embedding else [],
        )
        await self.answer_repo.save_answer(cached_answer)

        return AnswerResult(
            answer=answer,
            confidence=0.75,
            from_cache=False,
            question_hash=q_hash,
        )

    async def _generate_new_answer(self, request: AnswerRequest) -> str:
        prompt = f"""
[CONTEXT]
User Profile Summary: {request.profile_summary}

Job: {request.job_title} at {request.company}
Job Description (excerpt): {request.job_description[:500]}

[QUESTION]
{request.question}

[INSTRUCTION]
Write a professional, honest, and compelling answer to this application question.
- Keep it concise (2-5 sentences for most questions)
- For "why do you want to work here?" style questions, mention specific things about the company/role
- For cover letter fields, write 2-3 compelling paragraphs
- For salary fields, provide a reasonable range or specific number
- Be authentic and first-person

Answer:"""

        return await self.llm.generate(prompt, ANSWER_SYSTEM_PROMPT, temperature=0.7)

    async def update_feedback(self, question_hash: str, success: bool) -> None:
        await self.answer_repo.update_score(question_hash, success)
        logger.debug(f"Updated answer score for {question_hash}: {'success' if success else 'failure'}")
