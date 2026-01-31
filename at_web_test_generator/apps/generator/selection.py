import random

from at_web_test_generator.apps.generator.dto import GAVariant
from at_web_test_generator.apps.generator.fitness_evaluator import FitnessEvaluator


class GASelector:
    def __init__(
        self,
        fitness: FitnessEvaluator,
        *,
        coverage_weight: float = 2.0,
        elite_fraction: float = 0.7,
        tournament_k: int = 3,
    ):
        self.fitness = fitness
        self.coverage_weight = coverage_weight
        self.elite_fraction = elite_fraction
        self.tournament_k = tournament_k

    def _select_elite(self, population: list[GAVariant], n):
        return sorted(
            population,
            key=self.fitness.evaluate_variant,
            reverse=True,
        )[:n]

    def _tournament(self, population: list[GAVariant], selected_vertex_ids: list[str]):
        contenders = random.sample(population, self.tournament_k)

        best = None
        best_score = -1e9

        for v in contenders:
            base = self.fitness.evaluate_variant(v)

            variant_vertices = {q.vertex_id for q in v.questions}
            gain = len(variant_vertices - selected_vertex_ids)

            score = base + self.coverage_weight * gain

            if score > best_score:
                best = v
                best_score = score

        return best

    def select(
        self,
        population: list[GAVariant],
        *,
        target_size: int,
    ) -> list[GAVariant]:
        elite_size = max(2, int(target_size * self.elite_fraction))
        selected = self._select_elite(population, elite_size)

        covered_vertices = {q.vertex_id for v in selected for q in v.questions}

        while len(selected) < elite_size:
            v = self._tournament(population, covered_vertices)

            selected.append(v)

            covered_vertices.update(q.vertex_id for q in v.questions)

        return selected
