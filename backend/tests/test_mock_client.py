import pytest
from app.services.mock_riot import MockRiotClient

def test_mock_client_account_deterministic():
    client = MockRiotClient()
    acc1 = client.get_account("Lucifero#IND1")
    acc2 = client.get_account("Lucifero#IND1")
    assert acc1["puuid"] == acc2["puuid"]

    acc3 = client.get_account("Other#123")
    assert acc1["puuid"] != acc3["puuid"]

def test_mock_client_matches_different_and_identical():
    client = MockRiotClient()

    # Two different riot_ids give different matches
    acc_a = client.get_account("PlayerAlpha#NA1")
    acc_b = client.get_account("PlayerBeta#EUW")
    
    mids_a = client.get_match_ids(acc_a["puuid"], 5)
    mids_b = client.get_match_ids(acc_b["puuid"], 5)
    matches_a = [client.get_match(mid) for mid in mids_a]
    matches_b = [client.get_match(mid) for mid in mids_b]
    
    assert mids_a != mids_b
    assert matches_a != matches_b

    # The same riot_id gives identical matches
    acc_a_again = client.get_account("PlayerAlpha#NA1")
    mids_a_again = client.get_match_ids(acc_a_again["puuid"], 5)
    matches_a_again = [client.get_match(mid) for mid in mids_a_again]

    assert mids_a == mids_a_again
    assert matches_a == matches_a_again
