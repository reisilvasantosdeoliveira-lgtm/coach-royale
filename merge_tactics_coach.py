"""Read-only Merge Tactics shop preview for the 540 × 960 MuMu layout."""

from pathlib import Path
from time import time_ns

import cv2
import numpy as np


SLOT_X = (123, 215, 307)


def phase_signature(image):
    b, g, r = cv2.split(image[130:151, 10:120])
    return cv2.inRange(r, 170, 255) & cv2.inRange(g, 88, 227) & cv2.inRange(b, 32, 170)


def portrait(image, x):
    return cv2.cvtColor(image[855:900, x + 20:x + 65], cv2.COLOR_BGR2GRAY)


def badge(image, x):
    return cv2.cvtColor(image[836:859, x:x + 22], cv2.COLOR_BGR2GRAY)


def budget_digit(image):
    return cv2.cvtColor(image[895:921, 423:449], cv2.COLOR_BGR2GRAY)


def merge_arrow(image, x):
    b, g, r = cv2.split(image[827:859, x + 61:x + 88])
    return int(np.count_nonzero((g > 150) & (g.astype(int) - r > 48) & (g.astype(int) - b > 55))) >= 45


def visible_shop_badge(crop):
    b, g, r = cv2.split(crop[:24, :24].astype(np.int16))
    return np.count_nonzero((r > 80) & (r - g > 14) & (g - b > 10)) >= 75


def match(candidate, references, threshold, margin):
    scores = sorted((
        (float(cv2.matchTemplate(candidate, pattern, cv2.TM_CCOEFF_NORMED)[0, 0]), label)
        for label, pattern in references.items()
    ), reverse=True)
    if not scores or scores[0][0] < threshold:
        return None
    if len(scores) > 1 and scores[0][0] - scores[1][0] < margin:
        return None
    return scores[0][1]


def choose(offers, budget):
    if budget is None:
        return None
    return min((offer for offer in offers if offer[2] and offer[1] <= budget),
               key=lambda offer: offer[1], default=None)


class ShopSamples:
    per_match = 12
    total_limit = 120

    def __init__(self, directory):
        self.directory = directory
        self.total = None
        self.session = None
        self.samples = []

    def save(self, session, candidates):
        if session is None or not candidates:
            return []
        if self.total is None:
            self.total = sum(1 for _ in self.directory.glob("*.png"))
        if self.session != session:
            self.session, self.samples = session, []
        written = []
        for slot, reason, crop in candidates:
            if len(self.samples) >= self.per_match or self.total >= self.total_limit:
                break
            if not visible_shop_badge(crop):
                continue
            image = cv2.cvtColor(crop[20:66, 20:65], cv2.COLOR_BGR2GRAY)
            signature = cv2.resize(image, (16, 16), interpolation=cv2.INTER_AREA)
            if any(cv2.matchTemplate(signature, old, cv2.TM_CCOEFF_NORMED)[0, 0] >= 0.93
                   for old in self.samples):
                continue
            ok, png = cv2.imencode(".png", crop)
            if not ok:
                continue
            self.directory.mkdir(parents=True, exist_ok=True)
            filename = f"{session}-{time_ns()}-oferta{slot}.png"
            with (self.directory / filename).open("xb") as output:
                output.write(png.tobytes())
            self.samples.append(signature)
            self.total += 1
            written.append({"arquivo": filename, "oferta": slot, "motivo": reason})
        return written


class MergeAdvisor:
    def __init__(self, template_path=None):
        path = template_path or Path(__file__).with_name("coach-merge-referencias.npz")
        with np.load(path, allow_pickle=False) as templates:
            def group(prefix):
                return {key.removeprefix(prefix): templates[key] for key in templates if key.startswith(prefix)}

            self.phases = group("phase:")
            self.cards = group("card:")
            self.costs = group("cost:")
            self.budgets = group("budget:")

    def read(self, frame, unknown=None):
        try:
            image = cv2.imdecode(np.frombuffer(frame, np.uint8), cv2.IMREAD_COLOR)
        except cv2.error:
            return None
        if image is None or image.shape[:2] != (960, 540):
            return None
        phase = match(phase_signature(image), self.phases, 0.74, 0.12)
        if phase is None:
            return None
        if phase != "loja":
            return phase, (), None, None
        amount = match(budget_digit(image), self.budgets, 0.86, 0.07)
        budget = None if amount is None else int(amount)
        offers = []
        for index, x in enumerate(SLOT_X):
            card = match(portrait(image, x), self.cards, 0.84, 0.09)
            costs = {key.split(":")[1]: pattern for key, pattern in self.costs.items()
                     if key.startswith(f"{index}:")}
            cost = match(badge(image, x), costs, 0.87, 0.07)
            if card is not None and cost is not None:
                offers.append((card, int(cost), merge_arrow(image, x)))
            elif unknown is not None and portrait(image, x).std() >= 14:
                reason = "retrato e custo incertos" if card is None and cost is None else (
                    "retrato não reconhecido" if card is None else "custo não lido"
                )
                unknown.append((index + 1, reason, image[835:936, x:x + 88].copy()))
        return phase, tuple(offers), budget, choose(offers, budget)
