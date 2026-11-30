import numpy as np
import pandas as pd

class MoneyMarketEngine:
    """
    Motor cuantitativo de Mercados Monetarios, Letras del Tesoro, REPOs,
    Precios Forward de Bonos y Call Money Swaps (OIS / €STR Compounded)
    según la metodología y estándares de BME y el Banco Central Europeo.
    """

    @staticmethod
    def tbill_price(rate_pct, days, base=360):
        """
        Calcula el precio de una Letra del Tesoro (base Act/360, rendimiento implícito al descuento).
        Fórmula: P = 100 / (1 + (i * d) / (base * 100))
        """
        i = float(rate_pct) / 100.0
        d = float(days)
        return float(100.0 / (1.0 + i * (d / base)))

    @staticmethod
    def tbill_yield(price, days, base=360):
        """
        Calcula el tipo de interés implícito de una Letra dado su precio.
        Fórmula: i = ((100 - P) / P) * (base / d) * 100
        """
        p = float(price)
        d = float(days)
        if p <= 0 or d <= 0:
            return 0.0
        return float(((100.0 - p) / p) * (base / d) * 100.0)

    @staticmethod
    def tbill_basis_point_sensitivity(price, days, nominal=1000000.0, base=360):
        """
        Calcula la sensibilidad al punto básico de precio y de tipo de interés para Letras del Tesoro:
        - 1 pb en precio: nominal * 0.0001 (100 € por millón)
        - 1 pb en tipo de interés: variación del efectivo ante un movimiento de 1 pb (0.01%) en TIR
        """
        p = float(price)
        d = float(days)
        
        # Sensibilidad al pb de precio (100 € por millón de nominal)
        price_bp_eur = (nominal / 100.0) * 0.01  # 100 €
        
        # Tipo actual y tipo - 1 pb
        rate_current = MoneyMarketEngine.tbill_yield(p, d, base=base)
        p_up = MoneyMarketEngine.tbill_price(rate_current - 0.01, d, base=base)
        rate_bp_eur = float((p_up - p) * (nominal / 100.0))

        return {
            "price_bp_eur": price_bp_eur,
            "rate_bp_eur": rate_bp_eur,
            "current_yield": rate_current
        }

    @staticmethod
    def repo_calculator(spot_price, repo_rate_pct, days, nominal=1000000.0, base=360):
        """
        Cálculo de una operación simultánea / REPO:
        - Efectivo inicial (Ida)
        - Intereses repo: Ida * (i * d / (base * 100))
        - Efectivo final (Vuelta): Ida + Intereses repo
        - Precio de vuelta en base 100
        """
        p_ida = float(spot_price)
        i = float(repo_rate_pct) / 100.0
        d = float(days)
        
        efectivo_ida = (p_ida / 100.0) * float(nominal)
        intereses_repo = efectivo_ida * i * (d / base)
        efectivo_vuelta = efectivo_ida + intereses_repo
        p_vuelta = p_ida * (1.0 + i * (d / base))

        return {
            "efectivo_ida": efectivo_ida,
            "intereses_repo": intereses_repo,
            "efectivo_vuelta": efectivo_vuelta,
            "p_vuelta": p_vuelta
        }

    @staticmethod
    def bond_forward_price(spot_clean_price, coupon_rate_pct, repo_rate_pct, days_to_forward,
                           days_accrued_spot, days_accrued_fwd, coupon_cut=False, 
                           coupon_reinvest_rate_pct=0.0, days_from_cut=0, base_coupon=365, base_repo=360):
        """
        Cálculo del Precio Forward de un Bono con y sin corte de cupón intermedio (Estándar BME).
        - Precio Sucio Spot = P_clean_spot + CC_spot
        - Capitalización vía repo hasta fecha de vencimiento forward
        - Descuento del valor futuro del cupón intermedio si hay corte
        - Precio Limpio Forward = P_dirty_fwd - CC_fwd
        - Forward Points = P_clean_fwd - P_clean_spot
        """
        p_clean = float(spot_clean_price)
        c_rate = float(coupon_rate_pct)
        r_repo = float(repo_rate_pct) / 100.0
        d_fwd = float(days_to_forward)

        # Cupón corrido spot y fwd
        cc_spot = c_rate * (float(days_accrued_spot) / float(base_coupon))
        cc_fwd = c_rate * (float(days_accrued_fwd) / float(base_coupon))
        p_dirty_spot = p_clean + cc_spot

        # Intereses de financiación repo del bono
        int_repo = p_dirty_spot * r_repo * (d_fwd / float(base_repo))

        if not coupon_cut:
            p_dirty_fwd = p_dirty_spot + int_repo
        else:
            # Si corta cupón, el tenedor cobra el cupón y lo reinvierte hasta la fecha forward
            r_reinv = float(coupon_reinvest_rate_pct) / 100.0
            d_reinv = float(days_from_cut)
            fv_coupon = c_rate * (1.0 + r_reinv * (d_reinv / float(base_repo)))
            p_dirty_fwd = (p_dirty_spot + int_repo) - fv_coupon

        p_clean_fwd = p_dirty_fwd - cc_fwd
        forward_points = p_clean_fwd - p_clean

        return {
            "p_clean_spot": p_clean,
            "cc_spot": cc_spot,
            "p_dirty_spot": p_dirty_spot,
            "int_repo": int_repo,
            "p_dirty_fwd": p_dirty_fwd,
            "cc_fwd": cc_fwd,
            "p_clean_fwd": p_clean_fwd,
            "forward_points": forward_points
        }

    @staticmethod
    def ois_estr_compounded(daily_rates, days_per_period=None, base=360):
        """
        Cálculo del tipo compuesto anualizado para un Call Money Swap (€STR OIS Compound).
        Fórmula del Banco Central Europeo / ISDA:
        C_ESTR = [ Product_{i=1}^d (1 + ESTR_i * n_i / 360) - 1 ] * (360 / d)
        """
        rates = np.asarray(daily_rates, dtype=float) / 100.0
        n_periods = len(rates)
        if days_per_period is None:
            days_vec = np.ones(n_periods, dtype=float)
        else:
            days_vec = np.asarray(days_per_period, dtype=float)

        total_days = float(np.sum(days_vec))
        if total_days <= 0:
            return 0.0

        product_term = np.prod(1.0 + rates * (days_vec / float(base)))
        c_estr = (product_term - 1.0) * (float(base) / total_days) * 100.0
        return float(c_estr)

    @staticmethod
    def call_money_swap_settlement(nominal, fixed_rate_pct, estr_compounded_rate_pct, days, base=360):
        """
        Liquidación neta de un Call Money Swap (€STR OIS):
        L = Pago Fijo - Pago Variable
        Pago Fijo = N * r_fijo * (d / 360)
        Pago Variable = N * C_ESTR * (d / 360)
        """
        nom = float(nominal)
        d = float(days)
        r_fix = float(fixed_rate_pct) / 100.0
        r_var = float(estr_compounded_rate_pct) / 100.0

        pago_fijo = nom * r_fix * (d / float(base))
        pago_variable = nom * r_var * (d / float(base))
        liquidacion = pago_fijo - pago_variable

        return {
            "pago_fijo": pago_fijo,
            "pago_variable": pago_variable,
            "liquidacion_neta": liquidacion
        }
