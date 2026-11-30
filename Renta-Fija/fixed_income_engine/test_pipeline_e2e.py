import sys
import os
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.universe import get_complete_bond_universe
from core.credit import CreditEngine
from core.sensitivities import BondRiskEngine
from core.curves import NelsonSiegelSvensson

print("[1] Testing raw universe...")
df_raw = get_complete_bond_universe()
print(f"Loaded {len(df_raw)} bonds.")
assert "isin" in df_raw.columns, "Column 'isin' missing in raw universe!"
assert (df_raw["isin"].str.len() == 12).all(), "Some ISINs do not have 12 chars!"

print("[2] Testing app enrichment logic...")
import app

data_bundle = app.load_and_enrich_universe()
df_u = data_bundle["df"]
print(f"Enriched {len(df_u)} bonds.")
assert "isin" in df_u.columns, "Column 'isin' missing in enriched universe!"
assert (df_u["isin"].str.len() == 12).all(), "Enriched ISIN length != 12"

print("[3] Testing format_bond_label on all 228 bonds...")
for b_id in df_u["id"]:
    label = app.format_bond_label(b_id)
    assert "ISIN:" in label, f"Label for {b_id} missing ISIN: {label}"
    assert len(label) > 10

print("[4] Testing resolve_command_to_bond...")
for _, r in df_u.head(20).iterrows():
    found = app.resolve_command_to_bond(r["isin"])
    assert found == r["id"], f"Could not resolve ISIN {r['isin']} to {r['id']}"

print("[5] Testing simulation scenarios on all bonds...")
for _, bond in df_u.iterrows():
    # Test simulate_investment_scenario
    for shift in [-100, 0, 100]:
        res = CreditEngine.simulate_investment_scenario(
            investment_amount=10000.0,
            clean_price=float(bond["clean_price"]),
            coupon_rate=float(bond["coupon_rate"]),
            mod_dur=float(bond["mod_duration"]),
            conv=float(bond["convexity"]),
            rolldown_pct=float(bond["rolldown_1y_pct"]),
            delta_yield_pct=float(shift) / 100.0,
            horizon_years=1.0,
            reinvestment_yield=float(bond["ytm_pct"]) / 100.0,
            delta_spread_bps=0.0,
        )
        assert res["investment_amount"] == 10000.0
        assert "irpf_tax_eur" in res

    # Test 2D stress matrix
    stress = CreditEngine.calculate_2d_stress_matrix(
        investment_amount=10000.0,
        clean_price=float(bond["clean_price"]),
        coupon_rate=float(bond["coupon_rate"]),
        mod_dur=float(bond["mod_duration"]),
        conv=float(bond["convexity"]),
        rolldown_pct=float(bond["rolldown_1y_pct"]),
        horizon_years=1.0,
    )
    assert len(stress) > 0

print("[6] Testing Portfolio Analytics & Quantitative Optimizer (Portfolio Builder)...")
sample_bonds = [df_u[df_u["id"] == b_id].iloc[0] for b_id in ["SOV-ESP-1Y", "SOV-ESP-3Y", "SOV-ESP-5Y", "CORP-SAN-2029", "SOV-ESP-10Y"]]
for strat in ["equal", "max_sharpe", "barbell", "target_duration"]:
    opt_positions = CreditEngine.optimize_portfolio_weights(sample_bonds, total_capital=100000.0, strategy=strat, target_duration=4.0)
    assert len(opt_positions) == len(sample_bonds)
    p_out = CreditEngine.calculate_portfolio_analytics(opt_positions, total_capital=100000.0)
    assert p_out["weighted_ytm_pct"] > 0.0
    assert p_out["weighted_mod_duration"] > 0.0
    assert p_out["annual_coupon_eur"] > 0.0
    assert p_out["portfolio_dv01_eur"] > 0.0
    assert p_out["portfolio_breakeven_bps"] > 0.0
    assert len(p_out["cf_ladder"]) > 0
    assert len(p_out["stress_scenarios"]) == 9
    print(f"  Strategy '{strat}': YTM={p_out['weighted_ytm_pct']}%, Dur={p_out['weighted_mod_duration']}a, DV01={p_out['portfolio_dv01_eur']}€/pb, Cupones={p_out['annual_coupon_eur']}€/año")

print("[7] Testing UI string formatting & metrics on all 228 bonds...")
for _, bond in df_u.iterrows():
    # Test committee tab strings
    pillar_str = f"Alpha ({int(round(bond['alpha_spread_bps'])):+d} pb) · Breakeven: +{bond['breakeven_bps']:.0f} pb · PD: {bond['pd_annual_pct']:.2f}%"
    assert len(pillar_str) > 0
    # Test comparative card strings
    alpha_str = f"{int(round(bond['alpha_spread_bps'])):+d} pb"
    assert len(alpha_str) > 0

print("\n>>> ALL TESTS PASSED WITH 0 ERRORS! <<<")
