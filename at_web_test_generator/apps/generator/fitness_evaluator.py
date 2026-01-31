import math
from collections import Counter

from at_web_test_generator.apps.generator.dto import GATest
from at_web_test_generator.apps.generator.dto import GAVariant


class FitnessEvaluator:
    def __init__(
        self,
        *,
        all_vertex_ids: list[str],
        target_difficulty: float | None = None,
        w_difficulty: float = 1.0,
        w_depth: float = 0.5,
        w_coverage: float = 1.5,
        w_diversity: float = 0.5,
        w_bush_penalty: float = 10.0,
    ):
        self.all_vertex_ids = all_vertex_ids
        self.target_difficulty = target_difficulty

        self.w_difficulty = w_difficulty
        self.w_depth = w_depth
        self.w_coverage = w_coverage
        self.w_diversity = w_diversity
        self.w_bush_penalty = w_bush_penalty

    # ---------------- public ----------------

    def evaluate_variant(self, variant: GAVariant) -> float:
        if variant._fitness is not None:
            return variant._fitness

        score = 0.0

        score += self.w_difficulty * self._difficulty_score(variant)
        score += self.w_depth * self._depth_score(variant)
        score += self.w_coverage * self._coverage_score(variant)
        score += self.w_diversity * self._diversity_score(variant)
        score -= self.w_bush_penalty * self._bush_penalty(variant)

        variant._fitness = score
        return score

    def evaluate_test(self, test: GATest) -> float:
        if test._fitness is not None:
            return test._fitness

        score = sum(self.evaluate_variant(v) for v in test.variants)
        test._fitness = score
        return score

    # ---------------- metrics ----------------

    def _difficulty_score(self, variant: GAVariant) -> float:
        if not variant.questions:
            return 0.0

        avg = sum(q.difficulty for q in variant.questions) / len(variant.questions)

        if self.target_difficulty is None:
            return avg

        # чем ближе к target — тем лучше
        return 1.0 - abs(avg - self.target_difficulty)

    def _depth_score(self, variant: GAVariant) -> float:
        if not variant.questions:
            return 0.0

        return sum(q.depth for q in variant.questions) / len(variant.questions)

    def _coverage_score(self, variant: GAVariant) -> float:
        counts = Counter(q.vertex_id for q in variant.questions)
        total = sum(counts.values())

        if total == 0:
            return 0.0

        probs = [c / total for c in counts.values()]
        entropy = -sum(p * math.log(p) for p in probs)

        max_entropy = math.log(min(len(self.all_vertex_ids), total))

        return entropy / max_entropy if max_entropy > 0 else 0.0

    def _diversity_score(self, variant: GAVariant) -> float:
        uids = [q.uid for q in variant.questions]
        return len(set(uids)) / len(uids) if uids else 0.0

    def _bush_penalty(self, variant: GAVariant) -> float:
        bushes = [q.bush for q in variant.questions if q.bush]
        return len(bushes) - len(set(bushes))
