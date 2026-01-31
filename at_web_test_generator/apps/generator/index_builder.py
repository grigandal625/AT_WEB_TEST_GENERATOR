from collections import defaultdict

from at_ontology_parser.ontology.instances.vertex import Vertex

from at_web_test_generator.apps.generator.dto import CourseGraph
from at_web_test_generator.apps.generator.dto import GAQuestion
from at_web_test_generator.apps.generator.dto import GAQuestionIndex
from at_web_test_generator.apps.generator.service import GeneratorService


class GAQuestionIndexBuilder:
    QUESTIONS_PROPERTY_ALIAS = "questions"

    @staticmethod
    def build(graph: CourseGraph) -> GAQuestionIndex:
        root, depth = GeneratorService.compute_root_and_depth(graph)

        questions_by_vertex: dict[str, list[GAQuestion]] = defaultdict(list)

        for vertex_id, vertex in graph.vertices.items():
            raw_questions = GAQuestionIndexBuilder._extract_raw_questions(vertex)

            if not raw_questions:
                continue

            for q in raw_questions:
                ga_question = GAQuestionIndexBuilder._build_question(
                    q=q,
                    vertex_id=vertex_id,
                    graph=graph,
                    root=root,
                    depth=depth,
                )
                if ga_question:
                    questions_by_vertex[vertex_id].append(ga_question)

        valid_vertex_ids = [vid for vid, qs in questions_by_vertex.items() if qs]  # только с вопросами

        return GAQuestionIndex(
            questions_by_vertex=dict(questions_by_vertex),
            all_vertex_ids=valid_vertex_ids,
        )

    # ---------------- private ----------------

    @staticmethod
    def _extract_raw_questions(vertex: Vertex) -> list[dict]:
        """
        Извлекает список dict-вопросов из properties вершины
        """
        if not vertex.properties:
            return []

        result = []
        for prop in vertex.properties:
            if prop.definition.alias == GAQuestionIndexBuilder.QUESTIONS_PROPERTY_ALIAS:
                value = prop.value
                result.append(value)
        return result

    @staticmethod
    def _build_question(
        *,
        q: dict,
        vertex_id: str,
        graph: CourseGraph,
        root: dict[str, str],
        depth: dict[str, int],
    ) -> GAQuestion | None:
        """
        Строит GAQuestion или возвращает None, если вопрос некорректен
        """

        # обязательные поля
        if "question" not in q:
            return None

        answers = q.get("answers")
        if not answers or not isinstance(answers, list):
            return None

        normalized_answers = GeneratorService.normalize_answers(answers)
        if not normalized_answers:
            return None

        uid = GeneratorService.make_question_uid(q, vertex_id)

        return GAQuestion(
            uid=uid,
            text=q.get("question"),
            difficulty=float(q.get("difficulty", 0)),
            bush=str(q.get("bush")) if q.get("bush") else None,
            answers=tuple((a["answer"], a["correct"]) for a in normalized_answers),
            vertex_id=vertex_id,
            parent_vertex_id=graph.parent.get(vertex_id),
            root_vertex_id=root[vertex_id],
            depth=depth[vertex_id],
        )
