import random

from at_web_test_generator.apps.generator.dto import GAQuestion
from at_web_test_generator.apps.generator.dto import GAQuestionIndex


class QuestionShaker:
    def __init__(self, index: GAQuestionIndex):
        self.questions_by_vertex = index.questions_by_vertex
        self.all_vertex_ids = index.all_vertex_ids

    def get_question(self, vertex_id: str) -> GAQuestion:
        questions = self.questions_by_vertex.get(vertex_id)
        if not questions:
            raise ValueError(f"No questions in vertex {vertex_id}")
        return random.choice(questions)

    def get_question_excluding_bushes(
        self,
        vertex_id: str,
        excluded: set[str],
    ) -> GAQuestion | None:
        qs = [q for q in self.questions_by_vertex.get(vertex_id, []) if q.bush not in excluded]
        return random.choice(qs) if qs else None
