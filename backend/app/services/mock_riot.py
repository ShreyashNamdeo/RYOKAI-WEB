import random
import hashlib
from app.services.riot_base import RiotClient
from app.constants import VALORANT_AGENTS, VALORANT_MAPS, CALLOUTS, ARCHETYPES

class MockRiotClient(RiotClient):
    def get_profile(self, riot_id: str) -> dict:
        seed = int(hashlib.sha256(f"profile-{riot_id}".encode()).hexdigest(), 16) % (2**32)
        rng = random.Random(seed)

        aggression = round(rng.uniform(0.1, 0.9), 2)
        trade_discipline = round(rng.uniform(0.1, 0.9), 2)
        economy_discipline = round(rng.uniform(0.1, 0.9), 2)
        adaptation_rate = round(rng.uniform(0.1, 0.9), 2)
        clutch_composure = round(rng.uniform(0.1, 0.9), 2)
        utility_usage = round(rng.uniform(0.1, 0.9), 2)
        tempo = round(rng.uniform(0.1, 0.9), 2)

        scores = {
            "Over-committer": aggression * 1.5 + (1.0 - trade_discipline) * 1.5 + tempo,
            "Patient anchor": (1.0 - aggression) * 1.5 + trade_discipline * 1.2 + clutch_composure,
            "Chaotic entry": aggression * 1.3 + tempo * 1.5 + (1.0 - utility_usage) * 0.8,
            "Adaptive lurker": adaptation_rate * 1.5 + clutch_composure * 1.2 + utility_usage,
            "Cautious saver": economy_discipline * 1.8 + (1.0 - aggression) * 1.2 + (1.0 - tempo)
        }
        archetype = max(scores, key=scores.get)

        return {
            "riot_id": riot_id,
            "aggression": aggression,
            "trade_discipline": trade_discipline,
            "economy_discipline": economy_discipline,
            "adaptation_rate": adaptation_rate,
            "clutch_composure": clutch_composure,
            "utility_usage": utility_usage,
            "tempo": tempo,
            "archetype": archetype
        }

    def get_account(self, riot_id: str) -> dict:
        return {
            "puuid": f"mock-puuid-{riot_id}",
            "gameName": riot_id.split("#")[0],
            "tagLine": riot_id.split("#")[1] if "#" in riot_id else "0000"
        }

    def get_match_ids(self, puuid: str, n: int = 25) -> list:
        return [f"mock-match-{puuid}-{i}" for i in range(n)]

    def get_match(self, match_id: str) -> dict:
        seed = int(hashlib.sha256(match_id.encode()).hexdigest(), 16) % (2**32)
        rng = random.Random(seed)

        # Extract riot_id from match_id if available
        riot_id = "Default#0000"
        if "mock-puuid-" in match_id:
            try:
                part = match_id.split("mock-puuid-")[1]
                riot_id = part.rsplit("-", 1)[0]
            except Exception:
                pass

        profile = self.get_profile(riot_id)

        # Agent selection influenced by profile
        if profile["aggression"] > 0.6:
            preferred_agents = ["Jett", "Reyna", "Raze", "Phoenix", "Iso", "Neon", "Yoru"]
        elif profile["economy_discipline"] > 0.6 or profile["trade_discipline"] > 0.6:
            preferred_agents = ["Cypher", "Killjoy", "Viper", "Omen", "Brimstone", "Sova"]
        else:
            preferred_agents = VALORANT_AGENTS

        agent = rng.choice(preferred_agents) if preferred_agents else rng.choice(VALORANT_AGENTS)
        match_map = rng.choice(VALORANT_MAPS)

        # Match timestamps spread over ~3 weeks (21 days)
        match_idx = 0
        try:
            match_idx = int(match_id.split("-")[-1])
        except Exception:
            match_idx = rng.randint(0, 24)

        base_ts = 1704067200 + int(match_idx * (21 * 86400 / 25)) + rng.randint(0, 7200)
        duration = rng.randint(1800, 2600)

        # Generate rounds
        rounds = []
        num_rounds = rng.randint(16, 24)
        player_team_wins = 0
        enemy_team_wins = 0

        # Match-wide player tracking
        total_kills = 0
        total_deaths = 0
        total_assists = 0
        total_headshots = 0
        total_damage = 0

        for round_idx in range(1, num_rounds + 1):
            score_before = {"player_team": player_team_wins, "enemy_team": enemy_team_wins}
            side = "attack" if round_idx <= 12 else "defense"
            site = rng.choice(["A", "B", "Mid"])

            # Economy
            econ_spend_chance = profile["economy_discipline"]
            credits_spent = rng.randint(800, 4500)
            buy_type = "full" if credits_spent > 3900 else ("force" if credits_spent > 2200 else "eco")
            if econ_spend_chance < 0.35 and rng.random() < 0.4:
                # Poor buy discipline
                buy_type = "force"
                credits_spent = 1800
            elif econ_spend_chance > 0.65 and rng.random() < 0.3:
                buy_type = "eco"
                credits_spent = 800

            loadout_tier = "full" if buy_type == "full" else ("light" if buy_type == "force" else "eco")

            # Events
            kills = []
            damage_events = []

            # First contact
            first_contact_time = int(rng.uniform(5000, 35000) * (1.1 - profile["tempo"] * 0.4))
            repeek = rng.random() < (profile["aggression"] * 0.8 + (1.0 - profile["trade_discipline"]) * 0.2)
            position = rng.choice(CALLOUTS)

            # Player performance in this round based on profile
            round_won = rng.random() < (0.45 + (profile["trade_discipline"] + profile["clutch_composure"]) * 0.1)
            if round_won:
                player_team_wins += 1
            else:
                enemy_team_wins += 1

            # Kills generation
            kill_prob = profile["aggression"] * 0.6 + profile["trade_discipline"] * 0.3
            got_kill = rng.random() < kill_prob
            player_died = rng.random() < (profile["aggression"] * 0.5 + (1.0 - profile["trade_discipline"]) * 0.4)

            headshot_chance = 0.15 + profile["trade_discipline"] * 0.25 + profile["clutch_composure"] * 0.1

            if got_kill:
                total_kills += 1
                is_hs = rng.random() < headshot_chance
                if is_hs: total_headshots += 1
                k_time = first_contact_time + rng.randint(0, 3000)
                kills.append({
                    "time_ms": k_time,
                    "killer": "player",
                    "victim": "enemy",
                    "weapon": "Vandal" if buy_type == "full" else "Spectre",
                    "headshot": is_hs,
                    "trade": False,
                    "location": position,
                    "distance_to_nearest_ally_m": round(rng.uniform(4.0, 25.0), 1),
                    "killer_hp": rng.randint(40, 100),
                    "victim_hp": 0
                })
                damage_amount = 160 if is_hs else 140
                total_damage += damage_amount
                damage_events.append({"time_ms": k_time, "amount": damage_amount})

            if player_died:
                total_deaths += 1
                d_time = (first_contact_time + rng.randint(2000, 5000)) if got_kill else first_contact_time
                kills.append({
                    "time_ms": d_time,
                    "killer": "enemy",
                    "victim": "player",
                    "weapon": "Phantom",
                    "headshot": rng.random() < 0.25,
                    "trade": got_kill and (d_time - first_contact_time < 3000),
                    "location": position,
                    "distance_to_nearest_ally_m": round(rng.uniform(3.0, 30.0), 1),
                    "killer_hp": rng.randint(20, 100),
                    "victim_hp": 0
                })

            if not got_kill and rng.random() < 0.25:
                total_assists += 1
                dmg = rng.randint(40, 90)
                total_damage += dmg
                damage_events.append({"time_ms": first_contact_time, "amount": dmg})

            # Utility & Clutch
            util_used = int(rng.uniform(1, 4) * profile["utility_usage"])
            util_available = max(0, 4 - util_used)

            clutch = None
            if rng.random() < 0.15:
                clutch_won = rng.random() < (profile["clutch_composure"] * 0.7)
                clutch = {"clutch_type": "1v2", "won": clutch_won}

            rounds.append({
                "round_no": round_idx,
                "side": side,
                "site": site,
                "score_before": score_before,
                "economy": {
                    "player": {
                        "credits_spent": credits_spent,
                        "credits_remaining": rng.randint(200, 3000),
                        "buy_type": buy_type,
                        "loadout_tier": loadout_tier
                    }
                },
                "events": {
                    "kills": kills,
                    "damage_events": damage_events,
                    "plants": [{"time_ms": rng.randint(45000, 60000), "site": site}] if rng.random() < 0.5 else [],
                    "defuses": [{"time_ms": rng.randint(65000, 80000), "site": site}] if rng.random() < 0.3 else []
                },
                "subject_player": {
                    "utility_used": util_used,
                    "utility_available": util_available,
                    "first_contact_time_ms": first_contact_time,
                    "repeek_after_contact": repeek,
                    "position": position,
                    "allies_alive": rng.randint(1, 4),
                    "enemies_alive": rng.randint(1, 4)
                },
                "winner": "player_team" if round_won else "enemy_team",
                "clutch": clutch
            })

        result = "victory" if player_team_wins >= enemy_team_wins else "defeat"
        score_str = f"{player_team_wins}-{enemy_team_wins}"

        # ACS score calculation based on profile & performance
        acs = int(round((total_damage / max(num_rounds, 1)) + (total_kills * 12) + (profile["aggression"] * 30)))
        hs_percent = int(round((total_headshots / max(total_kills, 1)) * 100))

        return {
            "match_id": match_id,
            "map": match_map,
            "agent": agent,
            "mode": "Competitive",
            "score": score_str,
            "result": result,
            "duration": duration,
            "started_at": base_ts,
            "rounds": rounds,
            "player_stats": {
                "kills": total_kills,
                "deaths": total_deaths,
                "assists": total_assists,
                "acs": acs,
                "hs_percent": hs_percent,
                "total_damage": total_damage
            }
        }

def get_riot_client() -> RiotClient:
    from app.config import settings
    if settings.RIOT_MODE == "live":
        from app.services.riot_live import LiveRiotClient
        return LiveRiotClient()
    return MockRiotClient()
