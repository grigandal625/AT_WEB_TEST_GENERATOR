import random

from at_web_test_generator.apps.generator.dto import GAQuestion
from at_web_test_generator.apps.generator.dto import GAVariant
from at_web_test_generator.apps.generator.shaker import QuestionShaker


class GACrossover:
    @staticmethod
    def crossover(
        parent_a: GAVariant,
        parent_b: GAVariant,
        *,
        shaker: QuestionShaker,
        vertex_ids: list[str],
        max_repairs: int = 10,
    ) -> GAVariant:
        assert len(parent_a.questions) == len(parent_b.questions)

        size = len(parent_a.questions)
        child_questions: list[GAQuestion | None] = [None] * size

        used_bushes: set[str] = set()
        used_uids: set[str] = set()

        # --------- 1. primary crossover ---------

        for i in range(size):
            candidates = []

            if random.random() < 0.5:
                candidates = [parent_a.questions[i], parent_b.questions[i]]
            else:
                candidates = [parent_b.questions[i], parent_a.questions[i]]

            chosen = None
            for q in candidates:
                if (q.bush and q.bush not in used_bushes or not q.bush) and q.uid not in used_uids:
                    chosen = q
                    break

            if chosen:
                child_questions[i] = chosen
                if chosen.bush:
                    used_bushes.add(chosen.bush)
                used_uids.add(chosen.uid)

        # --------- 2. repair phase ---------

        for i in range(size):
            if child_questions[i] is not None:
                continue

            repaired = False

            for _ in range(max_repairs):
                v = random.choice(vertex_ids)
                q = shaker.get_question(v)

                while q.uid in [qn.uid for qn in child_questions if qn]:
                    v = random.choice(vertex_ids)
                    q = shaker.get_question(v)

                if (q.bush and q.bush not in used_bushes or not q.bush) and q.uid not in used_uids:
                    child_questions[i] = q
                    if q.bush:
                        used_bushes.add(q.bush)
                    used_uids.add(q.uid)
                    repaired = True
                    break

            if not repaired:
                # крайний случай — разрешаем повтор uid, но НЕ bush
                for _ in range(max_repairs):
                    v = random.choice(vertex_ids)
                    q = shaker.get_question(v)

                    while q.uid in [qn.uid for qn in child_questions if qn]:
                        v = random.choice(vertex_ids)
                        q = shaker.get_question(v)

                    if q.bush and q.bush not in used_bushes or not q.bush:
                        child_questions[i] = q
                        if q.bush:
                            used_bushes.add(q.bush)
                        used_uids.add(q.uid)
                        break

        # --------- 3. safety fallback ---------

        # если вдруг всё равно None (очень редкий случай)
        for i in range(size):
            if child_questions[i] is None:
                v = random.choice(vertex_ids)
                q = shaker.get_question(v)

                while q.uid in [qn.uid for qn in child_questions if qn]:
                    v = random.choice(vertex_ids)
                    q = shaker.get_question(v)

                child_questions[i] = q

        return GAVariant(questions=child_questions)
