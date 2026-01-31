import hashlib
import json
import random

from at_ontology_parser.ontology.handler import Ontology
from at_ontology_parser.ontology.instances.vertex import Vertex

from at_web_test_generator.apps.generator.dto import CourseGraph
from at_web_test_generator.apps.generator.dto import GAQuestion
from at_web_test_generator.apps.generator.dto import GATest
from at_web_test_generator.apps.generator.dto import GAVariant
from at_web_test_generator.apps.generator.shaker import QuestionShaker


class GeneratorService:
    @staticmethod
    def extract_cource_elements(ontology: Ontology, fragment: list[str] = None) -> list[Vertex]:
        result = []
        required_type = "CourceDiscipline.vertex_types.CourseElement"
        for vertex in ontology.vertices.values():
            assert vertex.type.fulfilled, "не финализированная ссылка на тип"

            if required_type in vertex.type.value.derivation_path and (not fragment or vertex._uuid in fragment):
                result.append(vertex)
        return result

    @staticmethod
    def build_course_graph(
        ontology: Ontology,
        fragment: set[str] | None = None,
    ) -> CourseGraph:
        required_relation_type = "CourceDiscipline.relationship_types.Hierarchy"

        vertices = GeneratorService.extract_cource_elements(ontology, fragment)

        children: dict[str, list[str]] = {}
        parent: dict[str, str] = {}

        hierarchy_rels = [r for r in ontology.relationships.values() if r.type.alias == required_relation_type]

        for rel in hierarchy_rels:
            assert rel.source.fulfilled, "не финализированная ссылка на родительскую вершину"
            assert rel.target.fulfilled, "не финализированная ссылка на дочернюю вершину"

            if fragment and rel.source.value._uuid not in fragment and rel.target.value._uuid not in fragment:
                continue

            src = rel.source.value
            tgt = rel.target.value

            if src._uuid not in children:
                children[src._uuid] = []

            children[src._uuid].append(tgt._uuid)
            parent[tgt._uuid] = src._uuid

        return CourseGraph(
            vertices={vertex._uuid: vertex for vertex in vertices},
            children=children,
            parent=parent,
        )

    @staticmethod
    def compute_root_and_depth(
        graph: CourseGraph,
    ) -> tuple[dict[str, str], dict[str, int]]:
        root: dict[str, str] = {}
        depth: dict[str, int] = {}

        def dfs(v: str, d: int, r: str):
            depth[v] = d
            root[v] = r
            for c in graph.children.get(v, []):
                dfs(c, d + 1, r)

        for v in graph.vertices:
            if v not in graph.parent:
                dfs(v, 0, v)

        return root, depth

    @staticmethod
    def normalize_answers(answers: list[dict]) -> list[dict]:
        return sorted(
            (
                {
                    "answer": a.get("answer"),
                    "correct": bool(a.get("correct")),
                }
                for a in answers or []
            ),
            key=lambda x: (x["answer"], x["correct"]),
        )

    def make_question_uid(q: dict, vertex_id: str) -> str:
        payload = {
            "vertex": vertex_id,
            "question": q.get("question"),
            "difficulty": q.get("difficulty"),
            "bush": q.get("bush"),
            "answers": GeneratorService.normalize_answers(q.get("answers", [])),
        }

        raw = json.dumps(
            payload,
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def bush_penalty(test: GATest) -> float:
        penalty = 0.0
        for variant in test.variants:
            bushes = [q.bush for q in variant.questions]
            penalty += len(bushes) - len(set(bushes))
        return penalty

    @staticmethod
    def generate_variant(
        shaker: QuestionShaker,
        vertex_ids: list[str],
        questions_per_variant: int,
        used_questions: list[GAQuestion],
    ) -> GAVariant:
        questions = []
        used_bushes = set()

        attempts = 0
        max_attempts = questions_per_variant * 20

        while len(questions) < questions_per_variant and attempts < max_attempts:
            attempts += 1

            v = random.choice(vertex_ids)
            q = shaker.get_question(v)

            while q.uid in [question.uid for question in questions] and q.uid in [qn.uid for qn in used_questions]:
                v = random.choice(vertex_ids)
                q = shaker.get_question(v)

            if q.bush and q.bush in used_bushes:
                continue

            questions.append(q)
            if q.bush:
                used_bushes.add(q.bush)

        if len(questions) < questions_per_variant:
            raise RuntimeError(
                "Not enough valid questions to build variant " "(check ontology fragment or constraints)"
            )

        return GAVariant(questions)

    @staticmethod
    def mutate_variant(
        variant: GAVariant,
        shaker: QuestionShaker,
        vertex_ids: list[str],
        chance: float,
        used_questions: list[GAQuestion],
    ):
        used_bushes = {q.bush for q in variant.questions}

        for i, old_q in enumerate(variant.questions):
            if random.random() > chance:
                continue

            for _ in range(10):  # ограничение попыток
                v = random.choice(vertex_ids)
                new_q = shaker.get_question(v)

                while variant.has_question(new_q) and new_q.uid in [qn.uid for qn in used_questions]:
                    v = random.choice(vertex_ids)
                    new_q = shaker.get_question(v)

                if new_q.bush and (new_q.bush not in used_bushes or new_q.bush == old_q.bush) or not new_q.bush:
                    if old_q.bush and old_q.bush in used_bushes:
                        used_bushes.remove(old_q.bush)
                    if new_q.bush:
                        used_bushes.add(new_q.bush)
                    variant.questions[i] = new_q
                    break

    @staticmethod
    def strong_mutation_variant(
        variant: GAVariant,
        shaker: QuestionShaker,
        vertex_ids: list[str],
        used_questions: list[GAQuestion],
    ):
        seen = {}
        for i, q in enumerate(variant.questions):
            if q.bush and q.bush not in seen:
                seen[q.bush] = i
                continue

            # конфликт — заменяем
            for _ in range(20):
                v = random.choice(vertex_ids)
                new_q = shaker.get_question(v)

                while variant.has_question(new_q) and new_q.uid in [qn.uid for qn in used_questions]:
                    v = random.choice(vertex_ids)
                    new_q = shaker.get_question(v)

                if new_q.bush and new_q.bush not in seen or not new_q.bush:
                    variant.questions[i] = new_q
                    if new_q.bush:
                        seen[new_q.bush] = i
                    break
