from dataclasses import dataclass
from dataclasses import field

from at_ontology_parser.ontology.instances.vertex import Vertex


@dataclass(frozen=True, slots=True)
class GAQuestion:
    uid: str = field(repr=False)
    text: str
    difficulty: float
    bush: str | None

    answers: tuple[tuple[str, bool], ...]

    vertex_id: str
    parent_vertex_id: str | None = field(repr=False)
    root_vertex_id: str = field(repr=False)
    depth: int

    def _copy(self):
        return GAQuestion(
            uid=self.uid,
            text=self.text,
            difficulty=self.difficulty,
            bush=self.bush,
            answers=self.answers,
            vertex_id=self.vertex_id,
            parent_vertex_id=self.parent_vertex_id,
            root_vertex_id=self.root_vertex_id,
            depth=self.depth,
        )


@dataclass
class GAVariant:
    questions: list[GAQuestion]

    _fitness: float | None = None

    def invalidate(self):
        self._fitness = None

    def _copy(self):
        res = GAVariant([q._copy() for q in self.questions])
        res._fitness = self._fitness
        return res

    def has_question(self, question: GAQuestion) -> bool:
        return any(q.uid == question.uid for q in self.questions)


@dataclass
class GATest:
    variants: list[GAVariant]

    _fitness: float | None = None

    def invalidate(self):
        self._fitness = None


@dataclass(slots=True)
class CourseGraph:
    vertices: dict[str, Vertex]
    children: dict[str, list[str]]
    parent: dict[str, str]


@dataclass(slots=True)
class GAQuestionIndex:
    questions_by_vertex: dict[str, list[GAQuestion]]
    all_vertex_ids: list[str]
