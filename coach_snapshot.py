"""Recomendação 1×1 sobre um estado fornecido."""

import math


TOWER_POSITIONS = ("torre_esq", "torre_dir", "rei")


SNAPSHOT_TOWERS = {"esq": "torre_esq", "dir": "torre_dir", "rei": "rei"}


SNAPSHOT_LANES = {"esq": "torre_esq", "esquerda": "torre_esq", "dir": "torre_dir", "direita": "torre_dir"}


CARDS = {
    "Valquíria": (4, {"Enxame terrestre"}),
    "Goblins Lanceiros": (2, {"Balão"}),
    "Cavaleiro": (3, set()),
    "Arqueiras": (3, {"Balão"}),
    "Servos": (3, {"Gigante", "Balão"}),
    "Cabana de Goblins": (4, set()),
    "Jaula de Goblin": (4, {"Corredor", "Gigante", "Balão"}),
    "Bombardeiro": (2, {"Enxame terrestre"}),
    "Gigante": (5, set()),
    "Canhão": (3, {"Corredor", "Gigante"}),
    "Tesla": (4, {"Corredor", "Gigante", "Balão"}),
    "Mosqueteira": (4, {"Balão"}),
    "Caçador": (4, {"Gigante", "Balão"}),
    "Mini P.E.K.K.A": (4, {"Corredor", "Gigante"}),
    "Torre Inferno": (5, {"Gigante", "Balão"}),
    "Bola de Fogo": (4, {"Enxame"}),
    "Flechas": (3, {"Enxame"}),
    "O Tronco": (2, {"Enxame terrestre"}),
    "Corredor": (4, set()),
}


def known_number(value, maximum):
    if type(value) in (int, float) and 0 <= value <= maximum and value < math.inf:
        return value
    return None


def snapshot_health(snapshot):
    towers = snapshot.get("torres_aliadas")
    if isinstance(towers, dict):
        known = {}
        percentages = {}
        for key, position in SNAPSHOT_TOWERS.items():
            value = towers.get(key)
            if isinstance(value, dict):
                hp = known_number(value.get("hp"), math.inf)
                maximum = known_number(value.get("hp_max"), math.inf)
                if hp is not None and maximum is not None and hp > maximum:
                    hp = None
                if hp is not None and maximum:
                    percentages[position] = hp / maximum * 100
            elif isinstance(value, str) and value.strip().endswith("%"):
                try:
                    hp = known_number(float(value.strip()[:-1]), 100)
                except ValueError:
                    hp = None
                if hp is not None:
                    percentages[position] = hp
            else:
                hp = known_number(value, math.inf)
                if snapshot.get("unidade_hp") == "percentual":
                    hp = known_number(value, 100)
                    if hp is not None:
                        percentages[position] = hp
            if hp is not None:
                known[position] = hp
        # The supplied schema requires the two Princess Towers and omits allied King HP.
        return percentages, all(position in known for position in TOWER_POSITIONS[:2])
    legacy = snapshot.get("hp_aliado")
    legacy = legacy if isinstance(legacy, dict) else {}
    percentages = {position: known_number(legacy.get(position), 100) for position in TOWER_POSITIONS}
    return percentages, all(percentages.get(position) is not None for position in TOWER_POSITIONS[:2])


def snapshot_threats(snapshot):
    if "tropas_inimigas" not in snapshot:
        return snapshot.get("ameacas")
    troops = snapshot["tropas_inimigas"]
    if not isinstance(troops, (tuple, list)):
        return None
    threats = []
    for troop in troops:
        if isinstance(troop, str):
            threats.append({"tipo": troop})
        elif isinstance(troop, dict):
            tower = troop.get("torre")
            route = troop.get("rota")
            if isinstance(tower, str):
                tower = SNAPSHOT_TOWERS.get(tower, tower)
            if tower not in TOWER_POSITIONS and isinstance(route, str):
                tower = SNAPSHOT_LANES.get(route)
            threats.append({
                "tipo": troop.get("tipo", troop.get("carta", troop.get("nome"))),
                "torre": tower,
                "iminente": troop.get("iminente"),
                "custo_elixir": troop.get("custo_elixir"),
            })
        else:
            return None
    return threats


def recommend_snapshot(snapshot):
    """Return one recommendation from observed or explicitly supplied game state."""
    if not isinstance(snapshot, dict):
        snapshot = {}
    hand = snapshot.get("mao")
    hand = hand if isinstance(hand, (tuple, list)) else ()
    elixir = known_number(snapshot.get("elixir"), 10)
    health, allied_hp_known = snapshot_health(snapshot)
    missing = (
        (elixir is None)
        + (len(hand) != 4 or any(not isinstance(card, str) or card not in CARDS for card in hand))
        + (not allied_hp_known)
    )
    confidence = ("alta", "media", "baixa")[min(missing, 2)]

    def result(explanation, card=None, position=None, reason="segurar"):
        return {
            "acao": "jogar" if card else "segurar",
            "carta": card,
            "posicao": position,
            "motivo": reason,
            "confianca": confidence,
            "explicacao": explanation,
        }

    if elixir is None:
        return result("O elixir está desconhecido.")
    time_left = known_number(snapshot.get("tempo_restante_seg"), math.inf)
    if time_left == 0:
        return result("O relógio da partida chegou a zero.")
    playable = [card for card in hand if isinstance(card, str) and card in CARDS and CARDS[card][0] <= elixir]
    if not playable:
        return result("Nenhuma carta identificada da mão cabe no elixir disponível.")

    threats = snapshot_threats(snapshot)
    if not isinstance(threats, (tuple, list)) or any(not isinstance(item, dict) for item in threats):
        return result("A presença de ameaças na arena não foi confirmada.")
    if threats:
        def priority(item):
            tower = item.get("torre")
            hp_value = health.get(tower) if isinstance(tower, str) else None
            critical = hp_value is not None and 0 < hp_value < 30
            return critical, item.get("iminente") is True

        threat = max(threats, key=priority)
        name = threat.get("tipo")
        tower = threat.get("torre")
        central = {"Canhão", "Tesla", "Torre Inferno", "Jaula de Goblin"}
        candidates = [
            card for card in playable
            if (card in central or tower in TOWER_POSITIONS)
            and isinstance(name, str)
            and (name in CARDS[card][1] or (name == "Enxame terrestre" and "Enxame" in CARDS[card][1]))
        ]
        if not candidates:
            return result("A ameaça exige uma defesa jogável e uma posição confiável.")
        card = min(candidates, key=lambda name: CARDS[name][0])
        position = "centro" if card in central else tower
        if priority(threat)[0]:
            return result("Defenda a torre ameaçada com menos de 30% de vida.", card, position, "defesa")
        enemy_cost = known_number(threat.get("custo_elixir"), 10)
        if enemy_cost is not None and CARDS[card][0] < enemy_cost:
            return result("A defesa adequada custa menos elixir que a carta inimiga.", card, position, "trade")
        return result("Use a resposta disponível de menor custo para defender.", card, position, "defesa")

    if elixir < 4:
        return result("Guarde elixir para a próxima defesa.")
    counter = snapshot.get("contra_ataque")
    if isinstance(counter, dict) and counter.get("rival_sem_resposta") is True:
        lane = counter.get("rota")
        if lane in ("esquerda", "direita") and "Gigante" in playable and elixir >= 8:
            position = "ponte_esq" if lane == "esquerda" else "ponte_dir"
            if counter.get("tropa_aliada_sobreviveu") is True:
                return result("Coloque o Gigante na frente da tropa sobrevivente na mesma rota.", "Gigante", position, "contra_ataque")
            return result("Pressione a rota enquanto a resposta adversária está fora da mão.", "Gigante", position, "pressao")
    if elixir == 10:
        cycle_cards = [card for card in playable if card in ("Bombardeiro", "Arqueiras", "Cavaleiro", "Mosqueteira")]
        if cycle_cards and (time_left is None or time_left > 8):
            card = min(cycle_cards, key=lambda name: CARDS[name][0])
            next_card = snapshot.get("proxima_carta")
            if isinstance(next_card, str) and next_card in CARDS and CARDS[next_card][1]:
                return result("Cicle para trazer uma opção defensiva para a mão.", card, "atras_rei", "ciclo")
            return result("Renove a mão antes de desperdiçar elixir.", card, "atras_rei", "ciclo")
    return result("Preserve as opções de defesa até surgir uma oportunidade clara.")
