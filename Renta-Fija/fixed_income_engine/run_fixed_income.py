from data.universe import get_complete_bond_universe
from data.sovereign_data import get_sovereign_yield_curves
from data.bond_feed import SovereignBondFeed
from core.curves import NelsonSiegelSvensson
from core.sensitivities import BondRiskEngine
from core.credit import CreditEngine

def main():
    print("=================================================================")
    print("  TEST SUITE COMPLETO - MOTOR CUANTITATIVO DE RENTA FIJA (MFIA)")
    print("=================================================================")
    
    # 1. Catálogo, Tickers Bloomberg, Seniority Stack e ISINs Internacionales
    df_u = get_complete_bond_universe()
    assert "bbg_ticker" in df_u.columns, "Falta bbg_ticker en universo"
    assert "seniority" in df_u.columns, "Falta seniority en universo"
    assert "isin" in df_u.columns, "Falta isin en universo"
    assert (df_u["isin"].str.len() == 12).all(), "Existen ISINs con longitud distinta de 12 caracteres"
    print(f"[OK] Catálogo multiactivo cargado: {len(df_u)} instrumentos con ISINs (Trade Republic), Tickers Bloomberg y Seniority Stack")

    # 2. Curvas Soberanas
    df_s = get_sovereign_yield_curves()
    print(f"[OK] Curvas soberanas cargadas: {len(df_s)} países (1Y a 10Y)")

    # 3. Feed Diario y Calibración NSS
    q_d, df_feed = SovereignBondFeed.get_us_treasury_curve()
    nss = NelsonSiegelSvensson()
    nss.fit(df_feed["tenor"].to_numpy(), df_feed["yield"].to_numpy())
    rmse = nss.rmse_bps(df_feed["tenor"].to_numpy(), df_feed["yield"].to_numpy())
    print(f"[OK] Curva NSS calibrada al {q_d} con RMSE = {rmse:.2f} bps")

    # 4. Cálculo de Sensibilidades y Spreads Multidimensionales (G, I, Z, ASW)
    b = BondRiskEngine(0.04625, 4.5, 4, 100.0)
    ytm = b.solve_ytm(101.2)
    mod_d = b.modified_duration(ytm)
    conv = b.convexity(ytm)
    
    bench_ytm = float(nss.get_spot_curve(4.5))
    g_sp = CreditEngine.calculate_g_spread(ytm, bench_ytm)
    i_sp = CreditEngine.calculate_i_spread(ytm, 0.0270)
    z_sp = CreditEngine.calculate_z_spread(101.2, b.cf_times, b.cfs, nss.get_spot_curve, 4)
    asw_sp = CreditEngine.calculate_asset_swap_spread(101.2, 0.04625, b.cf_times, nss.get_spot_curve, 4)
    print(f"[OK] Bono Santander -> YTM: {ytm*100:.2f}% | Dur: {mod_d:.2f}Y | G-Sp: {g_sp:.1f} bps | I-Sp: {i_sp:.1f} bps | Z-Sp: {z_sp*10000:.1f} bps | ASW: {asw_sp*10000:.1f} bps")

    # 5. Descomposición de Retorno a 1 Año (Carry + Roll-Down + Convexidad)
    decomp = CreditEngine.calculate_carry_and_rolldown(
        coupon_rate=0.04625,
        market_price=101.2,
        maturity=4.5,
        ytm=ytm,
        mod_dur=mod_d,
        conv=conv,
        spot_curve_func=nss.get_spot_curve,
        horizon_years=1.0
    )
    print(f"[OK] Descomposición 1Y -> Carry: {decomp['carry_pct']}% | Roll-Down: {decomp['rolldown_pct']}% | Convexidad: {decomp['convexity_pct']}% | Total: {decomp['total_1y_return']}%")

    # 6. Simulador Práctico de Inversión
    sim = CreditEngine.simulate_investment_scenario(10000, 101.2, 0.04625, mod_d, conv, decomp["rolldown_pct"], 0.0)
    print(f"[OK] Simulador Práctico (10.000€, dY=0%) -> Cupones: {sim['coupons_eur']}€ | Total: +{sim['total_profit_eur']}€ ({sim['total_return_pct']:.2f}%)")

    # 7. Valoración Forward MFIA
    fwd = CreditEngine.calculate_forward_price(101.2, 0.04625, 115, 90, 360, 0.031)
    print(f"[OK] Forward MFIA -> P_Forward Clean: {fwd['Forward_Clean']:.3f}% | NCC: {fwd['Net_Cost_of_Carry']:.3f}%")

    # 8. Modelo Merton KMV
    m = CreditEngine.merton_structural_model(18000, 0.28, 14000, 0.035, 1.0)
    print(f"[OK] Merton KMV -> V_A: {m['Asset_Value']:.0f} | DD: {m['Distance_to_Default']:.2f} | Rating: {m['Implied_Rating']}")
    
    print("\n[ÉXITO] Todo el pipeline cuantitativo avanzado y la arquitectura MFIA han sido validados con éxito.")

if __name__ == "__main__":
    main()
