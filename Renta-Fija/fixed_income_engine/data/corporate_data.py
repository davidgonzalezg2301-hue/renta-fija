import pandas as pd

def get_corporate_universe():
    """
    Catálogo representativo de deuda corporativa privada en múltiples sectores,
    monedas, calificaciones crediticias y periodicidades de pago de cupón.
    """
    corps = [
        # --- INVESTMENT GRADE: TECNOLOGÍA & COMUNICACIONES ---
        {"id": "CORP-AAPL-2033", "name": "Apple Inc. Senior Note 4.85%", "issuer": "Apple Inc.",
         "sector": "Tecnología", "currency": "USD", "rating": "AAA", "coupon_rate": 0.0485,
         "maturity_years": 8.5, "frequency": 2, "periodicity": "Semestral", "market_price": 102.30},
        {"id": "CORP-MSFT-2032", "name": "Microsoft Corp. Global Bond 4.50%", "issuer": "Microsoft Corp.",
         "sector": "Tecnología", "currency": "USD", "rating": "AAA", "coupon_rate": 0.0450,
         "maturity_years": 7.0, "frequency": 2, "periodicity": "Semestral", "market_price": 101.50},
        {"id": "CORP-GOOGL-2030", "name": "Alphabet Inc. Senior Notes 3.875%", "issuer": "Alphabet Inc.",
         "sector": "Tecnología", "currency": "USD", "rating": "AA+", "coupon_rate": 0.03875,
         "maturity_years": 5.0, "frequency": 2, "periodicity": "Semestral", "market_price": 99.80},
        {"id": "CORP-AMZN-2034", "name": "Amazon.com Inc. Sustainability Bond", "issuer": "Amazon.com Inc.",
         "sector": "Consumo / Tech", "currency": "USD", "rating": "AA", "coupon_rate": 0.0460,
         "maturity_years": 9.5, "frequency": 2, "periodicity": "Semestral", "market_price": 99.10},

        # --- INVESTMENT GRADE: FINANCIERO / BANCA ---
        {"id": "CORP-SAN-2029", "name": "Banco Santander Senior Non-Preferred", "issuer": "Banco Santander S.A.",
         "sector": "Financiero", "currency": "EUR", "rating": "A-", "coupon_rate": 0.04625,
         "maturity_years": 4.5, "frequency": 4, "periodicity": "Trimestral", "market_price": 101.20},
        {"id": "CORP-BBVA-2030", "name": "BBVA MREL Tier 2 Subordinated", "issuer": "Banco Bilbao Vizcaya Argentaria",
         "sector": "Financiero", "currency": "EUR", "rating": "BBB+", "coupon_rate": 0.05125,
         "maturity_years": 5.5, "frequency": 1, "periodicity": "Anual", "market_price": 100.90},
        {"id": "CORP-BNP-2031", "name": "BNP Paribas Senior Preferred Bond", "issuer": "BNP Paribas SA",
         "sector": "Financiero", "currency": "EUR", "rating": "A+", "coupon_rate": 0.04125,
         "maturity_years": 6.5, "frequency": 1, "periodicity": "Anual", "market_price": 99.40},
        {"id": "CORP-JPM-2028", "name": "JPMorgan Chase & Co. Floating Yield", "issuer": "JPMorgan Chase & Co.",
         "sector": "Financiero", "currency": "USD", "rating": "A-", "coupon_rate": 0.0480,
         "maturity_years": 3.5, "frequency": 12, "periodicity": "Mensual", "market_price": 100.15},

        # --- ENERGÍA, PETRÓLEO & UTILITIES ---
        {"id": "CORP-IBE-2030", "name": "Iberdrola International Green Bond", "issuer": "Iberdrola Finanzas S.A.",
         "sector": "Utilities / Verde", "currency": "EUR", "rating": "BBB+", "coupon_rate": 0.03875,
         "maturity_years": 5.5, "frequency": 1, "periodicity": "Anual", "market_price": 100.80},
        {"id": "CORP-TTE-2034", "name": "TotalEnergies Capital European Bond", "issuer": "TotalEnergies SE",
         "sector": "Energía", "currency": "EUR", "rating": "A+", "coupon_rate": 0.03625,
         "maturity_years": 9.5, "frequency": 1, "periodicity": "Anual", "market_price": 97.80},
        {"id": "CORP-REPS-2027", "name": "Repsol International Capital Bond", "issuer": "Repsol International",
         "sector": "Energía", "currency": "EUR", "rating": "BBB+", "coupon_rate": 0.0410,
         "maturity_years": 2.5, "frequency": 1, "periodicity": "Anual", "market_price": 100.35},
        {"id": "CORP-ENEL-2032", "name": "Enel Finance International Sustainability", "issuer": "Enel S.p.A.",
         "sector": "Utilities", "currency": "EUR", "rating": "BBB", "coupon_rate": 0.04375,
         "maturity_years": 7.5, "frequency": 1, "periodicity": "Anual", "market_price": 98.60},

        # --- TELECOMUNICACIONES & INDUSTRIAL ---
        {"id": "CORP-TEF-2031", "name": "Telefónica Emisiones Senior Bond", "issuer": "Telefónica S.A.",
         "sector": "Telecomunicaciones", "currency": "EUR", "rating": "BBB", "coupon_rate": 0.04375,
         "maturity_years": 6.8, "frequency": 1, "periodicity": "Anual", "market_price": 98.90},
        {"id": "CORP-ORAN-2029", "name": "Orange SA Sustainable Financing Note", "issuer": "Orange SA",
         "sector": "Telecomunicaciones", "currency": "EUR", "rating": "BBB+", "coupon_rate": 0.03875,
         "maturity_years": 4.8, "frequency": 1, "periodicity": "Anual", "market_price": 99.60},

        # --- HIGH YIELD / SUB-INVESTMENT GRADE ---
        {"id": "CORP-FORD-2030", "name": "Ford Motor Credit Corp Senior Note", "issuer": "Ford Motor Credit Co",
         "sector": "Automoción / HY", "currency": "USD", "rating": "BB+", "coupon_rate": 0.06875,
         "maturity_years": 5.8, "frequency": 2, "periodicity": "Semestral", "market_price": 101.90},
        {"id": "CORP-STLA-2028", "name": "Stellantis NV Global High Yield", "issuer": "Stellantis NV",
         "sector": "Automoción", "currency": "EUR", "rating": "BBB-", "coupon_rate": 0.0525,
         "maturity_years": 3.8, "frequency": 1, "periodicity": "Anual", "market_price": 100.40},
        {"id": "CORP-NFLX-2028", "name": "Netflix Inc. Senior Secured Note", "issuer": "Netflix Inc.",
         "sector": "Medios / Streaming", "currency": "USD", "rating": "BBB", "coupon_rate": 0.05375,
         "maturity_years": 3.5, "frequency": 2, "periodicity": "Semestral", "market_price": 102.50},
        {"id": "CORP-PEMEX-2031", "name": "Petróleos Mexicanos Global Bond", "issuer": "PEMEX",
         "sector": "Energía / Soberano-Linked", "currency": "USD", "rating": "B", "coupon_rate": 0.0875,
         "maturity_years": 6.5, "frequency": 2, "periodicity": "Semestral", "market_price": 89.20},
        {"id": "CORP-MELI-2031", "name": "MercadoLibre Inc. Senior Notes", "issuer": "MercadoLibre Inc.",
         "sector": "Consumo Digital", "currency": "USD", "rating": "BB+", "coupon_rate": 0.06375,
         "maturity_years": 6.8, "frequency": 2, "periodicity": "Semestral", "market_price": 101.10}
    ]
    return pd.DataFrame(corps)
