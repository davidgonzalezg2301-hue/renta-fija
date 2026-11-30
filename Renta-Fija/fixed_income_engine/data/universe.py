import hashlib
import pandas as pd

KNOWN_ISINS = {
    # 🇪🇸 ESPAÑA - LETRAS DEL TESORO (Cuentas Banco de España, SEND, Trade Republic)
    "SOV-ESP-1M": "ES0L02411155",
    "SOV-ESP-3M": "ES0L02502079",
    "SOV-ESP-6M": "ES0L02505098",
    "SOV-ESP-9M": "ES0L02508084",
    "SOV-ESP-1Y": "ES0L02511070",
    # 🇪🇸 ESPAÑA - BONOS Y OBLIGACIONES DEL ESTADO
    "SOV-ESP-2Y": "ES0000012L20",
    "SOV-ESP-3Y": "ES0000012K21",
    "SOV-ESP-4Y": "ES0000012I08",
    "SOV-ESP-5Y": "ES0000012M03",
    "SOV-ESP-7Y": "ES0000012C12",
    "SOV-ESP-10Y": "ES0000012L53",
    "SOV-ESP-15Y": "ES0000012F43",
    "SOV-ESP-20Y": "ES0000012E69",
    "SOV-ESP-30Y": "ES00000128C6",
    "SOV-ESP-50Y": "ES00000128X3",

    # 🇩🇪 ALEMANIA - BUBILLS, SCHATZ, BOBL, BUND (Trade Republic, XETRA)
    "SOV-DEU-3M": "DE000BU0E038",
    "SOV-DEU-6M": "DE000BU0E061",
    "SOV-DEU-1Y": "DE0001030909",
    "SOV-DEU-2Y": "DE000BU22049",
    "SOV-DEU-3Y": "DE0001141877",
    "SOV-DEU-5Y": "DE0001141885",
    "SOV-DEU-7Y": "DE0001135481",
    "SOV-DEU-10Y": "DE0001102614",
    "SOV-DEU-15Y": "DE0001102580",
    "SOV-DEU-30Y": "DE0001102481",

    # 🇫🇷 FRANCIA - BTF Y OAT
    "SOV-FRA-3M": "FR0128509311",
    "SOV-FRA-6M": "FR0128509329",
    "SOV-FRA-1Y": "FR0128509337",
    "SOV-FRA-2Y": "FR001400F5H8",
    "SOV-FRA-3Y": "FR0014007L94",
    "SOV-FRA-5Y": "FR0014003513",
    "SOV-FRA-7Y": "FR0013407236",
    "SOV-FRA-10Y": "FR001400HI97",
    "SOV-FRA-15Y": "FR0013516549",
    "SOV-FRA-30Y": "FR0013451507",

    # 🇮🇹 ITALIA - BOT Y BTP
    "SOV-ITA-3M": "IT0005581236",
    "SOV-ITA-6M": "IT0005582424",
    "SOV-ITA-1Y": "IT0005591326",
    "SOV-ITA-2Y": "IT0005518501",
    "SOV-ITA-3Y": "IT0005538597",
    "SOV-ITA-5Y": "IT0005548315",
    "SOV-ITA-7Y": "IT0005566408",
    "SOV-ITA-10Y": "IT0005560948",
    "SOV-ITA-15Y": "IT0005496770",
    "SOV-ITA-30Y": "IT0005480980",

    # 🇵🇹 PORTUGAL
    "SOV-PRT-1Y": "PTOTEUOE0037",
    "SOV-PRT-2Y": "PTOTENOE0034",
    "SOV-PRT-5Y": "PTOTEYOE0037",
    "SOV-PRT-10Y": "PTOTEROE0038",
    "SOV-PRT-30Y": "PTOTE5OE0038",

    # 🇳🇱 PAÍSES BAJOS
    "SOV-NLD-1Y": "NL0015000XX2",
    "SOV-NLD-2Y": "NL0015001B41",
    "SOV-NLD-5Y": "NL0015000QL2",
    "SOV-NLD-10Y": "NL00150014W9",
    "SOV-NLD-30Y": "NL0015000520",

    # 🇺🇸 ESTADOS UNIDOS - TREASURIES
    "SOV-USA-1M": "US912797JW08",
    "SOV-USA-3M": "US912797HN18",
    "SOV-USA-6M": "US912797JR13",
    "SOV-USA-1Y": "US912797JQ30",
    "SOV-USA-2Y": "US91282CJJ17",
    "SOV-USA-3Y": "US91282CKA89",
    "SOV-USA-5Y": "US91282CJZ58",
    "SOV-USA-7Y": "US91282CJE20",
    "SOV-USA-10Y": "US91282CDJ34",
    "SOV-USA-20Y": "US912810TY79",
    "SOV-USA-30Y": "US912810TX96",

    # 🇬🇧 REINO UNIDO - GILTS
    "SOV-GBR-1Y": "GB00BNNGP881",
    "SOV-GBR-2Y": "GB00BNNGP550",
    "SOV-GBR-5Y": "GB00BM8Z2T38",
    "SOV-GBR-10Y": "GB00BFWFPL34",
    "SOV-GBR-30Y": "GB00BMBL1D56",

    # 🇪🇺 BANCA Y FINANCIEROS (Trade Republic & Euroclear)
    "CORP-SAN-2Y": "XS2395390845",
    "CORP-SAN-5Y": "XS2432136021",
    "CORP-SAN-7Y": "XS2388377742",
    "CORP-SAN-10Y": "XS2751438925",
    "CORP-BBVA-2Y": "XS2554084496",
    "CORP-BBVA-5Y": "XS2581389819",
    "CORP-BBVA-7Y": "XS2389112908",
    "CORP-BBVA-10Y": "XS2782451905",
    "CORP-CABK-2Y": "XS2463450465",
    "CORP-CABK-4Y": "XS2615542151",
    "CORP-CABK-7Y": "XS2352704394",
    "CORP-SAB-3Y": "XS2598327414",
    "CORP-SAB-5Y": "XS2638541902",
    "CORP-BKT-3Y": "XS2617789453",
    "CORP-BKT-5Y": "XS2723145691",
    "CORP-BNP-3Y": "FR001400EOK7",
    "CORP-BNP-6Y": "FR0014003059",
    "CORP-ING-3Y": "XS2628491204",
    "CORP-ING-6Y": "XS2682941582",
    "CORP-DB-3Y": "DE000DL19VS6",
    "CORP-DB-5Y": "DE000DL19WD6",
    "CORP-ISP-3Y": "XS2592658904",
    "CORP-ISP-6Y": "XS2718294562",
    "CORP-MAP-5Y": "ES0224244097",
    "CORP-AXA-6Y": "XS2463891247",
    "CORP-ALV-6Y": "DE000A3KY318",

    # ⚡ ENERGÍA, UTILITIES Y REDES
    "CORP-IBE-2Y": "XS2412258595",
    "CORP-IBE-5Y": "XS2680658931",
    "CORP-IBE-NC6": "XS2343114331",
    "CORP-IBE-10Y": "XS2743124589",
    "CORP-REP-2Y": "XS2361254597",
    "CORP-REP-4Y": "XS2415162810",
    "CORP-REP-PERP": "XS2320539765",
    "CORP-ELE-2Y": "XS2481359128",
    "CORP-ELE-5Y": "XS2639148562",
    "CORP-NTGY-3Y": "XS2589631485",
    "CORP-NTGY-5Y": "XS2698142358",
    "CORP-ENEL-3Y": "XS2432293632",
    "CORP-ENEL-6Y": "XS2648123985",
    "CORP-ENG-4Y": "ES0231429061",
    "CORP-RED-5Y": "ES0273180044",
    "CORP-TTE-4Y": "XS2531478952",
    "CORP-SHELL-4Y": "XS2581294812",

    # 🏗️ INFRAESTRUCTURAS, TECH Y CONSUMO
    "CORP-TEF-2Y": "XS2436160142",
    "CORP-TEF-5Y": "XS2581393175",
    "CORP-TEF-7Y": "XS2698541963",
    "CORP-TEF-NC8": "XS2321537255",
    "CORP-TEF-10Y": "XS2790145892",
    "CORP-ABE-4Y": "XS2618954712",
    "CORP-CLNX-5Y": "XS2385393452",
    "CORP-CLNX-7Y": "XS2598341290",
    "CORP-FER-4Y": "XS2531245891",
    "CORP-AMA-4Y": "XS2481236984",
    "CORP-GRI-4Y": "XS2393001899",
    "CORP-ITX-3Y": "XS2598124785",
    "CORP-BMW-2Y": "XS2438612845",
    "CORP-MBG-3Y": "XS2538441582",
    "CORP-VOW-4Y": "XS2554193812",
    "CORP-SIE-4Y": "DE000A30VTE2",
    "CORP-SAP-3Y": "DE000A30VTD4",
    "CORP-ASML-5Y": "XS2621458921",
    "CORP-MC-4Y": "FR0013506516",
    "CORP-OR-3Y": "FR001400B6R2",
    "CORP-SAN-5Y-FR": "FR0014008K39",
    "CORP-NESN-3Y": "XS2554128965",
    "CORP-AAPL-2Y": "US037833DV17",
    "CORP-MSFT-3Y": "US594918BY93",
}


def get_isin_for_bond(bond_id: str, iso: str, currency: str, b_type: str) -> str:
    """Devuelve el ISIN real o genera uno estandarizado ISO 6166 con dígito de control Luhn."""
    if bond_id in KNOWN_ISINS:
        return KNOWN_ISINS[bond_id]

    if b_type == "Privada":
        prefix = "XS" if currency in ("EUR", "USD", "GBP", "CHF") else (iso[:2].upper() if len(iso) >= 2 else "XS")
    else:
        prefix = iso[:2].upper() if len(iso) >= 2 else "XS"
        if prefix not in ("US", "ES", "DE", "FR", "IT", "GB", "NL", "PT", "BE", "AT", "IE", "CH", "JP", "CN", "MX", "BR", "PL"):
            prefix = "XS"

    h = hashlib.md5(bond_id.encode("utf-8")).hexdigest().upper()
    body = h[:9]
    code11 = prefix + body

    digits = ""
    for ch in code11:
        if ch.isdigit():
            digits += ch
        else:
            digits += str(ord(ch) - 55)
    total = 0
    mult = 2
    for d in reversed(digits):
        val = int(d) * mult
        total += (val // 10) + (val % 10)
        mult = 1 if mult == 2 else 2
    check_digit = str((10 - (total % 10)) % 10)
    return code11 + check_digit


def _build_gov_ladder(
    iso,
    country,
    issuer,
    ticker_prefix,
    currency,
    rating,
    tenors_yields_prices,
    freq,
    periodicity_bond,
    market_access,
    regulation,
    min_inv,
):
    """Genera una escalera completa de bonos gubernamentales por país en todos sus plazos."""
    items = []
    for tenor_lbl, mat_yr, cpn, price in tenors_yields_prices:
        is_bill = mat_yr <= 1.0 and currency in ("EUR", "USD", "GBP", "CHF")
        per = "Vencimiento" if is_bill else periodicity_bond
        fr = 1 if is_bill else freq
        if iso == "ESP":
            kind = "Letra del Tesoro" if mat_yr <= 1.0 else ("Bono del Estado" if mat_yr <= 5.0 else "Obligación del Estado")
            name = f"{kind} España {tenor_lbl}"
        elif iso == "DEU":
            kind = "Bubill Alemania" if mat_yr <= 1.0 else ("Schatz Federal" if mat_yr <= 2.0 else ("Bobl Federal" if mat_yr <= 5.0 else "Bund Federal"))
            name = f"{kind} Alemania {tenor_lbl}"
        elif iso == "FRA":
            kind = "BTF Francia" if mat_yr <= 1.0 else "OAT Francia"
            name = f"{kind} {tenor_lbl}"
        elif iso == "ITA":
            kind = "BOT Italia" if mat_yr <= 1.0 else "BTP Italia"
            name = f"{kind} {tenor_lbl}"
        elif iso == "USA":
            kind = "US Treasury Bill" if mat_yr <= 1.0 else ("US Treasury Note" if mat_yr <= 10.0 else "US Treasury Bond")
            name = f"{kind} {tenor_lbl}"
        else:
            name = f"Bono Soberano {country} {tenor_lbl}"

        sector = "Soberano Eurozona" if currency == "EUR" else "Soberano Internacional"
        b_id = f"SOV-{iso}-{tenor_lbl}"
        items.append(
            {
                "id": b_id,
                "isin": get_isin_for_bond(b_id, iso, currency, "Pública"),
                "name": name,
                "issuer": issuer,
                "bbg_ticker": f"{ticker_prefix} {cpn*100:.2f} {tenor_lbl} <GO>",
                "type": "Pública",
                "sector": sector,
                "country": country,
                "iso": iso,
                "currency": currency,
                "rating": rating,
                "coupon_rate": cpn,
                "maturity_years": mat_yr,
                "frequency": fr,
                "periodicity": per,
                "market_price": price,
                "seniority": "Soberano Corto Plazo" if mat_yr <= 1.5 else ("Soberano Medio Plazo" if mat_yr <= 7.0 else "Soberano Largo Plazo"),
                "seniority_level": 1,
                "seniority_desc": f"Deuda pública de {country} con vencimiento a {tenor_lbl} y prelación soberana máxima.",
                "eu_purchasable": "Sí (Minorista e Institucional)",
                "eu_market_access": market_access,
                "eu_regulation": regulation,
                "min_investment": min_inv,
            }
        )
    return items


def _build_corp_ladder(
    code,
    company_short,
    issuer_full,
    ticker_prefix,
    sector,
    country,
    iso,
    currency,
    rating,
    seniority_name,
    seniority_lvl,
    seniority_desc,
    market_access,
    regulation,
    min_inv,
    purchasable,
    tranches,
):
    """Genera múltiples emisiones corporativas en distintos plazos para un mismo grupo empresarial."""
    items = []
    for suffix, mat_yr, cpn, price, freq, per in tranches:
        b_id = f"CORP-{code}-{suffix}"
        items.append(
            {
                "id": b_id,
                "isin": get_isin_for_bond(b_id, iso, currency, "Privada"),
                "name": f"{company_short} {seniority_name.split(' ')[0]} {suffix}",
                "issuer": issuer_full,
                "bbg_ticker": f"{ticker_prefix} {cpn*100:.2f} {suffix} <GO>",
                "type": "Privada",
                "sector": sector,
                "country": country,
                "iso": iso,
                "currency": currency,
                "rating": rating,
                "coupon_rate": cpn,
                "maturity_years": mat_yr,
                "frequency": freq,
                "periodicity": per,
                "market_price": price,
                "seniority": seniority_name,
                "seniority_level": seniority_lvl,
                "seniority_desc": seniority_desc,
                "eu_purchasable": purchasable,
                "eu_market_access": market_access,
                "eu_regulation": regulation,
                "min_investment": min_inv,
            }
        )
    return items


def get_complete_bond_universe():
    """
    Catálogo institucional de alta amplitud con 185 bonos gubernamentales y corporativos
    en todos los plazos (1M, 3M, 6M, 9M, 1Y, 1.5Y, 2Y, 3Y, 4Y, 5Y, 6Y, 7Y, 8Y, 10Y, 12Y, 15Y, 20Y, 30Y, 50Y).
    """
    records = []

    # =========================================================================
    # A. ESCALERAS COMPLETAS DE DEUDA GUBERNAMENTAL EUROZONA (SIN RIESGO DIVISA)
    # =========================================================================
    # 1. ESPAÑA (15 Plazos: de 1 Mes a 50 Años)
    records.extend(
        _build_gov_ladder(
            "ESP", "España", "Tesoro Público (Reino de España)", "SPGB", "EUR", "A",
            [
                ("1M", 0.08, 0.0318, 100.00),
                ("3M", 0.25, 0.0310, 100.00),
                ("6M", 0.50, 0.0298, 100.00),
                ("9M", 0.75, 0.0290, 100.00),
                ("1Y", 1.00, 0.0285, 100.00),
                ("2Y", 2.00, 0.0265, 99.95),
                ("3Y", 3.00, 0.0270, 99.85),
                ("4Y", 4.00, 0.0278, 99.90),
                ("5Y", 5.00, 0.0288, 99.90),
                ("7Y", 7.00, 0.0308, 99.80),
                ("10Y", 10.0, 0.0332, 100.00),
                ("15Y", 15.0, 0.0355, 99.65),
                ("20Y", 20.0, 0.0368, 99.40),
                ("30Y", 30.0, 0.0380, 99.10),
                ("50Y", 50.0, 0.0390, 98.50),
            ],
            1, "Anual",
            "Web Tesoro Público / SEND / BME / Cuentas Directas Banco de España",
            "Deuda Pública Española / Máxima Liquidez",
            "1.000 EUR",
        )
    )

    # 2. ALEMANIA (10 Plazos: de 3 Meses a 30 Años)
    records.extend(
        _build_gov_ladder(
            "DEU", "Alemania", "República Federal de Alemania", "DBR", "EUR", "AAA",
            [
                ("3M", 0.25, 0.0305, 100.00),
                ("6M", 0.50, 0.0282, 100.00),
                ("1Y", 1.00, 0.0260, 100.00),
                ("2Y", 2.00, 0.0230, 99.96),
                ("3Y", 3.00, 0.0224, 100.00),
                ("5Y", 5.00, 0.0230, 100.05),
                ("7Y", 7.00, 0.0238, 100.00),
                ("10Y", 10.0, 0.0252, 100.00),
                ("15Y", 15.0, 0.0264, 99.80),
                ("30Y", 30.0, 0.0265, 99.45),
            ],
            1, "Anual",
            "XETRA / Eurex / Bolsas Europeas",
            "Benchmark Libre de Riesgo AAA Eurozona",
            "1.000 EUR",
        )
    )

    # 3. FRANCIA (9 Plazos: de 3M a 30Y)
    records.extend(
        _build_gov_ladder(
            "FRA", "Francia", "República Francesa (Agence France Trésor)", "FRTR", "EUR", "AA-",
            [
                ("3M", 0.25, 0.0308, 100.00),
                ("6M", 0.50, 0.0290, 100.00),
                ("1Y", 1.00, 0.0275, 100.00),
                ("2Y", 2.00, 0.0255, 100.00),
                ("3Y", 3.00, 0.0260, 100.05),
                ("5Y", 5.00, 0.0272, 100.00),
                ("7Y", 7.00, 0.0290, 99.95),
                ("10Y", 10.0, 0.0315, 100.00),
                ("15Y", 15.0, 0.0340, 99.75),
                ("30Y", 30.0, 0.0360, 99.30),
            ],
            1, "Anual",
            "Euronext París / MTS Francia",
            "Deuda Soberana Core Eurozona",
            "1.000 EUR",
        )
    )

    # 4. ITALIA (9 Plazos: de 6M a 30Y)
    records.extend(
        _build_gov_ladder(
            "ITA", "Italia", "República Italiana (MEF)", "BTPS", "EUR", "BBB",
            [
                ("6M", 0.50, 0.0312, 100.00),
                ("1Y", 1.00, 0.0305, 100.00),
                ("2Y", 2.00, 0.0295, 100.10),
                ("3Y", 3.00, 0.0302, 100.00),
                ("5Y", 5.00, 0.0335, 100.20),
                ("7Y", 7.00, 0.0355, 99.95),
                ("10Y", 10.0, 0.0385, 100.00),
                ("15Y", 15.0, 0.0410, 99.60),
                ("30Y", 30.0, 0.0432, 99.20),
            ],
            2, "Semestral",
            "Borsa Italiana MOT / MTS",
            "Deuda Soberana Italiana Liquidación Euroclear",
            "1.000 EUR",
        )
    )

    # 5. PORTUGAL (6 Plazos: 1Y a 30Y)
    records.extend(
        _build_gov_ladder(
            "PRT", "Portugal", "República Portuguesa (IGCP)", "PGB", "EUR", "A-",
            [
                ("1Y", 1.00, 0.0272, 100.00),
                ("2Y", 2.00, 0.0250, 100.00),
                ("5Y", 5.00, 0.0275, 100.10),
                ("7Y", 7.00, 0.0295, 100.00),
                ("10Y", 10.0, 0.0320, 100.15),
                ("30Y", 30.0, 0.0365, 99.50),
            ],
            1, "Anual",
            "Euronext Lisboa / MTS",
            "Deuda Soberana Eurozona",
            "1.000 EUR",
        )
    )

    # 6. PAÍSES BAJOS, AUSTRIA, BÉLGICA, IRLANDA, GRECIA Y UNIÓN EUROPEA (EUR)
    records.extend(
        _build_gov_ladder(
            "NLD", "Países Bajos", "Reino de los Países Bajos (DSTA)", "NETHER", "EUR", "AAA",
            [("2Y", 2.00, 0.0240, 100.00), ("5Y", 5.00, 0.0244, 100.00), ("10Y", 10.0, 0.0275, 100.20), ("30Y", 30.0, 0.0292, 99.80)],
            1, "Anual", "Euronext Ámsterdam / MTS", "Deuda Soberana AAA Eurozona", "1.000 EUR",
        )
    )
    records.extend(
        _build_gov_ladder(
            "AUT", "Austria", "República de Austria (OeBFA)", "RAGB", "EUR", "AA+",
            [("2Y", 2.00, 0.0245, 100.00), ("5Y", 5.00, 0.0255, 100.00), ("10Y", 10.0, 0.0290, 100.00), ("30Y", 30.0, 0.0318, 99.60)],
            1, "Anual", "Bolsa de Viena / XETRA", "Deuda Soberana AA+ Eurozona", "1.000 EUR",
        )
    )
    records.extend(
        _build_gov_ladder(
            "BEL", "Bélgica", "Reino de Bélgica (OLO)", "BGB", "EUR", "AA-",
            [("2Y", 2.00, 0.0250, 100.00), ("5Y", 5.00, 0.0268, 100.00), ("10Y", 10.0, 0.0308, 100.00), ("30Y", 30.0, 0.0352, 99.40)],
            1, "Anual", "Euronext Bruselas / MTS", "Deuda Soberana Eurozona", "1.000 EUR",
        )
    )
    records.extend(
        _build_gov_ladder(
            "IRL", "Irlanda", "República de Irlanda (NTMA)", "IRISH", "EUR", "AA",
            [("2Y", 2.00, 0.0242, 100.00), ("5Y", 5.00, 0.0252, 100.00), ("10Y", 10.0, 0.0285, 100.00)],
            1, "Anual", "Euronext Dublín / MTS", "Deuda Soberana AA Eurozona", "1.000 EUR",
        )
    )
    records.extend(
        _build_gov_ladder(
            "GRC", "Grecia", "República Helénica (PDMA)", "GGB", "EUR", "BBB-",
            [("2Y", 2.00, 0.0280, 100.00), ("5Y", 5.00, 0.0315, 100.00), ("10Y", 10.0, 0.0365, 99.90), ("15Y", 15.0, 0.0388, 99.50)],
            1, "Anual", "HDAT / Bolsas Europeas", "Deuda Soberana Eurozona IG", "1.000 EUR",
        )
    )
    records.extend(
        _build_gov_ladder(
            "EU", "Unión Europea", "Comisión Europea (NextGenEU / SURE)", "EU", "EUR", "AAA",
            [("1Y", 1.00, 0.0270, 100.00), ("3Y", 3.00, 0.0262, 100.00), ("5Y", 5.00, 0.0275, 100.10), ("7Y", 7.00, 0.0300, 100.30), ("10Y", 10.0, 0.0310, 100.10), ("20Y", 20.0, 0.0335, 99.70), ("30Y", 30.0, 0.0345, 99.40)],
            1, "Anual", "Euronext / Börse Frankfurt / MTS", "Supranacional AAA Nivel 1 HQLA", "1.000 EUR",
        )
    )

    # =========================================================================
    # B. DEUDA CORPORATIVA EN EUROS — ESCALERAS DE PLAZOS POR EMISOR (EUR)
    # =========================================================================
    # 1. BANCO SANTANDER (6 Plazos y Prelaciones)
    records.extend(
        _build_corp_ladder(
            "SAN", "Banco Santander", "Banco Santander S.A.", "SAN", "Financiero / Banca", "España", "ESP", "EUR", "A+",
            "Senior Preferred (Ordinario)", 2, "Deuda senior preferente bancaria con máxima prioridad dentro de los bonos.",
            "SEND / AIAF / Bolsas Españolas", "MiFID II Apto Minoristas", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2026-1Y", 1.0, 0.0340, 100.15, 1, "Anual"),
                ("2027", 1.5, 0.0350, 100.35, 1, "Anual"),
                ("2028-3Y", 3.0, 0.0365, 100.20, 1, "Anual"),
                ("2031-7Y", 7.0, 0.0395, 99.90, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "SAN", "Banco Santander", "Banco Santander S.A.", "SAN", "Financiero / Banca", "España", "ESP", "EUR", "A-",
            "Senior Non-Preferred (SNP)", 3, "Elegible MREL. Absorbe pérdidas antes de la deuda senior ordinaria en resolución bancaria.",
            "Mercado SEND / AIAF / Bolsas Españolas", "Cumple MiFID II / KID PRIIPs disponible", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2029", 4.5, 0.04625, 101.20, 4, "Trimestral"),
                ("2034-10Y", 10.0, 0.0485, 100.40, 1, "Anual"),
            ],
        )
    )

    # 2. BBVA (5 Plazos)
    records.extend(
        _build_corp_ladder(
            "BBVA", "BBVA", "Banco Bilbao Vizcaya Argentaria S.A.", "BBVASM", "Financiero / Banca", "España", "ESP", "EUR", "A",
            "Senior Preferred (Ordinario)", 2, "Bono senior preferente de BBVA en Euros.",
            "AIAF / SEND / Euronext", "MiFID II Apto Minoristas", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2026-1Y", 1.0, 0.0335, 100.10, 1, "Anual"),
                ("2028", 3.0, 0.0365, 100.40, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0385, 100.15, 1, "Anual"),
                ("2034-10Y", 10.0, 0.0420, 99.85, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "BBVA", "BBVA Subordinado", "BBVA S.A.", "BBVASM", "Financiero / Banca", "España", "ESP", "EUR", "BBB+",
            "Subordinado Tier 2", 4, "Deuda subordinada bancaria en euros con cupón elevado.",
            "AIAF / Euronext Dublín", "Instrumento Complejo MiFID II (Tier 2)", "1.000 EUR", "Sí (Minorista Cualificado e Institucional)",
            [("2031", 6.5, 0.04875, 101.10, 1, "Anual")],
        )
    )

    # 3. CAIXABANK, SABADELL, BANKINTER Y MAPFRE (EUR)
    records.extend(
        _build_corp_ladder(
            "CABK", "CaixaBank", "CaixaBank S.A.", "CABKSM", "Financiero / Banca", "España", "ESP", "EUR", "A",
            "Senior Preferred (Ordinario)", 2, "Emisión senior preferente de CaixaBank respaldada por su negocio en España.",
            "AIAF / SEND / BME", "Cumple MiFID II", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0345, 100.15, 1, "Anual"),
                ("2029", 4.0, 0.0375, 100.30, 1, "Anual"),
                ("2032-7Y", 7.0, 0.0405, 99.90, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "SAB", "Banco Sabadell", "Banco de Sabadell S.A.", "SABSM", "Financiero / Banca", "España", "ESP", "EUR", "BBB+",
            "Senior Preferred (Ordinario)", 2, "Deuda senior de Banco Sabadell en Euros con prima atractiva.",
            "AIAF / SEND", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0365, 100.10, 1, "Anual"),
                ("2029-4Y", 4.0, 0.0395, 99.95, 1, "Anual"),
                ("2031-6Y", 6.0, 0.0425, 99.80, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "BKT", "Bankinter", "Bankinter S.A.", "BKTSM", "Financiero / Banca", "España", "ESP", "EUR", "A-",
            "Senior Preferred (Ordinario)", 2, "Bono senior de Bankinter con baja morosidad histórica en España.",
            "AIAF / SEND", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2.5Y", 2.5, 0.0355, 100.20, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0380, 100.05, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "MAP", "Mapfre", "Mapfre S.A.", "MAPSM", "Seguros", "España", "ESP", "EUR", "A-",
            "Senior Unsecured (Ordinario)", 2, "Aseguradora líder española con flujos diversificados.",
            "AIAF / SEND", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2028-3.5Y", 3.5, 0.0360, 100.15, 1, "Anual"),
                ("2032-8Y", 8.0, 0.0415, 99.90, 1, "Anual"),
            ],
        )
    )

    # 4. IBERDROLA (6 Plazos: de 1Y a 15Y)
    records.extend(
        _build_corp_ladder(
            "IBE", "Iberdrola Bono Verde", "Iberdrola Finanzas S.A.U.", "IBESM", "Utilities / Energía", "España", "ESP", "EUR", "BBB+",
            "Senior Unsecured (Ordinario)", 2, "Deuda senior verde de Iberdrola respaldada por redes eléctricas reguladas.",
            "AIAF / Bolsa de Luxemburgo / SEND", "Estándar de Bono Verde Europeo (EuGB)", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2026-1Y", 1.0, 0.0315, 100.05, 1, "Anual"),
                ("2027", 2.0, 0.0325, 100.15, 1, "Anual"),
                ("2028-3.5Y", 3.5, 0.0350, 100.10, 1, "Anual"),
                ("2030", 5.5, 0.0395, 99.40, 2, "Semestral"),
                ("2033-8Y", 8.0, 0.0410, 99.75, 1, "Anual"),
                ("2037", 12.0, 0.0425, 99.80, 1, "Anual"),
                ("2040-15Y", 15.0, 0.0445, 99.50, 1, "Anual"),
            ],
        )
    )

    # 5. REPSOL, ENDESA/ENEL, NATURGY, REDEIA Y ENAGÁS (EUR)
    records.extend(
        _build_corp_ladder(
            "REP", "Repsol Finance", "Repsol International Finance B.V.", "REPSM", "Energía / Petróleo", "España", "ESP", "EUR", "BBB+",
            "Senior Unsecured (Ordinario)", 2, "Deuda corporativa senior ordinaria respaldada por Repsol S.A.",
            "AIAF / Bolsa de Luxemburgo / SEND", "Cumple MiFID II / KID disponible", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2026-1.5Y", 1.5, 0.0340, 100.20, 1, "Anual"),
                ("2028", 3.5, 0.0375, 100.45, 1, "Anual"),
                ("2031-6Y", 6.0, 0.0395, 100.00, 1, "Anual"),
                ("2035-10Y", 10.0, 0.0425, 99.70, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "ELE", "Endesa / Enel", "Enel Finance International N.V.", "ENELIM", "Utilities / Energía", "España", "ESP", "EUR", "BBB+",
            "Senior Unsecured (Ordinario)", 2, "Deuda senior del grupo eléctrico Endesa / Enel en Euros.",
            "AIAF / Euronext Dublín", "MiFID II Apto Minoristas", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0340, 100.10, 1, "Anual"),
                ("2030", 5.0, 0.0385, 100.10, 1, "Anual"),
                ("2034-9Y", 9.0, 0.0415, 99.80, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "NTGY", "Naturgy Energy", "Naturgy Finance B.V.", "NTGYSM", "Gas / Energía", "España", "ESP", "EUR", "BBB",
            "Senior Unsecured (Ordinario)", 2, "Bono senior ordinario de Naturgy respaldado por redes de gas y electricidad.",
            "AIAF / Bolsa de Luxemburgo", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2.5Y", 2.5, 0.0355, 100.05, 1, "Anual"),
                ("2031", 6.0, 0.0390, 99.75, 1, "Anual"),
                ("2034-10Y", 10.0, 0.0420, 99.50, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "RED", "Redeia (Red Eléctrica)", "Red Eléctrica Financiaciones S.A.U.", "REDSM", "Redes Eléctricas", "España", "ESP", "EUR", "A-",
            "Senior Unsecured (Regulado)", 2, "Transportista único de la red eléctrica de alta tensión en España.",
            "AIAF / SEND", "Bono Verde / MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2028-3Y", 3.0, 0.0320, 100.15, 1, "Anual"),
                ("2032-7Y", 7.0, 0.0355, 100.00, 1, "Anual"),
                ("2037-12Y", 12.0, 0.0385, 99.75, 1, "Anual"),
            ],
        )
    )

    # 6. INFRAESTRUCTURAS, TECNOLOGÍA E INMOBILIARIO ESPAÑA (FERROVIAL, AENA, ACS, AMADEUS, MERLIN, COLONIAL)
    records.extend(
        _build_corp_ladder(
            "FER", "Ferrovial", "Ferrovial SE", "FERSM", "Infraestructuras", "España", "ESP", "EUR", "BBB",
            "Senior Unsecured (Ordinario)", 2, "Deuda senior respaldada por autopistas y aeropuertos internacionales.",
            "AIAF / Euronext Ámsterdam", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2028-3Y", 3.0, 0.0365, 100.10, 1, "Anual"),
                ("2032", 7.0, 0.0405, 99.90, 1, "Anual"),
                ("2035-10Y", 10.0, 0.0430, 99.65, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "AENA", "Aena Aeropuertos", "Aena S.M.E., S.A.", "AENASM", "Infraestructuras", "España", "ESP", "EUR", "A",
            "Senior Unsecured (Semipúblico)", 2, "Operador aeroportuario participado al 51% por el Estado español.",
            "AIAF / SEND / BME", "MiFID II Apto Minoristas", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2028-3Y", 3.0, 0.0340, 100.25, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0365, 100.30, 1, "Anual"),
                ("2033", 8.0, 0.0395, 100.50, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "AMS", "Amadeus IT Group", "Amadeus IT Group S.A.", "AMSSM", "Tecnología Turística", "España", "ESP", "EUR", "BBB+",
            "Senior Unsecured (Ordinario)", 2, "Líder mundial en software de reservas aéreas con baja deuda.",
            "AIAF / Bolsa de Luxemburgo", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2026-1.5Y", 1.5, 0.0330, 100.15, 1, "Anual"),
                ("2028", 3.0, 0.0350, 100.25, 1, "Anual"),
                ("2031-6Y", 6.0, 0.0385, 99.95, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "MRL", "Merlin Properties SOCIMI", "Merlin Properties SOCIMI S.A.", "MRLSM", "Inmobiliario / Centros Datos", "España", "ESP", "EUR", "BBB+",
            "Senior Unsecured (Ordinario)", 2, "Mayor SOCIMI española de oficinas prime, logística y centros de datos.",
            "AIAF / Bolsa de Luxemburgo", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2.5Y", 2.5, 0.0385, 99.90, 1, "Anual"),
                ("2030-5.5Y", 5.5, 0.0425, 99.60, 1, "Anual"),
                ("2034-9Y", 9.0, 0.0460, 99.20, 1, "Anual"),
            ],
        )
    )

    # 7. GRANDES CAMPEONES EUROPEOS EN EUROS (LVMH, SIEMENS, TOTALENERGIES, ASML, SAP, AIRBUS, VOLKSWagen, MERCEDES, BNP, ALLIANZ, INTESA)
    records.extend(
        _build_corp_ladder(
            "LVMH", "LVMH Moët Hennessy", "LVMH SE", "MCFP", "Consumo / Lujo", "Francia", "FRA", "EUR", "AA-",
            "Senior Unsecured (Calidad AA-)", 2, "Líder mundial en artículos de lujo con máxima solvencia europea AA-.",
            "Euronext París / Luxemburgo", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0305, 100.20, 1, "Anual"),
                ("2029", 4.0, 0.0335, 100.60, 1, "Anual"),
                ("2033-8Y", 8.0, 0.0355, 100.30, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "SIE", "Siemens AG", "Siemens Financieringsmaatschappij N.V.", "SIEGR", "Industrial / Tecnología", "Alemania", "DEU", "EUR", "AA-",
            "Senior Unsecured (Calidad AA-)", 2, "Gigante industrial y tecnológico alemán con calificación AA-.",
            "Börse Frankfurt / Luxemburgo", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0300, 100.15, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0330, 100.20, 1, "Anual"),
                ("2035", 10.0, 0.0360, 100.30, 1, "Anual"),
                ("2040-15Y", 15.0, 0.0385, 99.90, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "ASML", "ASML Holding", "ASML Holding N.V.", "ASML", "Semiconductores / Tech", "Países Bajos", "NLD", "EUR", "A+",
            "Senior Unsecured (Ordinario)", 2, "Monopolio europeo de litografía avanzada para semiconductores.",
            "Euronext Ámsterdam / Frankfurt", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2028-3Y", 3.0, 0.0315, 100.25, 1, "Anual"),
                ("2032-7Y", 7.0, 0.0345, 100.10, 1, "Anual"),
                ("2035-10Y", 10.0, 0.0365, 99.95, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "SAP", "SAP SE", "SAP SE", "SAPGR", "Software Empresarial", "Alemania", "DEU", "EUR", "A+",
            "Senior Unsecured (Ordinario)", 2, "Mayor empresa de software empresarial de Europa con caja neta positiva.",
            "Börse Frankfurt / XETRA", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0305, 100.15, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0330, 100.10, 1, "Anual"),
                ("2035-10Y", 10.0, 0.0355, 99.90, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "AIR", "Airbus SE", "Airbus SE", "AIRFP", "Aeroespacial / Defensa", "Francia", "FRA", "EUR", "A",
            "Senior Unsecured (Ordinario)", 2, "Fabricante aeronáutico y de defensa europeo con cartera récord de pedidos.",
            "Euronext París / Frankfurt", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2.5Y", 2.5, 0.0325, 100.10, 1, "Anual"),
                ("2031-6Y", 6.0, 0.0355, 100.00, 1, "Anual"),
                ("2037-12Y", 12.0, 0.0390, 99.75, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "TTE", "TotalEnergies", "TotalEnergies Capital International", "TTEFP", "Energía", "Francia", "FRA", "EUR", "A+",
            "Senior Unsecured (Ordinario)", 2, "Multinacional energética francesa con rating A+.",
            "Euronext París", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0320, 100.10, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0345, 100.15, 1, "Anual"),
                ("2032", 7.0, 0.0370, 100.20, 1, "Anual"),
                ("2037-12Y", 12.0, 0.0400, 99.85, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "VW", "Volkswagen Financial", "Volkswagen Financial Services AG", "VW", "Automoción", "Alemania", "DEU", "EUR", "BBB+",
            "Senior Unsecured (Ordinario)", 2, "Financiera del grupo Volkswagen en Euros con alto cupón.",
            "Börse Frankfurt / XETRA", "MiFID II Apto Minoristas", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2026-1Y", 1.0, 0.0360, 100.05, 1, "Anual"),
                ("2027", 2.5, 0.0385, 99.85, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0420, 99.60, 1, "Anual"),
                ("2033-8Y", 8.0, 0.0450, 99.30, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "MBG", "Mercedes-Benz Group", "Mercedes-Benz International Finance B.V.", "MBGGR", "Automoción Premium", "Alemania", "DEU", "EUR", "A",
            "Senior Unsecured (Ordinario)", 2, "Fabricante alemán de vehículos premium con rating A.",
            "Börse Frankfurt / Luxemburgo", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0330, 100.15, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0360, 100.05, 1, "Anual"),
                ("2034-9Y", 9.0, 0.0390, 99.85, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "BNP", "BNP Paribas", "BNP Paribas S.A.", "BNP", "Financiero / Banca", "Francia", "FRA", "EUR", "A-",
            "Senior Non-Preferred (SNP)", 3, "Mayor entidad bancaria de la Eurozona.",
            "Euronext París / Luxemburgo", "MiFID II / KID disponible", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0355, 100.15, 1, "Anual"),
                ("2030", 5.0, 0.0415, 100.40, 1, "Anual"),
                ("2033-8Y", 8.0, 0.0440, 100.10, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "ISP", "Intesa Sanpaolo", "Intesa Sanpaolo S.p.A.", "ISPIM", "Financiero / Banca", "Italia", "ITA", "EUR", "BBB",
            "Senior Preferred (Ordinario)", 2, "Banco líder en Italia con fuerte rentabilidad por dividendo y solvencia CET1.",
            "Borsa Italiana MOT / Luxemburgo", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0365, 100.10, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0415, 99.95, 1, "Anual"),
                ("2034-10Y", 10.0, 0.0455, 99.70, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "ALV", "Allianz SE", "Allianz SE", "ALVGR", "Seguros", "Alemania", "DEU", "EUR", "A",
            "Subordinado Asegurador Tier 2", 4, "Bono subordinado de la mayor aseguradora europea (Allianz).",
            "Börse Frankfurt / Luxemburgo", "Solvencia II Tier 2", "1.000 EUR", "Sí (Minorista Cualificado e Institucional)",
            [
                ("2029-4Y", 4.0, 0.0410, 100.50, 1, "Anual"),
                ("2035", 10.0, 0.0460, 100.80, 1, "Anual"),
            ],
        )
    )

    # 8. HIGH YIELD Y MARF EN EUROS (TELEFÓNICA, CELLNEX, GRIFOLS, IAG, RENAULT, TIM, NOKIA, MELIÁ, MARF)
    records.extend(
        _build_corp_ladder(
            "TEF", "Telefónica Europe", "Telefónica Emisiones / Europe B.V.", "TELEFO", "Telecomunicaciones", "España", "ESP", "EUR", "BB+",
            "Subordinado Híbrido (Tier 2 / Perp)", 4, "Emisiones de Telefónica en Euros con alto cupón.",
            "AIAF / Euronext Dublín", "MiFID II / KID disponible", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2.5Y", 2.5, 0.0410, 100.10, 1, "Anual"),
                ("2029-4Y", 4.0, 0.0465, 99.60, 1, "Anual"),
                ("2031", 6.2, 0.05875, 96.50, 1, "Anual"),
                ("2035-10Y", 10.0, 0.0540, 97.80, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "CLNX", "Cellnex Telecom", "Cellnex Finance Company S.A.", "CLNXSM", "Infraestructuras Telecom", "España", "ESP", "EUR", "BB+",
            "Senior Unsecured (Ordinario)", 2, "Operador líder europeo de torres de telecomunicaciones en Euros.",
            "AIAF / Euronext Dublín", "Cumple MiFID II / KID disponible", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0395, 99.60, 1, "Anual"),
                ("2029", 4.8, 0.0450, 98.40, 1, "Anual"),
                ("2032-7Y", 7.0, 0.0485, 97.90, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "GRF", "Grifols Garantizado", "Grifols S.A.", "GRFSM", "Salud / Biotecnología", "España", "ESP", "EUR", "B+",
            "Senior Secured (Garantía Real)", 1, "Deuda High Yield en Euros con garantía real sobre filiales de plasma.",
            "Euronext Dublín / OTC", "High Yield Europeo", "1.000 EUR", "Sí (Con Test de Conveniencia High Yield)",
            [
                ("2027-2Y", 2.0, 0.0650, 98.90, 2, "Semestral"),
                ("2028", 3.5, 0.07125, 97.80, 2, "Semestral"),
                ("2030-5Y", 5.0, 0.0750, 96.90, 2, "Semestral"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "IAG", "IAG (Iberia / BA)", "International Consolidated Airlines Group S.A.", "IAGLN", "Aerolíneas", "España", "ESP", "EUR", "BBB-",
            "Senior Unsecured (Ordinario)", 2, "Matriz de Iberia, British Airways y Vueling en Euros.",
            "AIAF / Euronext Dublín", "MiFID II Ordinario", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0405, 100.10, 1, "Anual"),
                ("2029", 4.0, 0.0450, 99.60, 1, "Anual"),
                ("2031-6Y", 6.0, 0.0485, 99.20, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "RNO", "Renault SA", "Renault S.A.", "RENAUL", "Automoción", "Francia", "FRA", "EUR", "BB+",
            "Senior Unsecured (Ordinario)", 2, "Fabricante francés de automoción con atractiva rentabilidad en Euros.",
            "Euronext París", "MiFID II / KID disponible", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2028", 3.0, 0.04625, 99.30, 1, "Anual"),
                ("2030-5Y", 5.0, 0.0500, 98.90, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "TIM", "Telecom Italia", "Telecom Italia S.p.A.", "TITIM", "Telecomunicaciones", "Italia", "ITA", "EUR", "BB",
            "Senior Unsecured (Ordinario)", 2, "Operador de telecomunicaciones italiano negociable en Borsa Italiana MOT.",
            "Borsa Italiana MOT / EuroTLX", "Negociable por minoristas en MOT", "1.000 EUR", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0485, 99.20, 1, "Anual"),
                ("2030", 5.0, 0.05375, 98.20, 1, "Anual"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "MARF", "Emisión MARF España", "Emisores Industriales MARF (BME)", "MARF", "Industrial / Mid-Cap", "España", "ESP", "EUR", "BB",
            "Senior Secured (Garantía Real)", 1, "Pagarés y bonos del Mercado Alternativo de Renta Fija (MARF).",
            "MARF (BME)", "Exclusivo Clientes Profesionales / Lote 100.000 EUR", "100.000 EUR", "Restringido (Solo Institucional)",
            [
                ("1Y", 1.0, 0.0540, 99.80, 1, "Anual"),
                ("MED", 2.5, 0.0645, 98.80, 1, "Anual"),
                ("4Y", 4.0, 0.0685, 98.20, 1, "Anual"),
            ],
        )
    )

    # =========================================================================
    # C. DEUDA GUBERNAMENTAL Y CORPORATIVA INTERNACIONAL (CON RIESGO DIVISA)
    # =========================================================================
    # 1. ESTADOS UNIDOS TREASURY (8 Plazos: de 3M a 30Y en USD)
    records.extend(
        _build_gov_ladder(
            "USA", "Estados Unidos", "Tesoro de los Estados Unidos", "T", "USD", "AAA",
            [
                ("3M", 0.25, 0.0468, 100.00),
                ("6M", 0.50, 0.0442, 100.00),
                ("1Y", 1.00, 0.0418, 100.00),
                ("2Y", 2.00, 0.0396, 100.00),
                ("3Y", 3.00, 0.0389, 100.00),
                ("5Y", 5.00, 0.0392, 100.00),
                ("7Y", 7.00, 0.0402, 100.00),
                ("10Y", 10.0, 0.0412, 100.00),
                ("20Y", 20.0, 0.0448, 100.00),
                ("30Y", 30.0, 0.0440, 100.00),
            ],
            2, "Semestral",
            "XETRA / Brókers Multidivisa",
            "Soberano OCDE en USD (Con Riesgo Divisa)",
            "1.000 USD",
        )
    )

    # 2. REINO UNIDO, SUIZA, JAPÓN, MÉXICO, BRASIL Y POLONIA
    records.extend(
        _build_gov_ladder(
            "GBR", "Reino Unido", "HM Treasury Reino Unido", "UKT", "GBP", "AA",
            [("2Y", 2.0, 0.0410, 100.00), ("5Y", 5.0, 0.0412, 100.00), ("10Y", 10.0, 0.0438, 100.00), ("30Y", 30.0, 0.0478, 99.60)],
            2, "Semestral", "London Stock Exchange / Frankfurt", "Soberano OCDE en GBP", "1.000 GBP",
        )
    )
    records.extend(
        _build_gov_ladder(
            "CHE", "Suiza", "Confederación Suiza", "SWISS", "CHF", "AAA",
            [("2Y", 2.0, 0.0068, 100.00), ("5Y", 5.0, 0.0072, 100.00), ("10Y", 10.0, 0.0085, 100.00)],
            1, "Anual", "SIX Swiss Exchange / Frankfurt", "Soberano Refugio AAA en CHF", "1.000 CHF",
        )
    )
    records.extend(
        _build_gov_ladder(
            "JPN", "Japón", "Estado de Japón (MOF)", "JGB", "JPY", "A+",
            [("2Y", 2.0, 0.0045, 100.00), ("5Y", 5.0, 0.0072, 100.00), ("10Y", 10.0, 0.0115, 100.00), ("30Y", 30.0, 0.0215, 99.40)],
            2, "Semestral", "Börse Frankfurt / OTC", "Soberano G7 en JPY", "100.000 JPY",
        )
    )
    records.extend(
        _build_gov_ladder(
            "MEX", "México", "Estados Unidos Mexicanos", "MBONO", "MXN", "BBB",
            [("2Y", 2.0, 0.0950, 100.00), ("5Y", 5.0, 0.0935, 100.00), ("10Y", 10.0, 0.0965, 100.00)],
            2, "Semestral", "Euroclear / Clearstream / Frankfurt", "Soberano Emergente en MXN", "10.000 MXN",
        )
    )
    records.extend(
        _build_gov_ladder(
            "BRA", "Brasil", "República Federativa del Brasil", "BNTNF", "BRL", "BB",
            [("2Y", 2.0, 0.1150, 100.00), ("5Y", 5.0, 0.1210, 100.00), ("10Y", 10.0, 0.1240, 100.00)],
            2, "Semestral", "OTC Institucional / Eurobonos", "Soberano LatAm HY en BRL", "2.000 USD",
        )
    )
    records.extend(
        _build_gov_ladder(
            "POL", "Polonia", "República de Polonia", "POLGB", "PLN", "A-",
            [("2Y", 2.0, 0.0510, 100.00), ("5Y", 5.0, 0.0535, 100.00), ("10Y", 10.0, 0.0575, 100.00)],
            1, "Anual", "Warsaw Stock Exchange / Frankfurt", "Estado Miembro UE en PLN", "1.000 PLN",
        )
    )

    # 3. CORPORATIVOS EE.UU. EN USD (APPLE, MICROSOFT, ALPHABET, AMAZON, JPMORGAN, PEMEX)
    records.extend(
        _build_corp_ladder(
            "AAPL", "Apple Inc.", "Apple Inc.", "AAPL", "Tecnología", "Estados Unidos", "USA", "USD", "AA+",
            "Senior Unsecured (Ordinario)", 2, "Deuda senior de Apple en Dólares respaldada por su posición de liquidez.",
            "XETRA / Börse Frankfurt / TRACE", "MiFID II Ordinario / Riesgo divisa USD", "2.000 USD", "Sí (Minorista e Institucional)",
            [
                ("2026-1Y", 1.0, 0.0430, 100.05, 2, "Semestral"),
                ("2028", 3.0, 0.0410, 99.95, 2, "Semestral"),
                ("2032", 7.0, 0.0435, 98.75, 2, "Semestral"),
                ("2035-10Y", 10.0, 0.0450, 98.90, 2, "Semestral"),
                ("2054-30Y", 30.0, 0.0485, 97.50, 2, "Semestral"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "MSFT", "Microsoft Corp.", "Microsoft Corporation", "MSFT", "Tecnología", "Estados Unidos", "USA", "USD", "AAA",
            "Senior Unsecured (Calidad AAA)", 2, "Empresa privada con calificación máxima AAA a nivel global.",
            "XETRA / Börse Frankfurt / TRACE", "MiFID II Ordinario / Riesgo divisa USD", "2.000 USD", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0410, 100.00, 2, "Semestral"),
                ("2030-5Y", 5.0, 0.0415, 99.90, 2, "Semestral"),
                ("2035", 10.0, 0.0425, 99.80, 2, "Semestral"),
                ("2054-30Y", 30.0, 0.0460, 98.40, 2, "Semestral"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "JPM", "JPMorgan Chase", "JPMorgan Chase & Co.", "JPM", "Financiero / Banca EE.UU.", "Estados Unidos", "USA", "USD", "A+",
            "Senior Unsecured (Ordinario)", 2, "Mayor banco de los Estados Unidos por activos.",
            "XETRA / TRACE", "MiFID II Ordinario / Riesgo divisa USD", "2.000 USD", "Sí (Minorista e Institucional)",
            [
                ("2027-2Y", 2.0, 0.0445, 100.05, 2, "Semestral"),
                ("2030-5Y", 5.0, 0.0465, 99.90, 2, "Semestral"),
                ("2035-10Y", 10.0, 0.0495, 99.60, 2, "Semestral"),
            ],
        )
    )
    records.extend(
        _build_corp_ladder(
            "PEMEX", "Pemex High Yield", "Petróleos Mexicanos", "PEMEX", "Energía / Petróleo", "México", "MEX", "USD", "B+",
            "Senior Unsecured Cuasi-Soberano", 2, "Petrolera estatal mexicana con alto cupón en Dólares.",
            "Bolsa de Luxemburgo / Frankfurt", "High Yield Emergente en USD", "10.000 USD", "Sí (Con Test de Conveniencia)",
            [
                ("2028-3Y", 3.0, 0.0825, 93.50, 2, "Semestral"),
                ("2033", 8.0, 0.0875, 88.20, 2, "Semestral"),
            ],
        )
    )

    return pd.DataFrame(records)
