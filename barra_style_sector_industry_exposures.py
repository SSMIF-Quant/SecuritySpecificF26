"""
barra_vs_sp500.py
=================
Compares your portfolio's INDUSTRY, SECTOR and 24 STYLE-FACTOR exposures to the S&P 500.

How the benchmark is built
  * Industry / sector: cap-weighted weights of all S&P 500 constituents (Yahoo industry ->
    your 60 Barra industries).
  * Style: the largest UNIVERSE_SIZE S&P 500 names are used to standardize every descriptor
    (so the cap-weighted market sits at ~0), and the benchmark exposure is the cap-weighted
    average of those names' factor exposures.
  * Any S&P 500 tracker in your portfolio (VOO, SPY, IVV, SPLG) is "looked through": it is
    given the benchmark's exposures, i.e. zero active bet.

Run:   python barra_vs_sp500.py        (first run is slow; everything is cached afterwards)
Needs: pip install yfinance pandas numpy requests lxml matplotlib(optional)
"""
import io
import os
import pickle
import ssl
import time
import warnings

import numpy as np
import pandas as pd
import requests
import urllib3
import yfinance as yf

ssl._create_default_https_context = ssl._create_unverified_context
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# =====================================================================================
# 1. YAHOO INDUSTRY -> 60 BARRA INDUSTRIES
# =====================================================================================
_GROUPS = {
    "Oil and Gas Drilling": ["Oil & Gas Drilling"],
    "Oil and Gas Equipment and Services": ["Oil & Gas Equipment & Services"],
    "Integrated Oil and Gas": ["Oil & Gas Integrated"],
    "Oil and Gas Exploration and Production": ["Oil & Gas E&P"],
    "Oil and Gas Refining and Midstream": ["Oil & Gas Refining & Marketing", "Oil & Gas Midstream"],
    "Coal and Consumable Fuels": ["Thermal Coal", "Coking Coal", "Uranium"],
    "Commodity and Diversified Chemicals": ["Chemicals"],
    "Fertilizers and Agricultural Chemicals": ["Agricultural Inputs"],
    "Specialty Chemicals": ["Specialty Chemicals"],
    "Construction Materials": ["Building Materials"],
    "Containers and Packaging": ["Packaging & Containers"],
    "Aluminum and Diversified Metals": ["Aluminum", "Copper", "Other Industrial Metals & Mining"],
    "Precious Metals and Minerals": ["Gold", "Silver", "Other Precious Metals & Mining"],
    "Steel": ["Steel"],
    "Paper and Forest Products": ["Lumber & Wood Production", "Paper & Paper Products"],
    "Aerospace and Defense": ["Aerospace & Defense"],
    "Building Products, Construction and Engineering": [
        "Building Products & Equipment", "Engineering & Construction", "Infrastructure Operations"],
    "Electrical Equipment and Conglomerates": ["Electrical Equipment & Parts", "Conglomerates"],
    "Machinery": ["Farm & Heavy Construction Machinery", "Specialty Industrial Machinery",
                  "Tools & Accessories", "Metal Fabrication"],
    "Trading Companies and Distributors": ["Industrial Distribution"],
    "Commercial Services and Supplies": [
        "Security & Protection Services", "Waste Management", "Pollution & Treatment Controls",
        "Rental & Leasing Services", "Business Equipment & Supplies"],
    "Professional Services": ["Consulting Services", "Staffing & Employment Services",
                              "Specialty Business Services"],
    "Air Freight, Airlines and Infrastructure": [
        "Integrated Freight & Logistics", "Airlines", "Airports & Air Services"],
    "Marine, Railroads and Trucking": ["Marine Shipping", "Railroads", "Trucking"],
    "Auto Parts and Equipment": ["Auto Parts"],
    "Automobiles": ["Auto Manufacturers", "Recreational Vehicles"],
    "Household Durables and Leisure Products": [
        "Furnishings, Fixtures & Appliances", "Residential Construction", "Leisure"],
    "Textiles, Apparel and Luxury Goods": [
        "Apparel Manufacturing", "Footwear & Accessories", "Textile Manufacturing", "Luxury Goods"],
    "Hotels, Resorts and Cruise Lines": ["Lodging", "Travel Services"],
    "Restaurants": ["Restaurants"],
    "Casinos and Gaming": ["Resorts & Casinos", "Gambling"],
    "Media and Publishing": ["Advertising Agencies", "Broadcasting", "Publishing", "Entertainment"],
    "Interactive Media and Services": ["Internet Content & Information",
                                       "Electronic Gaming & Multimedia"],
    "Internet and Direct Marketing Retail": ["Internet Retail"],
    "Multiline and Specialty Retail": [
        "Department Stores", "Discount Stores", "Apparel Retail", "Auto & Truck Dealerships",
        "Home Improvement Retail", "Specialty Retail"],
    "Food and Staples Retailing": ["Grocery Stores", "Food Distribution", "Pharmaceutical Retailers"],
    "Food, Beverage and Tobacco": [
        "Beverages - Brewers", "Beverages - Non-Alcoholic", "Beverages - Wineries & Distilleries",
        "Confectioners", "Farm Products", "Packaged Foods", "Tobacco"],
    "Household and Personal Products": ["Household & Personal Products"],
    "Diversified Consumer Services": ["Education & Training Services", "Personal Services"],
    "Health Care Equipment and Supplies": ["Medical Devices", "Medical Instruments & Supplies"],
    "Life Sciences Tools and Health Care Tech": ["Diagnostics & Research",
                                                 "Health Information Services"],
    "Health Care Providers and Services": ["Healthcare Plans", "Medical Care Facilities",
                                           "Medical Distribution"],
    "Biotechnology": ["Biotechnology"],
    "Pharmaceuticals": ["Drug Manufacturers - General", "Drug Manufacturers - Specialty & Generic"],
    "Banks": ["Banks - Diversified", "Banks - Regional"],
    "Thrifts and Consumer Finance": ["Mortgage Finance", "Credit Services"],
    "Capital Markets": ["Asset Management", "Capital Markets", "Financial Data & Stock Exchanges"],
    "Diversified Financial Services": ["Financial Conglomerates", "Shell Companies"],
    "Insurance": ["Insurance - Diversified", "Insurance - Life", "Insurance - Property & Casualty",
                  "Insurance - Reinsurance", "Insurance - Specialty", "Insurance Brokers"],
    "Equity Real Estate Investment Trusts (REITs)": [
        "REIT - Diversified", "REIT - Healthcare Facilities", "REIT - Hotel & Motel",
        "REIT - Industrial", "REIT - Office", "REIT - Residential", "REIT - Retail",
        "REIT - Specialty"],
    "Mortgage REITs and Real Estate Management": [
        "REIT - Mortgage", "Real Estate - Development", "Real Estate - Diversified",
        "Real Estate Services"],
    "Software": ["Software - Application", "Software - Infrastructure"],
    "IT Services": ["Information Technology Services"],
    "Communications Equipment": ["Communication Equipment"],
    "Technology Hardware, Storage and Peripherals": ["Computer Hardware", "Consumer Electronics"],
    "Electronic Equipment, Instruments and Components": [
        "Electronic Components", "Electronics & Computer Distribution",
        "Scientific & Technical Instruments"],
    "Semiconductors and Semiconductor Equipment": [
        "Semiconductor Equipment & Materials", "Semiconductors", "Solar"],
    "Telecommunication Services": ["Telecom Services"],
    "Electric Utilities": ["Utilities - Regulated Electric"],
    "Gas, Water, Multi and Renewable Utilities": [
        "Utilities - Regulated Gas", "Utilities - Diversified", "Utilities - Regulated Water",
        "Utilities - Independent Power Producers", "Utilities - Renewable"],
}
assert len(_GROUPS) == 60
MORNINGSTAR_TO_60_BARRA = {m: b for b, ms in _GROUPS.items() for m in ms}
industry_uni = sorted(_GROUPS)

# =====================================================================================
# 2. STYLE FACTOR ENGINE (24 factors)
# =====================================================================================
# --------------------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------------------
MARKET_TICKER = "SPY"      # cap-weighted US market proxy
RF_TICKER = "^IRX"         # 13-week T-bill yield (annualized, in percent)
HISTORY_YEARS = 6          # needed for 756-day long-term reversal + 5y seasonality

SECTOR_ETF = {
    "technology": "XLK", "financial_services": "XLF", "healthcare": "XLV",
    "consumer_cyclical": "XLY", "communication_services": "XLC", "industrials": "XLI",
    "consumer_defensive": "XLP", "energy": "XLE", "utilities": "XLU",
    "real_estate": "XLRE", "basic_materials": "XLB",
}
REGION_ETF = {  # non-US countries -> region proxy (US stocks get 0 by construction)
    "China": "MCHI", "Japan": "EWJ", "United Kingdom": "EWU", "Canada": "EWC",
    "Germany": "EWG", "France": "EWQ", "Switzerland": "EWL", "Netherlands": "EWN",
    "Taiwan": "EWT", "India": "INDA", "Brazil": "EWZ", "Israel": "EIS", "Ireland": "EIRL",
}

# factor -> {descriptor: weight}
FACTOR_SPEC = {
    "1-day Reversal":      {"REV1": 1},
    "Beta":                {"HBETA": 1},
    "Dividend Yield":      {"DTP": 1, "DTOP": 1},
    "Downside Risk":       {"HTCR": 1, "LPM": 1, "ILPM": 1, "MLPMB": 1},
    "Earnings Quality":    {"ABS": 1, "ACF": 1, "VSAL": 1, "VERN": 1, "VCF": 1, "STDPR": 1},
    "Earnings Yield":      {"ETP": 1, "EPIBS": 1, "EM": 1},
    "Growth":              {"EGRO_LT": 1, "SGRO": 1, "EGRO": 1},
    "Industry Momentum":   {"INDMOM": 1},
    "Leverage":            {"MLEV": 1, "BLEV": 1, "DTOA": 1},
    "Liquidity":           {"STOM": 1, "STOQ": 1, "STOA": 1, "AMIHUD": 1, "PS": 1},
    "Long-Term Reversal":  {"LTRSTR": 1, "LTHALPHA": 1},
    "Management Quality":  {"AGRO": 1, "IGRO": 1, "CXGRO": 1, "CAPEX": 1},
    "Mid Capitalization":  {"NLSIZE": 1},
    "Momentum":            {"RSTR": 1},
    "Profitability":       {"ATO": 1, "GP": 1, "GM": 1, "ROA": 1, "ROE": 1},
    "Prospect":            {"SKEW": 1, "MAXDD": 1},
    "Regional Momentum":   {"REGMOM": 1},
    "Residual Volatility": {"HSIGMA": 1, "IV1M_CALL": 1, "IV1M_PUT": 1,
                            "IV3M_CALL": 1, "IV3M_PUT": 1},
    "Seasonality":         {"SEASON": 1},
    "Sentiment":           {"RR": 1, "CHGEP": 1, "CHGEPS": 1, "ATMSKEW": 1},
    "Short Interest":      {"SHORTINT": 1},
    "Short-Term Reversal": {"STREV": 1},
    "Size":                {"LNCAP": 1},
    "Value":               {"BTOP": 1, "STOP": 1, "CFOP": 1},
}
ALL_DESCRIPTORS = [d for spec in FACTOR_SPEC.values() for d in spec]


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------
def _f(x):
    try:
        v = float(x)
        return v if np.isfinite(v) else np.nan
    except (TypeError, ValueError):
        return np.nan


def _div(a, b):
    a, b = _f(a), _f(b)
    if np.isnan(a) or np.isnan(b) or b == 0:
        return np.nan
    return a / b


def _try_df(fn):
    try:
        df = fn()
        return df if isinstance(df, pd.DataFrame) else pd.DataFrame()
    except Exception:
        return pd.DataFrame()


def _series(df, labels):
    """First matching statement row as a date-sorted float Series (oldest -> newest)."""
    if df is None or df.empty:
        return pd.Series(dtype=float)
    for lab in labels:
        if lab in df.index:
            s = pd.to_numeric(df.loc[lab], errors="coerce").dropna()
            s.index = pd.to_datetime(s.index)
            return s.sort_index()
    return pd.Series(dtype=float)


def _last(s, k=1):
    return float(s.iloc[-k]) if len(s) >= k else np.nan


def _ratio_latest(num, den):
    d = pd.concat([num, den], axis=1, keys=["n", "d"]).dropna()
    if d.empty:
        return np.nan
    return _div(d["n"].iloc[-1], d["d"].iloc[-1])


def _norm_slope(s):
    """OLS slope of the series on time, divided by mean |level| (needs >= 3 points)."""
    s = s.dropna()
    if len(s) < 3:
        return np.nan
    slope = np.polyfit(np.arange(len(s)), s.values, 1)[0]
    denom = np.abs(s.values).mean()
    return slope / denom if denom > 0 else np.nan


def _variability(s):
    s = s.dropna()
    if len(s) < 3:
        return np.nan
    m = abs(s.mean())
    return s.std(ddof=1) / m if m > 0 else np.nan


def _cell(df, row, col):
    try:
        return _f(df.loc[row, col])
    except Exception:
        return np.nan


def _norm_sector(s):
    if not s or not isinstance(s, str):
        return None
    s = s.strip().lower().replace("-", "_").replace(" ", "_")
    return "real_estate" if s == "realestate" else s


def _ew_weights(n, half_life):
    """Exponential weights, oldest -> newest, newest weighted most, sum to 1."""
    w = 0.5 ** (np.arange(n)[::-1] / half_life)
    return w / w.sum()


def _wls(y, x, w):
    """Weighted regression y = a + b x (weights sum to 1). Returns (alpha, beta)."""
    xm, ym = np.sum(w * x), np.sum(w * y)
    var = np.sum(w * (x - xm) ** 2)
    if var <= 0:
        return np.nan, np.nan
    b = np.sum(w * (x - xm) * (y - ym)) / var
    return ym - b * xm, b


def _monthly_returns(px):
    px = px.dropna()
    m = px.groupby(px.index.to_period("M")).last()
    return m.pct_change().dropna()


def _seasonality(px_i, px_m, asof, years=5):
    d = (_monthly_returns(px_i) - _monthly_returns(px_m)).dropna()
    target = asof.month % 12 + 1                  # upcoming calendar month
    d = d[d.index < asof.to_period("M")]          # drop the current partial month
    d = d[d.index.month == target].tail(years)
    return float(d.mean()) if len(d) >= 3 else np.nan


def _atm_iv(tk, price, target_days):
    """(call IV, put IV) at the strike nearest the money, expiry nearest target_days."""
    try:
        exps = tk.options
        if not exps:
            return np.nan, np.nan
        today = pd.Timestamp.today().normalize()
        days = np.array([(pd.Timestamp(e) - today).days for e in exps])
        valid = np.where(days >= 7)[0]
        if len(valid) == 0:
            return np.nan, np.nan
        i = valid[np.argmin(np.abs(days[valid] - target_days))]
        ch = tk.option_chain(exps[i])

        def pick(df):
            if df is None or df.empty:
                return np.nan
            j = (df["strike"] - price).abs().idxmin()
            iv = _f(df.loc[j, "impliedVolatility"])
            return iv if iv > 0.01 else np.nan

        return pick(ch.calls), pick(ch.puts)
    except Exception:
        return np.nan, np.nan


# --------------------------------------------------------------------------------------
# Price-based descriptors
# --------------------------------------------------------------------------------------
def _price_block(t, ER, R, PX, VOL, shares, mkt):
    out = {}
    df = pd.concat([ER[t], ER[mkt]], axis=1, keys=["y", "m"]).dropna()
    if len(df) < 126:
        return out
    idx = df.index
    y, m = df["y"].values, df["m"].values

    # Beta / residual vol / reversals (EW regression, 252d window, 63d half-life)
    n = min(len(df), 252)
    w = _ew_weights(n, 63)
    a, b = _wls(y[-n:], m[-n:], w)
    resid = y[-n:] - a - b * m[-n:]
    out["HBETA"] = b
    out["HSIGMA"] = float(np.sqrt(np.sum(w * (resid - np.sum(w * resid)) ** 2)))
    out["REV1"] = -float(y[-1] - b * m[-1])
    k = min(21, n)
    out["STREV"] = -float(np.sum(_ew_weights(k, 5) * resid[-k:]))

    # Downside risk (2y window)
    n2 = min(len(df), 504)
    y2, m2 = y[-n2:], m[-n2:]
    out["LPM"] = float(np.mean(np.maximum(0.0, -y2) ** 2))
    a2, b2 = _wls(y2, m2, np.full(n2, 1.0 / n2))
    e2 = y2 - a2 - b2 * m2
    out["ILPM"] = float(np.mean(np.maximum(0.0, -e2) ** 2))
    neg = m2 < 0
    if neg.sum() >= 20:
        out["MLPMB"] = float(np.mean(y2[neg] * m2[neg]) / np.mean(m2[neg] ** 2))
    tail = m2 <= np.percentile(m2, 5)
    if tail.sum() >= 5:
        out["HTCR"] = float(np.mean(y2[tail] * m2[tail]))   # simplified tail covariance

    # Momentum: t = -252 .. -21, half-life 126
    if len(y) >= 252:
        win = np.log1p(y[-252:-20])
        out["RSTR"] = float(np.sum(_ew_weights(len(win), 126) * win))

    # Long-term reversal: t = -756 .. -252, half-life 260
    lt, lm = y[-756:-251], m[-756:-251]
    if len(lt) >= 252:
        wl = _ew_weights(len(lt), 260)
        out["LTRSTR"] = -float(np.sum(wl * np.log1p(lt)))
        out["LTHALPHA"] = -float(_wls(lt, lm, wl)[0])

    # Prospect
    x = y[-756:]
    if len(x) >= 252 and x.std() > 0:
        out["SKEW"] = float(np.mean((x - x.mean()) ** 3) / x.std() ** 3)
    p = PX[t].dropna().iloc[-252:]
    if len(p) >= 126:
        out["MAXDD"] = float((p / p.cummax() - 1).min())

    # Liquidity
    if t in VOL.columns:
        vol = VOL[t].dropna()
        if shares and shares > 0 and len(vol) >= 21:
            to = vol / shares
            s21 = to.iloc[-21:].sum()
            if s21 > 0:
                out["STOM"] = float(np.log(s21))
            if len(to) >= 63 and to.iloc[-63:].sum() > 0:
                out["STOQ"] = float(np.log(to.iloc[-63:].sum() / 3))
            if len(to) >= 252 and to.iloc[-252:].sum() > 0:
                out["STOA"] = float(np.log(to.iloc[-252:].sum() / 12))
        dv = (PX[t] * VOL[t]).reindex(idx)
        ra = R[t].abs().reindex(idx)
        d = pd.concat([ra, dv], axis=1, keys=["r", "dv"]).dropna().tail(252)
        d = d[d["dv"] > 0]
        if len(d) >= 100:
            amihud = float((d["r"] / d["dv"]).mean())
            if amihud > 0:
                out["AMIHUD"] = float(np.log(amihud * 1e6))
        # Pastor-Stambaugh gamma: r_{t+1} = th + phi*r_t + gamma*sign(r_t)*DV_t
        d2 = pd.concat([(df["y"] - df["m"]).rename("ye"), (dv / 1e6).rename("dv"),
                        df["y"].rename("y")], axis=1).dropna().tail(253)
        if len(d2) > 100:
            X = np.column_stack([np.ones(len(d2) - 1), d2["ye"].values[:-1],
                                 np.sign(d2["y"].values[:-1]) * d2["dv"].values[:-1]])
            out["PS"] = float(np.linalg.lstsq(X, d2["ye"].values[1:], rcond=None)[0][2])
    return out


# --------------------------------------------------------------------------------------
# Fundamental / analyst / option descriptors (single stocks)
# --------------------------------------------------------------------------------------
def _stock_block(tk, info, price, mcap):
    out = {}
    fin = _try_df(lambda: tk.financials)
    bs = _try_df(lambda: tk.balance_sheet)
    qbs = _try_df(lambda: tk.quarterly_balance_sheet)
    cf = _try_df(lambda: tk.cashflow)
    bsl = qbs if not qbs.empty else bs

    rev = _series(fin, ["Total Revenue", "Operating Revenue"])
    cogs = _series(fin, ["Cost Of Revenue"])
    gp = _series(fin, ["Gross Profit"])
    ni = _series(fin, ["Net Income", "Net Income Common Stockholders"])
    eps = _series(fin, ["Diluted EPS", "Basic EPS"])
    dil = _series(fin, ["Diluted Average Shares", "Basic Average Shares"])
    ta = _series(bs, ["Total Assets"])
    cash = _series(bs, ["Cash Cash Equivalents And Short Term Investments",
                        "Cash And Cash Equivalents"])
    tl = _series(bs, ["Total Liabilities Net Minority Interest", "Total Liabilities"])
    debt = _series(bs, ["Total Debt"])
    equity = _series(bs, ["Stockholders Equity", "Common Stock Equity"])
    shs = _series(bs, ["Ordinary Shares Number", "Share Issued"])
    cfo = _series(cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
    cfi = _series(cf, ["Investing Cash Flow", "Cash Flow From Continuing Investing Activities"])
    capex = _series(cf, ["Capital Expenditure"]).abs()
    if gp.empty and not rev.empty and not cogs.empty:
        gp = rev - cogs

    # ---- Size
    if mcap and mcap > 0:
        out["LNCAP"] = float(np.log(mcap))

    # ---- Dividend yield
    if info:
        rate = _f(info.get("trailingAnnualDividendRate"))
        out["DTP"] = (0.0 if np.isnan(rate) else rate) / price
        fwd = _f(info.get("dividendRate"))
        out["DTOP"] = (0.0 if np.isnan(fwd) else fwd) / price

    # ---- Earnings yield
    out["ETP"] = _div(info.get("trailingEps"), price)
    out["EPIBS"] = _div(info.get("forwardEps"), price)
    out["EM"] = _div(info.get("ebitda"), info.get("enterpriseValue"))

    # ---- Earnings quality
    if len(ta) >= 2 and len(tl) >= 2:
        d = pd.concat({"ta": ta, "cash": cash, "tl": tl, "debt": debt}, axis=1)
        d = d.dropna(subset=["ta", "tl"]).fillna({"cash": 0.0, "debt": 0.0})
        if len(d) >= 2:
            noa = (d["ta"] - d["cash"]) - (d["tl"] - d["debt"])
            out["ABS"] = -_div(noa.iloc[-1] - noa.iloc[-2], (d["ta"].iloc[-1] + d["ta"].iloc[-2]) / 2)
    flows = pd.concat([ni, cfo, cfi], axis=1, keys=["ni", "cfo", "cfi"]).dropna()
    if not flows.empty and len(ta) >= 2:
        r = flows.iloc[-1]
        out["ACF"] = -_div(r["ni"] - r["cfo"] - r["cfi"], (ta.iloc[-1] + ta.iloc[-2]) / 2)
    out["VSAL"], out["VERN"], out["VCF"] = _variability(rev), _variability(ni), _variability(cfo)
    ee = _try_df(lambda: tk.earnings_estimate)
    hi, lo = _cell(ee, "+1y", "high"), _cell(ee, "+1y", "low")
    if not np.isnan(hi) and not np.isnan(lo):
        out["STDPR"] = ((hi - lo) / 4.0) / price       # range/4 ~ std of analyst forecasts

    # ---- Growth
    ge = _try_df(lambda: tk.growth_estimates)
    try:
        out["EGRO_LT"] = _f(ge.loc["LTG"].iloc[0])
    except Exception:
        pass
    if not rev.empty and not dil.empty:
        out["SGRO"] = _norm_slope((rev / dil).dropna())
    out["EGRO"] = _norm_slope(eps)

    # ---- Leverage (latest quarter when available)
    ta_l = _last(_series(bsl, ["Total Assets"]))
    tl_l = _last(_series(bsl, ["Total Liabilities Net Minority Interest", "Total Liabilities"]))
    be_l = _last(_series(bsl, ["Stockholders Equity", "Common Stock Equity"]))
    ld = _last(_series(bsl, ["Long Term Debt And Capital Lease Obligation", "Long Term Debt"]))
    if np.isnan(ld):
        ld = _f(info.get("totalDebt"))
    pe = _last(_series(bsl, ["Preferred Stock Equity", "Preferred Securities Outside Stock Equity"]))
    pe = 0.0 if np.isnan(pe) else pe
    if mcap and not np.isnan(ld):
        out["MLEV"] = (mcap + pe + ld) / mcap
    if not np.isnan(be_l) and be_l > 0 and not np.isnan(ld):
        out["BLEV"] = (be_l + pe + ld) / be_l          # NaN for negative book equity
    out["DTOA"] = _div(tl_l, ta_l)

    # ---- Management quality
    if len(ta) >= 2:
        out["AGRO"] = -_div(ta.iloc[-1] - ta.iloc[-2], ta.iloc[-2])
    if len(shs) >= 2 and shs.iloc[-1] > 0 and shs.iloc[-2] > 0:
        out["IGRO"] = -float(np.log(shs.iloc[-1] / shs.iloc[-2]))
    out["CXGRO"] = -_norm_slope(capex)
    if not capex.empty and len(ta) >= 1:
        out["CAPEX"] = -_div(capex.iloc[-1], ta.iloc[-1])

    # ---- Profitability (latest fiscal year)
    out["ATO"] = _ratio_latest(rev, ta)
    out["GP"] = _ratio_latest(gp, ta)
    out["GM"] = _ratio_latest(gp, rev)
    out["ROA"] = _ratio_latest(ni, ta)
    eq_pos = equity[equity > 0]
    out["ROE"] = _ratio_latest(ni, eq_pos)

    # ---- Value
    out["BTOP"] = _div(be_l, mcap)
    out["STOP"] = _div(info.get("totalRevenue"), mcap)
    out["CFOP"] = _div(info.get("operatingCashflow"), mcap)

    # ---- Short interest
    ss = _f(info.get("sharesShort"))
    base = _f(info.get("floatShares"))
    if np.isnan(base):
        base = _f(info.get("sharesOutstanding"))
    out["SHORTINT"] = _div(ss, base)

    # ---- Sentiment (analyst revisions)
    rv = _try_df(lambda: tk.eps_revisions)
    up, dn = _cell(rv, "+1y", "upLast30days"), _cell(rv, "+1y", "downLast30days")
    if not np.isnan(up) and not np.isnan(dn) and (up + dn) > 0:
        out["RR"] = (up - dn) / (up + dn)
    tr = _try_df(lambda: tk.eps_trend)
    cur, ago = _cell(tr, "+1y", "current"), _cell(tr, "+1y", "90daysAgo")
    if not np.isnan(cur) and not np.isnan(ago):
        out["CHGEP"] = (cur - ago) / price
        out["CHGEPS"] = _div(cur - ago, abs(ago))
    return out


def _etf_block(tk, info, price):
    out = {}
    y = _f(info.get("trailingAnnualDividendYield"))
    if np.isnan(y):
        y = _f(info.get("yield"))
    out["DTP"] = y
    try:
        s = tk.funds_data.equity_holdings.iloc[:, 0]

        def g(key):
            for i in s.index:
                if key in str(i).lower():
                    return _f(s[i])
            return np.nan

        out["ETP"] = _div(1.0, g("price/earnings"))
        out["BTOP"] = _div(1.0, g("price/book"))
        out["STOP"] = _div(1.0, g("price/sales"))
        out["CFOP"] = _div(1.0, g("price/cashflow"))
        mc = g("median market cap")
        if mc > 0:
            mc = mc * 1e6 if mc < 1e9 else mc          # Yahoo reports $ millions
            out["LNCAP"] = float(np.log(mc))
    except Exception:
        pass
    return out


# --------------------------------------------------------------------------------------
# Descriptor collection
# --------------------------------------------------------------------------------------
def collect_raw_descriptors(tickers, use_options=True, verbose=True, infos=None):
    tickers = list(dict.fromkeys(tickers))
    tks = {t: yf.Ticker(t) for t in tickers}
    given = infos or {}
    infos = {}
    for t in tickers:
        if given.get(t):
            infos[t] = given[t]
            continue
        try:
            infos[t] = tks[t].info or {}
        except Exception:
            infos[t] = {}
    is_etf = {t: infos[t].get("quoteType") == "ETF" for t in tickers}

    region_needed = {REGION_ETF[infos[t].get("country")] for t in tickers
                     if infos[t].get("country") in REGION_ETF}
    dl = list(dict.fromkeys(tickers + [MARKET_TICKER, RF_TICKER]
                            + list(SECTOR_ETF.values()) + sorted(region_needed)))
    data = yf.download(dl, period=f"{HISTORY_YEARS}y", auto_adjust=True,
                       progress=False, threads=True)
    PX = data["Close"].dropna(how="all")
    VOL = data["Volume"].reindex(PX.index)
    rf = (PX[RF_TICKER] / 100.0 / 252.0).ffill().fillna(0.0)
    PX = PX.drop(columns=[RF_TICKER])
    R = PX.pct_change(fill_method=None)
    ER = R.sub(rf, axis=0)
    asof = PX.index[-1]

    def mom(etf):          # sum_{t=-126}^{-21} ln(1+R) = ln(P[-21] / P[-127])
        p = PX[etf].dropna()
        return float(np.log(p.iloc[-21] / p.iloc[-127])) if len(p) >= 127 else np.nan

    sec_mom = {e: mom(e) for e in SECTOR_ETF.values() if e in PX.columns}

    def regmom(etf):
        d = (R[etf] - R[MARKET_TICKER]).dropna()
        d = d.iloc[-126:-20]
        return float(np.sum(_ew_weights(len(d), 63) * d.values)) if len(d) > 50 else np.nan

    rows, meta = {}, {}
    def _process(i, t):
        if verbose:
            print(f"[{i}/{len(tickers)}] {t}")
        info, tk = infos[t], tks[t]
        if t not in PX.columns or PX[t].dropna().empty:
            rows[t], meta[t] = {}, {"is_etf": is_etf[t], "mcap": np.nan}
            return
        price = float(PX[t].dropna().iloc[-1])
        shares = _f(info.get("sharesOutstanding"))
        mcap = _f(info.get("marketCap"))
        if np.isnan(mcap) and not np.isnan(shares):
            mcap = price * shares

        d = _price_block(t, ER, R, PX, VOL, shares, MARKET_TICKER)

        if is_etf[t]:
            d.update(_etf_block(tk, info, price))
            try:
                sw = tk.funds_data.sector_weightings
                num = den = 0.0
                for k, wgt in sw.items():
                    e = SECTOR_ETF.get(_norm_sector(k))
                    if e and not np.isnan(sec_mom.get(e, np.nan)):
                        num += float(wgt) * sec_mom[e]
                        den += float(wgt)
                if den > 0:
                    d["INDMOM"] = num / den
            except Exception:
                pass
            d["REGMOM"] = 0.0
        else:
            d.update(_stock_block(tk, info, price, mcap))
            e = SECTOR_ETF.get(_norm_sector(info.get("sector")))
            if e:
                d["INDMOM"] = sec_mom.get(e, np.nan)
            ctry = info.get("country")
            if ctry in REGION_ETF:
                d["REGMOM"] = regmom(REGION_ETF[ctry])
            else:
                d["REGMOM"] = 0.0 if ctry == "United States" else np.nan

        d["SEASON"] = _seasonality(PX[t], PX[MARKET_TICKER], asof)

        if use_options:
            c1, p1 = _atm_iv(tk, price, 30)
            c3, p3 = _atm_iv(tk, price, 90)
            d.update({"IV1M_CALL": c1, "IV1M_PUT": p1, "IV3M_CALL": c3, "IV3M_PUT": p3,
                      "ATMSKEW": p1 - c1 if not (np.isnan(p1) or np.isnan(c1)) else np.nan})
        rows[t] = d
        meta[t] = {"is_etf": is_etf[t], "mcap": mcap}

    for i, t in enumerate(tickers, 1):
        try:
            _process(i, t)
        except Exception as e:
            print(f"  ! {t} failed ({type(e).__name__}: {e}); leaving it blank")
            rows.setdefault(t, {})
            meta.setdefault(t, {"is_etf": is_etf[t], "mcap": np.nan})

    raw = pd.DataFrame.from_dict(rows, orient="index").reindex(index=tickers,
                                                                columns=ALL_DESCRIPTORS)
    meta = pd.DataFrame.from_dict(meta, orient="index").reindex(tickers)
    return raw.astype(float), meta


# --------------------------------------------------------------------------------------
# Standardization / combination
# --------------------------------------------------------------------------------------
def _standardize(s, cap, ref):
    """Winsorize (median +/- 5 robust sd) then cap-weighted mean 0 / equal-weighted std 1."""
    r = s[ref].dropna()
    if len(r) < 3:
        return pd.Series(np.nan, index=s.index)
    med = r.median()
    mad = (r - med).abs().median() * 1.4826
    if mad > 0:
        s = s.clip(med - 5 * mad, med + 5 * mad)
        r = s[ref].dropna()
    c = cap.reindex(r.index)
    wts = c.where(c > 0).fillna(c.median() if c.notna().any() else 1.0)
    mu = np.average(r.values, weights=wts.values)
    sd = r.std(ddof=0)
    if not np.isfinite(sd) or sd == 0:
        return (s - mu).where(s.notna()) * 0.0
    return (s - mu) / sd


def _orthogonalize(y, x, cap, ref):
    m = ref & y.notna() & x.notna()
    if m.sum() < 5:
        return y
    w = np.sqrt(cap[m].where(cap[m] > 0).fillna(1.0).values)
    X = np.column_stack([np.ones(m.sum()), x[m].values])
    coef = np.linalg.lstsq(X * np.sqrt(w)[:, None], y[m].values * np.sqrt(w), rcond=None)[0]
    return y - (coef[0] + coef[1] * x)


def exposures_from_raw(raw, meta, tickers):
    cap = meta["mcap"].astype(float)
    ref = ~meta["is_etf"].astype(bool)
    if ref.sum() < 5:
        warnings.warn("Fewer than 5 stocks in the standardization universe; "
                      "pass `universe=` to build_style_exposures for stable z-scores.")

    Z = raw.apply(lambda c: _standardize(c, cap, ref))

    def combine(factor):
        spec = FACTOR_SPEC[factor]
        cols = list(spec)
        w = np.array([spec[c] for c in cols], dtype=float)
        vals = Z[cols].values
        mask = ~np.isnan(vals)
        num = np.nansum(vals * w, axis=1)
        den = (mask * np.abs(w)).sum(axis=1)
        comp = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)
        return pd.Series(comp, index=Z.index)

    F = {}
    for f in FACTOR_SPEC:
        if f != "Mid Capitalization":
            F[f] = _standardize(combine(f), cap, ref)

    # Mid cap: cube of Size, orthogonalized to Size
    size = F["Size"]
    nl = _orthogonalize(size ** 3, size, cap, ref)
    F["Mid Capitalization"] = _standardize(nl, cap, ref)

    # Residual volatility orthogonalized to Beta
    F["Residual Volatility"] = _standardize(
        _orthogonalize(F["Residual Volatility"], F["Beta"], cap, ref), cap, ref)

    X = pd.DataFrame(F).reindex(columns=list(FACTOR_SPEC)).loc[tickers]
    X.index.name = "ticker"
    return X.fillna(0.0)


def build_style_exposures(tickers, universe=None, use_options=True, verbose=True):
    """
    tickers  : portfolio tickers (rows of the output)
    universe : optional extra tickers (e.g. S&P 500 members) used ONLY to compute the
               standardization statistics. Strongly recommended for a real Barra-style scale.
    Returns  : X_style (n x 24), raw descriptors (n x ~70), coverage (bool, n x ~70)
    """
    tickers = list(tickers)
    all_t = list(dict.fromkeys(tickers + list(universe or [])))
    raw, meta = collect_raw_descriptors(all_t, use_options=use_options, verbose=verbose)
    X = exposures_from_raw(raw, meta, tickers)
    cov = raw.loc[tickers].notna()
    if verbose:
        dead = [c for c in cov.columns if not cov[c].any()]
        if dead:
            print("Descriptors with NO data for any ticker:", dead)
    return X, raw.loc[tickers], cov


# =====================================================================================
# 3. S&P 500 COMPARISON
# =====================================================================================
# ------------------------------ USER SETTINGS ----------------------------------------
PORTFOLIO = {          # weights are re-normalized to sum to 1
    "VOO": 0.1472, "PANW": 0.1203, "AMAT": 0.0818, "GS": 0.0689, "J": 0.0654,
    "JPM": 0.0491, "TMO": 0.0491, "COST": 0.0467, "SLB": 0.0444, "PG": 0.0374,
    "META": 0.0374, "BA": 0.0327, "MSFT": 0.0315, "GOOG": 0.0292, "CVX": 0.0292,
    "ADP": 0.0280, "DIS": 0.0257, "NFLX": 0.0222, "EMR": 0.0199, "MKC": 0.0140,
    "QCOM": 0.0117, "NKE": 0.0082,
}
UNIVERSE_SIZE = 500          # top-N S&P 500 names (by market cap) used for style standardization
USE_OPTIONS = False          # True adds implied-vol descriptors but is MUCH slower
REFRESH = False              # True ignores the cache and re-downloads everything
SP500_TRACKERS = {"VOO", "SPY", "IVV", "SPLG"}   # looked through to the benchmark
SP500_CSV = "sp500_tickers.csv"                  # optional local fallback (column "Symbol")
OUT_DIR = "."                                    # where CSVs / PNGs are written
CACHE_DIR = os.path.join(os.path.expanduser("~"), ".barra_cache")
CACHE_HOURS = 24
# --------------------------------------------------------------------------------------


def _cache_load(name, max_age_h):
    p = os.path.join(CACHE_DIR, name)
    if REFRESH or not os.path.exists(p):
        return None
    if time.time() - os.path.getmtime(p) > max_age_h * 3600:
        return None
    try:
        with open(p, "rb") as fh:
            return pickle.load(fh)
    except Exception:
        return None


def _cache_save(name, obj):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(os.path.join(CACHE_DIR, name), "wb") as fh:
            pickle.dump(obj, fh)
    except Exception as e:
        print("  (could not write cache:", e, ")")


def get_sp500_tickers():
    if os.path.exists(SP500_CSV):
        df = pd.read_csv(SP500_CSV)
        col = "Symbol" if "Symbol" in df.columns else df.columns[0]
        return df[col].astype(str).str.replace(".", "-", regex=False).tolist()
    cached = _cache_load("sp500_list.pkl", 24 * 7)
    if cached:
        return cached
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    html = None
    for verify in (True, False):
        try:
            html = requests.get(url, headers={"User-Agent": "Mozilla/5.0"},
                                timeout=30, verify=verify).text
            break
        except Exception:
            continue
    if html is None:
        raise RuntimeError("Could not download the S&P 500 list. Save the tickers in a CSV named "
                           f"'{SP500_CSV}' (one column called Symbol) next to this script.")
    tbl = pd.read_html(io.StringIO(html))[0]
    syms = tbl["Symbol"].astype(str).str.replace(".", "-", regex=False).tolist()
    _cache_save("sp500_list.pkl", syms)
    return syms


def fetch_infos(tickers):
    cache = _cache_load("infos.pkl", CACHE_HOURS) or {}
    missing = [t for t in tickers if t not in cache]
    for i, t in enumerate(missing, 1):
        if i % 25 == 0 or i == len(missing):
            print(f"   info {i}/{len(missing)}")
        try:
            inf = yf.Ticker(t).info or {}
        except Exception:
            inf = {}
        if inf:
            cache[t] = inf
    if missing:
        _cache_save("infos.pkl", cache)
    return {t: cache.get(t, {}) for t in tickers}


def build_benchmark_table(infos):
    """One row per S&P 500 company: market cap, Barra industry, sector."""
    rows = []
    for t, inf in infos.items():
        cap = _f(inf.get("marketCap"))
        if np.isnan(cap) or cap <= 0:
            continue
        ind = inf.get("industry")
        rows.append({"ticker": t, "cap": cap, "sector": inf.get("sector") or "Unclassified",
                     "industry": MORNINGSTAR_TO_60_BARRA.get(ind, ind or "Unclassified")})
    df = pd.DataFrame(rows).set_index("ticker")
    df = df[~df["cap"].duplicated(keep="first")]      # GOOG/GOOGL-type double counting
    return df.sort_values("cap", ascending=False)


def weight_comparison(portfolio, infos, bench_df, col):
    """Portfolio vs S&P 500 weights by `col` ('industry' or 'sector')."""
    bench_w = bench_df.groupby(col)["cap"].sum()
    bench_w = bench_w / bench_w.sum()
    port = {}
    for t, wt in portfolio.items():
        if t in SP500_TRACKERS:                        # look through to the index
            for k, bw in bench_w.items():
                port[k] = port.get(k, 0.0) + wt * bw
        else:
            inf = infos.get(t, {})
            if col == "industry":
                raw_ind = inf.get("industry")
                k = MORNINGSTAR_TO_60_BARRA.get(raw_ind, raw_ind or "Unclassified")
            else:
                k = inf.get("sector") or "Unclassified"
            port[k] = port.get(k, 0.0) + wt
    out = pd.DataFrame({"portfolio": pd.Series(port), "S&P 500": bench_w}).fillna(0.0)
    out["active"] = out["portfolio"] - out["S&P 500"]
    return out.sort_values("active")


def style_comparison(portfolio, X_all, bench_tickers, bench_caps):
    """Portfolio vs S&P 500 style exposures (z-scores)."""
    bw = bench_caps.reindex(bench_tickers).astype(float)
    bw = bw / bw.sum()
    bench = X_all.loc[bench_tickers].mul(bw, axis=0).sum()
    port = pd.Series(0.0, index=X_all.columns)
    for t, wt in portfolio.items():
        port = port + wt * (bench if t in SP500_TRACKERS else X_all.loc[t])
    out = pd.DataFrame({"portfolio": port, "S&P 500": bench})
    out["active"] = out["portfolio"] - out["S&P 500"]
    return out.sort_values("active")


def _plots(style_cmp, ind_cmp):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        print("   (matplotlib not installed; skipping charts)")
        return
    fig, ax = plt.subplots(figsize=(8, 8))
    style_cmp["active"].plot.barh(ax=ax, color=["#b5483a" if v < 0 else "#3a7ab5"
                                                for v in style_cmp["active"]])
    ax.set_title("Active style exposure vs S&P 500 (z-score)")
    ax.axvline(0, color="k", lw=0.8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "style_active.png"), dpi=150)
    plt.close(fig)

    top = pd.concat([ind_cmp["active"].head(10), ind_cmp["active"].tail(10)])
    fig, ax = plt.subplots(figsize=(9, 7))
    (top * 100).plot.barh(ax=ax, color=["#b5483a" if v < 0 else "#3a7ab5" for v in top])
    ax.set_title("Largest active industry weights vs S&P 500 (%-points)")
    ax.axvline(0, color="k", lw=0.8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "industry_active.png"), dpi=150)
    plt.close(fig)


def main():
    pd.set_option("display.width", 200)
    pd.set_option("display.max_rows", 200)
    w = pd.Series(PORTFOLIO, dtype=float)
    w = w / w.sum()

    print("1/5  Getting S&P 500 constituents ...")
    sp = get_sp500_tickers()
    print(f"     {len(sp)} tickers")

    print("2/5  Downloading company info (cached after the first run) ...")
    infos = fetch_infos(list(dict.fromkeys(sp + list(w.index))))
    bench_df = build_benchmark_table({t: infos[t] for t in sp})
    unmapped = sorted(set(bench_df["industry"]) - set(industry_uni))
    if unmapped:
        print("     NOTE: Yahoo industries not in your 60-industry map:", unmapped)

    print("3/5  Industry & sector comparison ...")
    ind_cmp = weight_comparison(w.to_dict(), infos, bench_df, "industry")
    sec_cmp = weight_comparison(w.to_dict(), infos, bench_df, "sector")

    print(f"4/5  Style factors (top {UNIVERSE_SIZE} S&P 500 names + your holdings) ...")
    uni = bench_df.index[:UNIVERSE_SIZE].tolist()
    all_t = list(dict.fromkeys(list(w.index) + uni))
    cached = _cache_load("style_raw.pkl", CACHE_HOURS)
    if cached and set(cached["tickers"]) == set(all_t):
        print("     using cached descriptors")
        raw, meta = cached["raw"], cached["meta"]
    else:
        raw, meta = collect_raw_descriptors(all_t, use_options=USE_OPTIONS,
                                            verbose=True, infos=infos)
        _cache_save("style_raw.pkl", {"tickers": all_t, "raw": raw, "meta": meta})
    X_all = exposures_from_raw(raw, meta, all_t)
    cov = raw.loc[uni].notna().mean()
    weak = cov[cov < 0.5].index.tolist()
    if weak:
        print("     WARNING: <50% coverage in the universe for:", weak)
    style_cmp = style_comparison(w.to_dict(), X_all, uni, bench_df["cap"])

    print("5/5  Results\n")
    print("=== STYLE FACTORS (z-score; S&P 500 is ~0 by construction) ===")
    print(style_cmp.round(3).to_string(), "\n")
    print("=== SECTORS (weights) ===")
    print((sec_cmp * 100).round(2).to_string(), "\n")
    ind_show = ind_cmp[(ind_cmp["portfolio"].abs() > 0) | (ind_cmp["S&P 500"] > 0.005)]
    print("=== INDUSTRIES: 10 biggest overweights ===")
    print((ind_show.tail(10).iloc[::-1] * 100).round(2).to_string(), "\n")
    print("=== INDUSTRIES: 10 biggest underweights ===")
    print((ind_show.head(10) * 100).round(2).to_string(), "\n")

    os.makedirs(OUT_DIR, exist_ok=True)
    style_cmp.to_csv(os.path.join(OUT_DIR, "style_vs_sp500.csv"))
    ind_cmp.to_csv(os.path.join(OUT_DIR, "industry_vs_sp500.csv"))
    sec_cmp.to_csv(os.path.join(OUT_DIR, "sector_vs_sp500.csv"))
    _plots(style_cmp, ind_cmp)
    print(f"Saved CSVs (and charts if matplotlib is installed) to: {os.path.abspath(OUT_DIR)}")
    return {"style": style_cmp, "industry": ind_cmp, "sector": sec_cmp,
            "X_style_all": X_all, "raw": raw, "benchmark": bench_df}


results = main()
style_cmp, industry_cmp, sector_cmp = results["style"], results["industry"], results["sector"]
