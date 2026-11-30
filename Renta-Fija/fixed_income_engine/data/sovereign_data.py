import pandas as pd


def get_sovereign_yield_curves():
    """
    Estructura temporal soberana completa desde 3M y 6M hasta 1Y, 2Y, 3Y, 5Y, 7Y, 10Y, 15Y y 30Y
    para economías de la Eurozona, Desarrolladas y Emergentes con códigos ISO y ratings.
    """
    records = [
        # --- ZONA EURO (SIN RIESGO DIVISA) ---
        {"country": "Alemania", "iso": "DEU", "region": "Eurozona", "currency": "EUR", "rating": "AAA",
         "3M": 3.05, "6M": 2.82, "1Y": 2.60, "2Y": 2.32, "3Y": 2.24, "5Y": 2.29, "7Y": 2.38, "10Y": 2.52, "15Y": 2.64, "30Y": 2.68},
        {"country": "España", "iso": "ESP", "region": "Eurozona", "currency": "EUR", "rating": "A",
         "3M": 3.10, "6M": 2.98, "1Y": 2.85, "2Y": 2.65, "3Y": 2.70, "5Y": 2.88, "7Y": 3.08, "10Y": 3.32, "15Y": 3.58, "30Y": 3.85},
        {"country": "Francia", "iso": "FRA", "region": "Eurozona", "currency": "EUR", "rating": "AA-",
         "3M": 3.08, "6M": 2.90, "1Y": 2.75, "2Y": 2.55, "3Y": 2.58, "5Y": 2.72, "7Y": 2.90, "10Y": 3.15, "15Y": 3.40, "30Y": 3.62},
        {"country": "Italia", "iso": "ITA", "region": "Eurozona", "currency": "EUR", "rating": "BBB",
         "3M": 3.18, "6M": 3.12, "1Y": 3.05, "2Y": 2.90, "3Y": 3.02, "5Y": 3.30, "7Y": 3.55, "10Y": 3.85, "15Y": 4.12, "30Y": 4.35},
        {"country": "Portugal", "iso": "PRT", "region": "Eurozona", "currency": "EUR", "rating": "A-",
         "3M": 3.08, "6M": 2.92, "1Y": 2.72, "2Y": 2.50, "3Y": 2.55, "5Y": 2.75, "7Y": 2.95, "10Y": 3.18, "15Y": 3.42, "30Y": 3.65},
        {"country": "Países Bajos", "iso": "NLD", "region": "Eurozona", "currency": "EUR", "rating": "AAA",
         "3M": 3.06, "6M": 2.85, "1Y": 2.65, "2Y": 2.40, "3Y": 2.36, "5Y": 2.44, "7Y": 2.56, "10Y": 2.72, "15Y": 2.85, "30Y": 2.92},
        {"country": "Austria", "iso": "AUT", "region": "Eurozona", "currency": "EUR", "rating": "AA+",
         "3M": 3.07, "6M": 2.88, "1Y": 2.68, "2Y": 2.45, "3Y": 2.44, "5Y": 2.55, "7Y": 2.70, "10Y": 2.90, "15Y": 3.08, "30Y": 3.18},
        {"country": "Grecia", "iso": "GRC", "region": "Eurozona", "currency": "EUR", "rating": "BBB-",
         "3M": 3.15, "6M": 3.08, "1Y": 2.95, "2Y": 2.80, "3Y": 2.92, "5Y": 3.15, "7Y": 3.40, "10Y": 3.65, "15Y": 3.88, "30Y": 4.05},

        # --- PAÍSES DESARROLLADOS NO-EURO ---
        {"country": "Estados Unidos", "iso": "USA", "region": "Desarrollado", "currency": "USD", "rating": "AAA",
         "3M": 4.68, "6M": 4.42, "1Y": 4.18, "2Y": 3.96, "3Y": 3.89, "5Y": 3.92, "7Y": 4.02, "10Y": 4.12, "15Y": 4.28, "30Y": 4.40},
        {"country": "Reino Unido", "iso": "GBR", "region": "Desarrollado", "currency": "GBP", "rating": "AA",
         "3M": 4.75, "6M": 4.55, "1Y": 4.35, "2Y": 4.10, "3Y": 4.05, "5Y": 4.12, "7Y": 4.20, "10Y": 4.38, "15Y": 4.60, "30Y": 4.78},
        {"country": "Suiza", "iso": "CHE", "region": "Desarrollado", "currency": "CHF", "rating": "AAA",
         "3M": 0.95, "6M": 0.85, "1Y": 0.75, "2Y": 0.68, "3Y": 0.68, "5Y": 0.72, "7Y": 0.78, "10Y": 0.85, "15Y": 0.92, "30Y": 0.96},
        {"country": "Japón", "iso": "JPN", "region": "Desarrollado", "currency": "JPY", "rating": "A+",
         "3M": 0.15, "6M": 0.25, "1Y": 0.35, "2Y": 0.45, "3Y": 0.55, "5Y": 0.72, "7Y": 0.90, "10Y": 1.15, "15Y": 1.55, "30Y": 2.15},
        {"country": "Corea del Sur", "iso": "KOR", "region": "Desarrollado", "currency": "KRW", "rating": "AA",
         "3M": 3.25, "6M": 3.18, "1Y": 3.10, "2Y": 3.00, "3Y": 2.95, "5Y": 3.02, "7Y": 3.10, "10Y": 3.22, "15Y": 3.28, "30Y": 3.20},
        {"country": "Australia", "iso": "AUS", "region": "Desarrollado", "currency": "AUD", "rating": "AAA",
         "3M": 4.25, "6M": 4.12, "1Y": 3.95, "2Y": 3.85, "3Y": 3.80, "5Y": 3.95, "7Y": 4.15, "10Y": 4.35, "15Y": 4.52, "30Y": 4.65},
        {"country": "Canadá", "iso": "CAN", "region": "Desarrollado", "currency": "CAD", "rating": "AAA",
         "3M": 3.85, "6M": 3.70, "1Y": 3.55, "2Y": 3.30, "3Y": 3.25, "5Y": 3.35, "7Y": 3.48, "10Y": 3.65, "15Y": 3.75, "30Y": 3.80},

        # --- PAÍSES EMERGENTES ---
        {"country": "China", "iso": "CHN", "region": "Emergente", "currency": "CNY", "rating": "A+",
         "3M": 1.35, "6M": 1.40, "1Y": 1.45, "2Y": 1.55, "3Y": 1.68, "5Y": 1.90, "7Y": 2.10, "10Y": 2.25, "15Y": 2.40, "30Y": 2.52},
        {"country": "India", "iso": "IND", "region": "Emergente", "currency": "INR", "rating": "BBB-",
         "3M": 6.60, "6M": 6.65, "1Y": 6.70, "2Y": 6.75, "3Y": 6.80, "5Y": 6.88, "7Y": 6.95, "10Y": 7.05, "15Y": 7.12, "30Y": 7.18},
        {"country": "México", "iso": "MEX", "region": "Emergente", "currency": "MXN", "rating": "BBB",
         "3M": 10.20, "6M": 10.00, "1Y": 9.80, "2Y": 9.50, "3Y": 9.40, "5Y": 9.35, "7Y": 9.45, "10Y": 9.65, "15Y": 9.80, "30Y": 9.95},
        {"country": "Brasil", "iso": "BRA", "region": "Emergente", "currency": "BRL", "rating": "BB",
         "3M": 10.85, "6M": 11.05, "1Y": 11.20, "2Y": 11.50, "3Y": 11.80, "5Y": 12.10, "7Y": 12.25, "10Y": 12.40, "15Y": 12.50, "30Y": 12.60},
        {"country": "Polonia", "iso": "POL", "region": "Emergente", "currency": "PLN", "rating": "A-",
         "3M": 5.20, "6M": 5.18, "1Y": 5.15, "2Y": 5.10, "3Y": 5.20, "5Y": 5.35, "7Y": 5.50, "10Y": 5.75, "15Y": 5.90, "30Y": 6.00},
        {"country": "Sudáfrica", "iso": "ZAR", "region": "Emergente", "currency": "ZAR", "rating": "BB-",
         "3M": 8.20, "6M": 8.30, "1Y": 8.40, "2Y": 8.60, "3Y": 8.85, "5Y": 9.25, "7Y": 9.75, "10Y": 10.20, "15Y": 10.65, "30Y": 11.10},
        {"country": "Marruecos", "iso": "MAR", "region": "Emergente", "currency": "MAD", "rating": "BB+",
         "3M": 2.95, "6M": 3.05, "1Y": 3.15, "2Y": 3.25, "3Y": 3.40, "5Y": 3.65, "7Y": 3.90, "10Y": 4.25, "15Y": 4.50, "30Y": 4.75},
    ]
    return pd.DataFrame(records)
