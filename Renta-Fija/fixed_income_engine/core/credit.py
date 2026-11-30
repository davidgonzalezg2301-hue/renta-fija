import numpy as np
from scipy.optimize import fsolve, minimize, root_scalar
from scipy.stats import norm


class CreditEngine:
    @staticmethod
    def calculate_g_spread(bond_ytm, benchmark_ytm):
        """
        G-Spread (Government Spread): Diferencial de rendimiento en puntos básicos
        respecto al bono soberano gubernamental de referencia (benchmark) de igual vencimiento.
        """
        if bond_ytm is None or benchmark_ytm is None:
            return None
        return float((bond_ytm - benchmark_ytm) * 10000.0)

    @staticmethod
    def calculate_i_spread(bond_ytm, swap_rate):
        """
        I-Spread (Interpolated Swap Spread): Diferencial de rendimiento en puntos básicos
        respecto a la curva Swap / Euribor interbancaria interpolada al vencimiento del bono.
        """
        if bond_ytm is None or swap_rate is None:
            return None
        return float((bond_ytm - swap_rate) * 10000.0)

    @staticmethod
    def calculate_z_spread(target_price, cf_times, cash_flows, spot_curve_func, freq=1):
        """
        Z-Spread (Zero-Volatility Spread): Spread constante añadido a toda la curva
        Spot / Cupón Cero para igualar el valor presente descontado de los flujos con el precio de mercado.
        Resolución analítica ultrarrápida mediante Newton-Raphson vectorizado con fallback a Brent.
        """
        cf_times = np.asarray(cf_times, dtype=float)
        cash_flows = np.asarray(cash_flows, dtype=float)
        spots = np.asarray(spot_curve_func(cf_times), dtype=float)
        freq = max(int(freq), 1)
        m = float(freq)
        target_price = float(target_price)

        z = 0.001
        for _ in range(6):
            base = 1.0 + (spots + z) / m
            if np.any(base <= 0.05):
                break
            dfs = base ** (-m * cf_times)
            f_val = float(np.sum(cash_flows * dfs)) - target_price
            if abs(f_val) < 1e-9:
                return float(z)
            f_prime = float(np.sum(-cf_times * cash_flows * (base ** (-m * cf_times - 1.0))))
            if abs(f_prime) < 1e-12:
                break
            z = z - f_val / f_prime

        def objective(z_val):
            dfs = (1.0 + (spots + z_val) / freq) ** (-freq * cf_times)
            return float(np.sum(cash_flows * dfs)) - target_price

        try:
            sol = root_scalar(objective, bracket=[-0.05, 0.45], method="brentq")
            return float(sol.root) if sol.converged else None
        except Exception:
            return None

    @staticmethod
    def calculate_asset_swap_spread(dirty_price, coupon_rate, cf_times, spot_curve_func, freq=1, face_value=100.0):
        """
        Asset Swap Spread (ASW): Margen sobre el tipo de referencia interbancario (Euribor / €STR / SOFR)
        en un contrato de permuta de activos par/par.
        """
        cf_times = np.asarray(cf_times, dtype=float)
        spots = spot_curve_func(cf_times)
        freq = max(int(freq), 1)
        dfs = (1.0 + spots / freq) ** (-freq * cf_times)
        fixed_cfs = np.full_like(cf_times, (coupon_rate / freq) * face_value)
        rf_price = np.sum(fixed_cfs * dfs) + face_value * dfs[-1]
        annuity = np.sum((1.0 / freq) * dfs) * face_value
        return float((rf_price - dirty_price) / annuity) if annuity > 0 else None

    @staticmethod
    def calculate_carry_and_rolldown(
        coupon_rate,
        market_price,
        maturity,
        ytm,
        mod_dur,
        conv,
        spot_curve_func,
        horizon_years=1.0,
        yield_vol=0.012,
    ):
        """
        Descomposición de Retorno a 1 Año según el marco MFIA / BME:
        Retorno Total 1Y = Carry + Roll-Down + Efecto Convexidad
        """
        maturity = float(maturity)
        mod_dur = float(mod_dur)
        conv = float(conv)
        ytm = float(ytm)

        carry_pct = float(ytm * 100.0 * horizon_years)
        t_rem = max(maturity - horizon_years, 0.05)
        y_now = float(spot_curve_func(maturity))
        y_fwd = float(spot_curve_func(t_rem))
        delta_y_rolldown = y_fwd - y_now if maturity > horizon_years else 0.0
        rolldown_pct = float(-mod_dur * delta_y_rolldown * 100.0)
        convexity_pct = float(0.5 * conv * (yield_vol ** 2) * 100.0)
        total_1y_return = carry_pct + rolldown_pct + convexity_pct

        return {
            "carry_pct": round(carry_pct, 2),
            "rolldown_pct": round(rolldown_pct, 2),
            "convexity_pct": round(convexity_pct, 2),
            "total_1y_return": round(total_1y_return, 2),
            "delta_y_bps": round(delta_y_rolldown * 10000.0, 1),
        }

    @staticmethod
    def calculate_forward_price(
        clean_price,
        coupon_rate,
        last_coupon_days,
        forward_horizon_days,
        days_base,
        repo_rate,
        has_coupon_cut=False,
        cut_remaining_days=0,
        reinvestment_rate=0.0,
    ):
        """
        Valoración a plazo de un bono (Forward Bond Pricing) según el marco MFIA / BME.
        """
        P0 = clean_price
        C = coupon_rate * 100.0
        d1 = last_coupon_days
        d = forward_horizon_days
        base = days_base

        CC0 = C * (d1 / base)
        dirty_spot = P0 + CC0

        if not has_coupon_cut:
            d2 = d1 + d
            CC1 = C * (d2 / base)
            forward_dirty = dirty_spot * (1.0 + repo_rate * (d / base))
            forward_clean = forward_dirty - CC1
        else:
            d2 = cut_remaining_days
            CC1 = C * (d2 / base)
            coupon_reinvestment = C * (1.0 + reinvestment_rate * (d2 / base))
            forward_dirty = dirty_spot * (1.0 + repo_rate * (d / base))
            forward_clean = forward_dirty - CC1 - coupon_reinvestment

        net_cost_of_carry = forward_clean - P0
        return {
            "CC_Spot": CC0,
            "Dirty_Spot": dirty_spot,
            "CC_Forward": CC1,
            "Forward_Clean": forward_clean,
            "Net_Cost_of_Carry": net_cost_of_carry,
        }

    @staticmethod
    def merton_structural_model(equity_val, equity_vol, debt_face_value, risk_free_rate, time_to_maturity=1.0):
        """
        Modelo estructural de Merton (KMV) para estimar el valor intrínseco del activo,
        la Distancia al Incumplimiento (Distance to Default) y la probabilidad neutral al riesgo.
        """
        E, sigma_E = float(equity_val), float(equity_vol)
        D, r, T = float(debt_face_value), float(risk_free_rate), float(time_to_maturity)

        def equations(vars_vec):
            V_A, sigma_A = vars_vec
            if V_A <= 0 or sigma_A <= 1e-5:
                return [1e6, 1e6]
            d1 = (np.log(V_A / D) + (r + 0.5 * sigma_A ** 2) * T) / (sigma_A * np.sqrt(T))
            d2 = d1 - sigma_A * np.sqrt(T)
            eq1 = V_A * norm.cdf(d1) - D * np.exp(-r * T) * norm.cdf(d2) - E
            eq2 = (V_A / E) * norm.cdf(d1) * sigma_A - sigma_E
            return [eq1, eq2]

        init = [E + D, sigma_E * (E / (E + D))]
        sol, _, ier, msg = fsolve(equations, init, full_output=True)
        if ier != 1:
            raise ValueError(f"No convergió Merton: {msg}")

        V_A, sigma_A = float(sol[0]), float(sol[1])
        d1 = (np.log(V_A / D) + (r + 0.5 * sigma_A ** 2) * T) / (sigma_A * np.sqrt(T))
        d2 = d1 - sigma_A * np.sqrt(T)
        dd = float(d2)
        pd_val = float(norm.cdf(-d2))

        rating = (
            "AAA"
            if dd >= 4.5
            else "AA"
            if dd >= 3.8
            else "A"
            if dd >= 3.0
            else "BBB"
            if dd >= 2.2
            else "BB (HY)"
            if dd >= 1.5
            else "B/CCC (Distressed)"
        )
        return {
            "Asset_Value": V_A,
            "Asset_Volatility": sigma_A,
            "Distance_to_Default": dd,
            "Default_Probability": pd_val,
            "Implied_Rating": rating,
        }

    @staticmethod
    def calculate_spanish_savings_tax(gross_profit_eur):
        """
        Calcula la cuota íntegra del IRPF del Ahorro en España por tramos progresivos oficiales:
        - Hasta 6.000 €: 19%
        - De 6.000 € a 50.000 €: 21%
        - De 50.000 € a 200.000 €: 23%
        - De 200.000 € a 300.000 €: 27%
        - Más de 300.000 €: 28%
        """
        gain = max(float(gross_profit_eur), 0.0)
        if gain == 0.0:
            return {"tax_eur": 0.0, "net_profit_eur": float(gross_profit_eur), "effective_tax_rate_pct": 0.0}

        brackets = [
            (6000.0, 0.19),
            (44000.0, 0.21),
            (150000.0, 0.23),
            (100000.0, 0.27),
            (float("inf"), 0.28),
        ]
        rem = gain
        tax = 0.0
        for width, rate in brackets:
            if rem <= 0:
                break
            taxable = min(rem, width)
            tax += taxable * rate
            rem -= taxable

        net = float(gross_profit_eur) - tax
        eff_rate = (tax / gain) * 100.0
        return {
            "tax_eur": round(tax, 2),
            "net_profit_eur": round(net, 2),
            "effective_tax_rate_pct": round(eff_rate, 2),
        }

    @staticmethod
    def calculate_credit_risk_metrics(ytm, g_spread_bps, seniority_level, rating, bench_yield=0.025, is_sovereign=False):
        """
        Estima:
        - Tasa de Recuperación (Recovery Rate)
        - Probabilidad de Impago Anual (PD) y Pérdida Esperada (EL)
        - TIR Ajustada por Riesgo de Crédito (Risk-Adjusted YTM)
        - Valor Relativo / Alpha Spread (Rich/Cheap vs Fair Value para su Rating y Prelación)
        """
        rec_map = {1: 0.65, 2: 0.48, 3: 0.35, 4: 0.20, 5: 0.0}
        lgd = 1.0 - rec_map.get(int(seniority_level), 0.45)

        pd_floor_map = {
            "AAA": 0.0002, "AA+": 0.0004, "AA": 0.0006, "AA-": 0.0009,
            "A+": 0.0012, "A": 0.0016, "A-": 0.0022,
            "BBB+": 0.0032, "BBB": 0.0045, "BBB-": 0.0068,
            "BB+": 0.0115, "BB": 0.0165, "BB-": 0.0240,
            "B+": 0.0360, "B": 0.0500, "B-": 0.0680, "CCC": 0.1200,
        }
        # Spread justo teórico (pb) según rating crediticio y naturaleza soberana/corporativa
        if is_sovereign:
            fair_spread_map = {
                "AAA": 0.0, "AA+": 14.0, "AA": 24.0, "AA-": 35.0,
                "A+": 45.0, "A": 55.0, "A-": 68.0,
                "BBB+": 88.0, "BBB": 112.0, "BBB-": 140.0,
                "BB+": 195.0, "BB": 260.0, "BB-": 340.0,
                "B+": 440.0, "B": 550.0, "B-": 680.0, "CCC": 950.0,
            }
            seniority_addon_bps = 0.0
        else:
            fair_spread_map = {
                "AAA": 8.0, "AA+": 22.0, "AA": 32.0, "AA-": 45.0,
                "A+": 58.0, "A": 72.0, "A-": 92.0,
                "BBB+": 118.0, "BBB": 145.0, "BBB-": 180.0,
                "BB+": 245.0, "BB": 320.0, "BB-": 410.0,
                "B+": 510.0, "B": 620.0, "B-": 750.0, "CCC": 1050.0,
            }
            seniority_addon_bps = {1: 0.0, 2: 12.0, 3: 38.0, 4: 85.0, 5: 200.0}.get(int(seniority_level), 15.0)

        fair_spread_bps = fair_spread_map.get(str(rating), 120.0) + seniority_addon_bps
        fair_ytm = float(bench_yield) + (fair_spread_bps / 10000.0)
        alpha_bps = (float(ytm) - fair_ytm) * 10000.0

        if alpha_bps >= 15.0:
            valuation_tag = "💎 Infravalorado (Alpha +)"
            valuation_cls = "m-pill-emerald"
        elif alpha_bps <= -20.0:
            valuation_tag = "⚠️ Prima Estrecha (Caro)"
            valuation_cls = "m-pill-rose"
        else:
            valuation_tag = "⚖️ En Precio Justo (Fair)"
            valuation_cls = "m-pill-indigo"

        base_pd = pd_floor_map.get(str(rating), 0.0050)
        spread_implied_pd = max(float(g_spread_bps) / 10000.0, 0.0) / max(lgd, 0.20) * 0.45
        pd_annual = float(np.clip(0.6 * base_pd + 0.4 * spread_implied_pd, 0.0001, 0.18))
        expected_loss = pd_annual * lgd
        risk_adj_ytm = float(ytm) - expected_loss

        return {
            "recovery_rate_pct": round((1.0 - lgd) * 100.0, 0),
            "pd_annual_pct": round(pd_annual * 100.0, 2),
            "expected_loss_bps": round(expected_loss * 10000.0, 1),
            "risk_adjusted_ytm_pct": round(risk_adj_ytm * 100.0, 2),
            "fair_ytm_pct": round(fair_ytm * 100.0, 2),
            "alpha_spread_bps": int(round(alpha_bps)),
            "valuation_tag": valuation_tag,
            "valuation_cls": valuation_cls,
        }

    @staticmethod
    def simulate_investment_scenario(
        investment_amount,
        clean_price,
        coupon_rate,
        mod_dur,
        conv,
        rolldown_pct,
        delta_yield_pct,
        horizon_years=1.0,
        reinvestment_yield=None,
        delta_spread_bps=0.0,
    ):
        """
        Simulador multi-horizonte en euros y porcentaje con atribución completa:
        1. Cupones directos cobrados
        2. Interés compuesto por reinversión de cupones (Compounding)
        3. Efecto Precio por Tipos (Duración + Convexidad en el horizonte restante)
        4. Efecto Roll-Down / Convergencia a par
        5. Fiscalidad progresiva real del ahorro en España (IRPF 19%-28%)
        """
        inv = float(investment_amount)
        clean_p = float(clean_price)
        cpn = float(coupon_rate)
        h_yrs = max(float(horizon_years), 0.08)
        dy = (float(delta_yield_pct) / 100.0) + (float(delta_spread_bps) / 10000.0)

        nominal = inv / (clean_p / 100.0)
        coupons_eur = float(nominal * cpn * h_yrs)

        reinv_rate = max(float(reinvestment_yield) if reinvestment_yield is not None else (cpn + dy), 0.0)
        if h_yrs > 1.0 and cpn > 0.0:
            reinvestment_eur = float(nominal * cpn * (((1.0 + reinv_rate) ** h_yrs - 1.0) / max(reinv_rate, 1e-4) - h_yrs))
        else:
            reinvestment_eur = 0.0

        eff_dur = max(float(mod_dur) - max(h_yrs - 1.0, 0.0) * 0.82, 0.0)
        price_change_pct = float(-eff_dur * dy + 0.5 * float(conv) * (dy ** 2)) * 100.0
        capital_gain_eur = float(inv * (price_change_pct / 100.0))

        rolldown_eur = float(inv * (float(rolldown_pct) / 100.0) * min(h_yrs, 2.5))

        total_profit_eur = coupons_eur + reinvestment_eur + capital_gain_eur + rolldown_eur
        total_return_pct = (total_profit_eur / inv) * 100.0
        annualized_return_pct = (total_return_pct / h_yrs) if h_yrs >= 1.0 else total_return_pct
        tax_info = CreditEngine.calculate_spanish_savings_tax(total_profit_eur)

        return {
            "investment_amount": inv,
            "coupons_eur": round(coupons_eur, 2),
            "reinvestment_eur": round(reinvestment_eur, 2),
            "capital_gain_eur": round(capital_gain_eur, 2),
            "rolldown_eur": round(rolldown_eur, 2),
            "price_change_pct": round(price_change_pct, 2),
            "total_profit_eur": round(total_profit_eur, 2),
            "total_return_pct": round(total_return_pct, 2),
            "annualized_return_pct": round(annualized_return_pct, 2),
            "irpf_tax_eur": tax_info["tax_eur"],
            "net_after_tax_profit_eur": tax_info["net_profit_eur"],
            "effective_tax_rate_pct": tax_info["effective_tax_rate_pct"],
        }

    @staticmethod
    def calculate_2d_stress_matrix(
        capital_eur=10000.0,
        clean_price=100.0,
        coupon_rate=0.03,
        mod_dur=3.0,
        conv=10.0,
        rolldown_pct=0.0,
        horizon_years=1.0,
        investment_amount=None,
    ):
        """
        Matriz de Stress-Testing Institucional 2D:
        Cruza variaciones de Tipos Soberanos (dY de -150 a +150 pb)
        con variaciones de Spread Crediticio (dS de -50 a +100 pb).
        Devuelve DataFrame con el rendimiento total esperado (%) para cada celda.
        """
        cap = float(investment_amount) if investment_amount is not None else float(capital_eur)
        yield_shifts_bps = [-150, -100, -50, 0, 50, 100, 150]
        spread_shifts_bps = [-50, -25, 0, 25, 50, 100]

        matrix_rows = []
        for dy_bps in yield_shifts_bps:
            row_dict = {"Variación Tipos Soberanos": f"{dy_bps:+d} pb ({dy_bps/100:+.2f}%)"}
            for ds_bps in spread_shifts_bps:
                tot_shift_pct = (dy_bps + ds_bps) / 10000.0
                sim = CreditEngine.simulate_investment_scenario(
                    investment_amount=cap,
                    clean_price=clean_price,
                    coupon_rate=coupon_rate,
                    mod_dur=mod_dur,
                    conv=conv,
                    rolldown_pct=rolldown_pct,
                    delta_yield_pct=tot_shift_pct * 100.0,
                    horizon_years=horizon_years,
                )
                col_name = f"Spread {ds_bps:+d} pb"
                row_dict[col_name] = sim["total_return_pct"]
            matrix_rows.append(row_dict)

        return matrix_rows

    @staticmethod
    def optimize_portfolio_weights(bonds_list: list, total_capital: float, strategy: str = "equal", target_duration: float = 3.5) -> list:
        """
        Optimizador Cuantitativo de Pesos de Cartera de Renta Fija:
        - 'equal': Ponderación Equitativa (1/N)
        - 'max_sharpe': Maximización de Eficiencia Cuantitativa (Score Global, Sharpe y Alpha)
        - 'barbell': Estrategia Barbell Institucional (50% Tramo Corto Liquidez + 50% Tramo Largo Carry)
        - 'target_duration': Inmunización a Duración Objetivo maximizando la TIR Neta mediante programación cuadrática
        """
        n = len(bonds_list)
        if n == 0:
            return []
        if n == 1:
            return [{"id": bonds_list[0]["id"], "amount_eur": float(total_capital), "bond": bonds_list[0]}]

        durs = np.array([float(b.get("mod_duration", 1.0)) for b in bonds_list], dtype=float)
        ytms = np.array([float(b.get("net_irpf_yield_pct", b.get("ytm_pct", 2.5))) for b in bonds_list], dtype=float)
        scores = np.array([float(b.get("global_score", 60.0)) for b in bonds_list], dtype=float)
        alphas = np.array([float(b.get("alpha_spread_bps", 0.0)) for b in bonds_list], dtype=float)
        sharpes = np.array([float(b.get("sharpe_ratio", 0.5)) for b in bonds_list], dtype=float)

        if strategy == "max_sharpe":
            raw_w = np.clip(scores - 35.0, 5.0, 70.0) * np.clip(sharpes + 0.8, 0.25, 3.0) * np.clip(1.0 + alphas / 150.0, 0.4, 2.5)
            w = raw_w / np.sum(raw_w)
        elif strategy == "barbell":
            order = np.argsort(durs)
            w = np.zeros(n, dtype=float)
            half = max(n // 2, 1)
            short_idx = order[:half]
            long_idx = order[-half:]
            for idx in short_idx:
                w[idx] += 0.50 / len(short_idx)
            for idx in long_idx:
                w[idx] += 0.50 / len(long_idx)
            w = w / np.sum(w)
        elif strategy == "target_duration":
            t_dur = float(target_duration)
            min_w = min(0.05, 0.5 / n)
            max_w = max(0.65, 1.0 / n)

            def obj(weights):
                port_dur = np.dot(weights, durs)
                port_ytm = np.dot(weights, ytms)
                port_alpha = np.dot(weights, alphas) / 100.0
                return 25.0 * ((port_dur - t_dur) ** 2) - 0.35 * port_ytm - 0.15 * port_alpha + 0.5 * np.sum(weights ** 2)

            init_w = np.full(n, 1.0 / n)
            bounds = [(min_w, max_w) for _ in range(n)]
            constraints = [{"type": "eq", "fun": lambda x: np.sum(x) - 1.0}]
            try:
                res = minimize(obj, init_w, method="SLSQP", bounds=bounds, constraints=constraints)
                w = res.x if res.success else init_w
                w = np.clip(w, 0.0, 1.0)
                w = w / np.sum(w)
            except Exception:
                w = init_w
        else:
            w = np.full(n, 1.0 / n)

        positions = []
        for idx, b in enumerate(bonds_list):
            amt = round(float(total_capital) * float(w[idx]), 2)
            positions.append({"id": b["id"], "amount_eur": amt, "bond": b})
        return positions

    @staticmethod
    def calculate_portfolio_analytics(positions: list, total_capital: float = 100000.0) -> dict:
        """
        Análisis Cuantitativo Institucional de Cartera de Renta Fija (MFIA):
        Calcula las métricas agregadas de rentabilidad, riesgo de duración, convexidad,
        DV01, colchón breakeven, flujo de cupones periódico, calendario de flujos futuros (Cash Flow Ladder),
        descomposiciones geográficas/crediticias y análisis de estrés agregado.
        """
        if not positions:
            return {
                "total_invested": 0.0,
                "weighted_ytm_pct": 0.0,
                "weighted_net_ytm_pct": 0.0,
                "weighted_mod_duration": 0.0,
                "weighted_mac_duration": 0.0,
                "weighted_convexity": 0.0,
                "annual_coupon_eur": 0.0,
                "net_annual_coupon_eur": 0.0,
                "weighted_coupon_pct": 0.0,
                "expected_loss_bps": 0.0,
                "portfolio_dv01_eur": 0.0,
                "portfolio_breakeven_bps": 0.0,
                "weighted_alpha_bps": 0,
                "weighted_global_score": 0,
                "effective_n_assets": 0.0,
                "var_95_eur": 0.0,
                "var_99_eur": 0.0,
                "cf_ladder": [],
                "country_alloc": {},
                "rating_alloc": {},
                "tenor_alloc": {},
                "type_alloc": {},
                "stress_scenarios": [],
            }

        total_cap = sum(float(p.get("amount_eur", 0.0)) for p in positions)
        if total_cap <= 0.0:
            total_cap = float(total_capital)
            per_bond = total_cap / len(positions)
            for p in positions:
                p["amount_eur"] = per_bond

        w_ytm = 0.0
        w_net_ytm = 0.0
        w_mod_dur = 0.0
        w_mac_dur = 0.0
        w_conv = 0.0
        w_coupon = 0.0
        w_el = 0.0
        w_alpha = 0.0
        w_score = 0.0
        hhi_sum = 0.0
        annual_coupon_eur = 0.0
        portfolio_dv01_eur = 0.0

        country_alloc = {}
        rating_alloc = {}
        tenor_alloc = {}
        type_alloc = {}

        # Mapeo de flujos por año hasta el vencimiento máximo (hasta 30 años)
        max_mat = max(float(p["bond"].get("maturity_years", 1.0)) for p in positions)
        max_year = min(int(np.ceil(max_mat)), 30)
        cash_flows_by_year = {y: {"coupons": 0.0, "principal": 0.0, "total": 0.0} for y in range(1, max_year + 1)}

        for p in positions:
            b = p["bond"]
            amt = float(p.get("amount_eur", 0.0))
            w = amt / total_cap
            hhi_sum += w ** 2

            ytm = float(b.get("ytm_pct", 0.0))
            net_ytm = float(b.get("net_irpf_yield_pct", ytm * 0.81))
            mod_dur = float(b.get("mod_duration", 0.0))
            mac_dur = float(b.get("mac_duration", mod_dur * 1.02))
            conv = float(b.get("convexity", 0.0))
            cpn = float(b.get("coupon_pct", 0.0))
            el = float(b.get("expected_loss_bps", 0.0))
            alpha_b = float(b.get("alpha_spread_bps", 0.0))
            score_b = float(b.get("global_score", 65.0))
            clean_p = max(float(b.get("clean_price", 100.0)), 1.0)
            nominal = amt / (clean_p / 100.0)
            mat_yrs = float(b.get("maturity_years", 1.0))

            w_ytm += w * ytm
            w_net_ytm += w * net_ytm
            w_mod_dur += w * mod_dur
            w_mac_dur += w * mac_dur
            w_conv += w * conv
            w_coupon += w * cpn
            w_el += w * el
            w_alpha += w * alpha_b
            w_score += w * score_b

            this_annual_cpn = nominal * (cpn / 100.0)
            annual_coupon_eur += this_annual_cpn
            portfolio_dv01_eur += amt * mod_dur * 0.0001

            # Asignaciones
            ctry = str(b.get("country", "Otros"))
            country_alloc[ctry] = country_alloc.get(ctry, 0.0) + amt

            rtg = str(b.get("rating", "NR"))
            rating_alloc[rtg] = rating_alloc.get(rtg, 0.0) + amt

            tb = str(b.get("tenor_bucket", "Medio Plazo"))
            tenor_alloc[tb] = tenor_alloc.get(tb, 0.0) + amt

            b_type = str(b.get("type", "Pública"))
            type_alloc[b_type] = type_alloc.get(b_type, 0.0) + amt

            # Flujos temporales año a año
            for y in range(1, max_year + 1):
                if y <= int(np.ceil(mat_yrs)):
                    cash_flows_by_year[y]["coupons"] += this_annual_cpn
                if y == max(int(np.round(mat_yrs)), 1):
                    cash_flows_by_year[y]["principal"] += nominal

        for y in range(1, max_year + 1):
            cash_flows_by_year[y]["total"] = cash_flows_by_year[y]["coupons"] + cash_flows_by_year[y]["principal"]

        cf_ladder = [
            {
                "Año": f"Año {y}",
                "Cupones": round(cash_flows_by_year[y]["coupons"], 2),
                "Amortización": round(cash_flows_by_year[y]["principal"], 2),
                "Total Flujo": round(cash_flows_by_year[y]["total"], 2),
            }
            for y in range(1, max_year + 1)
        ]

        # Estimación de Volatilidad y VaR a 1 Año (asumiendo volatilidad tipos sigma_y = 1.20%)
        sigma_y = 0.0120
        price_vol = w_mod_dur * sigma_y
        var_95_eur = round(1.645 * price_vol * total_cap, 2)
        var_99_eur = round(2.326 * price_vol * total_cap, 2)

        portfolio_breakeven_bps = round((w_ytm / max(w_mod_dur, 0.15)) * 100.0, 0)
        eff_n = round(1.0 / max(hhi_sum, 1e-4), 1)
        cpn_tax = CreditEngine.calculate_spanish_savings_tax(annual_coupon_eur)

        # Matriz de Stress-Testing de Cartera ante Shocks de Tipos
        shifts_bps = [-200, -150, -100, -50, 0, 50, 100, 150, 200]
        stress_scenarios = []
        for sh in shifts_bps:
            dy = sh / 10000.0
            # Delta P / P = -D * dy + 0.5 * C * dy^2
            pct_price_change = (-w_mod_dur * dy + 0.5 * w_conv * (dy ** 2)) * 100.0
            val_change_eur = total_cap * (pct_price_change / 100.0)
            tot_1y_profit_eur = annual_coupon_eur + val_change_eur
            tot_1y_return_pct = (tot_1y_profit_eur / total_cap) * 100.0
            stress_scenarios.append(
                {
                    "Escenario": f"{sh:+d} pb ({sh/100:+.2f}%)",
                    "Impacto Precio (%)": round(pct_price_change, 2),
                    "Impacto Precio (€)": round(val_change_eur, 2),
                    "Cupones 1Y (€)": round(annual_coupon_eur, 2),
                    "Retorno Total 1Y (€)": round(tot_1y_profit_eur, 2),
                    "Retorno Total 1Y (%)": round(tot_1y_return_pct, 2),
                }
            )

        return {
            "total_invested": round(total_cap, 2),
            "weighted_ytm_pct": round(w_ytm, 2),
            "weighted_net_ytm_pct": round(w_net_ytm, 2),
            "weighted_mod_duration": round(w_mod_dur, 2),
            "weighted_mac_duration": round(w_mac_dur, 2),
            "weighted_convexity": round(w_conv, 2),
            "annual_coupon_eur": round(annual_coupon_eur, 2),
            "net_annual_coupon_eur": cpn_tax["net_profit_eur"],
            "weighted_coupon_pct": round(w_coupon, 2),
            "expected_loss_bps": round(w_el, 1),
            "portfolio_dv01_eur": round(portfolio_dv01_eur, 2),
            "portfolio_breakeven_bps": portfolio_breakeven_bps,
            "weighted_alpha_bps": int(round(w_alpha)),
            "weighted_global_score": int(round(w_score)),
            "effective_n_assets": eff_n,
            "var_95_eur": var_95_eur,
            "var_99_eur": var_99_eur,
            "cf_ladder": cf_ladder,
            "country_alloc": country_alloc,
            "rating_alloc": rating_alloc,
            "tenor_alloc": tenor_alloc,
            "type_alloc": type_alloc,
            "stress_scenarios": stress_scenarios,
        }
