"""Collecte des données avec OpenBB 5.0.0, lancée chaque soir par GitHub Actions.

Écrit des fichiers JSON dans docs/data/, que l'application lit :
  meta.json         date de mise à jour, contenu de chaque section, état de chaque source
  bce.json          taux directeurs de la BCE (BCE)
  eurusd.json       cours EUR/USD de référence sur un an (BCE)
  change.json       cours de référence BCE de chaque devise utilisée (1 EUR = x devise), pour convertir en euros
  actifs/XXXX.json  un fichier par indice, crypto ou action : cours sur la période, statistiques, comptes annuels

Sources (toutes via OpenBB) :
  indices mondiaux    Yahoo Finance (module officiel openbb-yfinance)
  cryptos             Yahoo Finance, Nasdaq en secours
  actions américaines cours Nasdaq (Yahoo en secours), comptes SEC (Yahoo en secours)
  actions du monde    Yahoo Finance (cours, nom, devise, comptes)
Yahoo Finance n'est pas une source officielle : il peut refuser des requêtes venant de serveurs de cloud.

Si une source ne répond pas, le fichier de la veille est gardé et meta.json note l'erreur.
La liste suivie est dans config.json, à la racine du dépôt.
Lancer en local : pip install -r collecte/requirements.txt  puis  python collecte/collecte.py
"""
import json
import math
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DATA = RACINE / "docs" / "data"
CONFIG = RACINE / "config.json"
MAX_PAR_SECTION = 15
SYMBOLE_OK = re.compile(r"^\^?[A-Z0-9][A-Z0-9.\-=]{0,14}$")
SECTIONS = ("indices", "cryptos", "actions_us", "actions_monde")

NOMS_INDICES = {
    "^FCHI": "CAC 40 (Paris)", "^SBF120": "SBF 120 (Paris)", "^STOXX50E": "Euro Stoxx 50", "^STOXX": "Stoxx Europe 600",
    "^GDAXI": "DAX (Francfort)", "^FTSE": "FTSE 100 (Londres)", "^AEX": "AEX (Amsterdam)", "^IBEX": "IBEX 35 (Madrid)",
    "FTSEMIB.MI": "FTSE MIB (Milan)", "^SSMI": "SMI (Zurich)", "^BFX": "BEL 20 (Bruxelles)", "^GSPC": "S&P 500 (New York)",
    "^DJI": "Dow Jones (New York)", "^IXIC": "Nasdaq Composite", "^NDX": "Nasdaq 100", "^RUT": "Russell 2000",
    "^GSPTSE": "S&P/TSX (Toronto)", "^BVSP": "Bovespa (São Paulo)", "^N225": "Nikkei 225 (Tokyo)",
    "^HSI": "Hang Seng (Hong Kong)", "000001.SS": "Shanghai Composite", "^KS11": "KOSPI (Séoul)",
    "^BSESN": "Sensex (Bombay)", "^NSEI": "Nifty 50 (Inde)", "^AXJO": "S&P/ASX 200 (Sydney)", "^TWII": "Taiex (Taïwan)",
    "^VIX": "VIX (volatilité S&P 500)",
}
NOMS_CRYPTOS = {"BTC": "Bitcoin", "ETH": "Ethereum", "SOL": "Solana", "XRP": "XRP", "BNB": "BNB", "ADA": "Cardano",
                "DOGE": "Dogecoin", "AVAX": "Avalanche", "DOT": "Polkadot", "LINK": "Chainlink", "LTC": "Litecoin",
                "TRX": "Tron", "TON": "Toncoin", "USDT": "Tether", "USDC": "USD Coin"}
# Yahoo donne certaines cotations en centièmes de devise
SOUS_UNITES = {"GBp": ("GBP", 100), "GBX": ("GBP", 100), "ZAc": ("ZAR", 100), "ILA": ("ILS", 100)}


def maintenant():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def num(x, nd=4):
    """float JSON valide (NaN et None -> null : JSON.parse refuse NaN)."""
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or math.isinf(f) else round(f, nd)


def prix_nd(x):
    """Décimales selon le niveau : 0,1234 $ pour une petite crypto, 2 décimales sinon."""
    return 6 if abs(x) < 1 else 4 if abs(x) < 100 else 2


def jour(x):
    return str(x)[:10]


def lire_json(chemin, defaut=None):
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defaut


def ecrire_json(chemin, contenu):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_suffix(".tmp")
    tmp.write_text(json.dumps(contenu, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    tmp.replace(chemin)


def identifiant(categorie, sym):
    """Nom de fichier sans caractère spécial : ^FCHI -> IDX_FCHI, BTC -> CRYPTO_BTC, MC.PA -> MC.PA."""
    base = sym.replace("^", "").replace("=", "_")
    return {"indices": f"IDX_{base}", "cryptos": f"CRYPTO_{base}"}.get(categorie, base)


def lire_config():
    cfg = lire_json(CONFIG, {}) or {}
    if "actions" in cfg and "actions_us" not in cfg:          # ancien format
        cfg["actions_us"] = cfg["actions"]
    out, vus = {}, set()
    for sec in SECTIONS:
        liste = []
        for s in cfg.get(sec, []) or []:
            s = str(s).strip().upper()
            if sec == "cryptos":
                s = re.sub(r"-(USD|EUR)$", "", s)
            if not SYMBOLE_OK.match(s) or (sec, s) in vus:
                print(f"[{sec}] symbole ignoré (format invalide ou doublon) : {s!r}")
                continue
            vus.add((sec, s))
            liste.append(s)
        if len(liste) > MAX_PAR_SECTION:
            print(f"[{sec}] plus de {MAX_PAR_SECTION} symboles : seuls les {MAX_PAR_SECTION} premiers sont gardés.")
        out[sec] = liste[:MAX_PAR_SECTION]
    jours = int(cfg.get("jours_historique", 365))
    return out, max(120, min(jours, 1825))


def tableau(resultat):
    """OBBject -> DataFrame avec la date en colonne (OpenBB la met parfois en index)."""
    import pandas as pd
    df = resultat.to_dataframe()
    if df.index.name is not None or not isinstance(df.index, pd.RangeIndex):
        df = df.reset_index()
    return df


def premier_qui_marche(essais):
    """essais = [(nom de la source, fonction)] ; renvoie (résultat, source) du premier qui répond."""
    erreurs = []
    for nom, f in essais:
        try:
            return f(), nom
        except Exception as e:
            erreurs.append(f"{nom}: {type(e).__name__}: {str(e).strip()[:150]}")
    raise RuntimeError(" | ".join(erreurs))


# ---------------------------------------------------------------- zone euro
def collecter_bce(obb, aujourdhui):
    import pandas as pd
    df = tableau(obb.ecb.key_interest_rates(start_date=aujourdhui - timedelta(days=5 * 365)))
    cols = {"deposit_facility": "depot", "main_refinancing": "refi", "marginal_lending": "pret_marginal"}
    presentes = [c for c in cols if c in df.columns]
    if "deposit_facility" not in presentes:
        raise ValueError(f"colonnes inattendues : {list(df.columns)}")
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    df[presentes] = df[presentes].ffill()
    df = df.dropna(subset=["deposit_facility"])
    if df.empty:
        raise ValueError("aucune donnée")
    change = df[presentes].ne(df[presentes].shift()).any(axis=1)
    ligne = lambda r: {"date": jour(r["date"].date()), **{cols[c]: num(r[c], 3) for c in presentes}}
    return {"actuel": ligne(df.iloc[-1]), "points": [ligne(r) for _, r in df[change].iterrows()],
            "source": "BCE (via OpenBB obb.ecb.key_interest_rates)"}


def serie_bce(obb, devise, debut):
    import pandas as pd
    df = tableau(obb.ecb.exchange_rates(symbol=f"EUR{devise}", start_date=debut))
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").dropna(subset=["close"])
    if df.empty:
        raise ValueError("aucun cours")
    return df


def collecter_eurusd(obb, aujourdhui):
    df = serie_bce(obb, "USD", aujourdhui - timedelta(days=366))
    if len(df) < 2:
        raise ValueError("moins de 2 cours")
    c = df["close"]
    return {"dernier": num(c.iloc[-1]), "date": jour(df["date"].iloc[-1].date()), "var_1an": num(c.iloc[-1] / c.iloc[0] - 1),
            "min": num(c.min()), "max": num(c.max()),
            "serie": [[jour(d.date()), num(v)] for d, v in zip(df["date"], c)],
            "source": "BCE, cours de référence (via OpenBB obb.ecb.exchange_rates)"}


# ---------------------------------------------------------------- cours
def stats_prix(dates, closes, jours_an):
    """Variation, volatilité annualisée et pire baisse depuis un plus haut, sur des cours de clôture."""
    n = len(closes)
    rend = [math.log(closes[i] / closes[i - 1]) for i in range(1, n) if closes[i - 1] > 0 and closes[i] > 0]
    moy = sum(rend) / len(rend) if rend else 0.0
    vol = math.sqrt(sum((r - moy) ** 2 for r in rend) / (len(rend) - 1)) * math.sqrt(jours_an) if len(rend) > 1 else None
    plus_haut, pire = closes[0], 0.0
    for c in closes:
        plus_haut = max(plus_haut, c)
        pire = min(pire, c / plus_haut - 1)
    fin = date.fromisoformat(dates[-1])
    i3 = next((i for i, d in enumerate(dates) if date.fromisoformat(d) >= fin - timedelta(days=91)), 0)
    return {"var_periode": num(closes[-1] / closes[0] - 1), "var_3mois": num(closes[-1] / closes[i3] - 1),
            "volatilite": num(vol), "pire_baisse": num(pire)}


def mettre_en_forme_prix(resultat, source, jours_an):
    import pandas as pd
    df = tableau(resultat)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").dropna(subset=["close"])
    df = df[df["close"] > 0].drop_duplicates(subset=["date"], keep="last")
    if len(df) < 20:
        raise ValueError(f"seulement {len(df)} cours")
    dates = [jour(d.date()) for d in df["date"]]
    closes = [float(x) for x in df["close"]]
    nd = prix_nd(closes[-1])
    return {"dernier": num(closes[-1], nd), "date": dates[-1], "debut": dates[0], "jours_an": jours_an,
            **stats_prix(dates, closes, jours_an), "serie": [[d, num(c, nd)] for d, c in zip(dates, closes)], "source": source}


def prix_indice(obb, sym, debut):
    return mettre_en_forme_prix(obb.yfinance.index.price.historical(symbol=sym, start_date=debut),
                                "Yahoo Finance (via OpenBB obb.yfinance.index.price.historical)", 252)


def prix_crypto(obb, sym, debut):
    return premier_qui_marche([
        ("Yahoo", lambda: mettre_en_forme_prix(obb.yfinance.crypto.price.historical(symbol=f"{sym}-USD", start_date=debut),
                                               "Yahoo Finance (via OpenBB obb.yfinance.crypto.price.historical)", 365)),
        ("Nasdaq", lambda: mettre_en_forme_prix(obb.nasdaq.crypto.historical(symbol=sym, start_date=debut),
                                                "Nasdaq (via OpenBB obb.nasdaq.crypto.historical)", 365)),
    ])[0]


def prix_action_us(obb, sym, debut):
    return premier_qui_marche([
        ("Nasdaq", lambda: mettre_en_forme_prix(obb.nasdaq.equity.historical(symbol=sym, start_date=debut),
                                                "Nasdaq (via OpenBB obb.nasdaq.equity.historical)", 252)),
        ("Yahoo", lambda: mettre_en_forme_prix(obb.yfinance.equity.price.historical(symbol=sym, start_date=debut),
                                               "Yahoo Finance (via OpenBB obb.yfinance.equity.price.historical)", 252)),
    ])[0]


def prix_action_monde(obb, sym, debut):
    return mettre_en_forme_prix(obb.yfinance.equity.price.historical(symbol=sym, start_date=debut),
                                "Yahoo Finance (via OpenBB obb.yfinance.equity.price.historical)", 252)


def info_yahoo(obb, sym):
    """Nom et devise de cotation d'après Yahoo ; (None, None) si indisponible."""
    try:
        df = tableau(obb.yfinance.equity.price.quote(symbol=sym))
        r = df.iloc[0]
        return (str(r.get("name")) if r.get("name") else None), (str(r.get("currency")) if r.get("currency") else None)
    except Exception:
        return None, None


def nom_nasdaq(obb, sym):
    try:
        df = tableau(obb.nasdaq.equity.profile(symbol=sym))
        nom = df.iloc[0].get("name") if not df.empty else None
        return str(nom) if nom else None
    except Exception:
        return None


# ---------------------------------------------------------------- comptes
def mettre_en_forme_comptes(df, source, devise_defaut):
    import pandas as pd
    if df.empty:
        raise ValueError("aucun exercice")
    df = df.copy()
    df["period_ending"] = pd.to_datetime(df["period_ending"])
    df = df.sort_values("period_ending").tail(4)
    col = lambda r, *noms: next((r.get(c) for c in noms if c in r and num(r.get(c)) is not None), None)
    lignes = []
    for _, r in df.iterrows():
        ca, rn = num(col(r, "total_revenue", "operating_revenue"), 0), num(col(r, "net_income", "net_income_common_stockholders"), 0)
        fy = num(r.get("fiscal_year"))
        lignes.append({"exercice": int(fy) if fy is not None else int(r["period_ending"].year),
                       "cloture": jour(r["period_ending"].date()),
                       "ca": ca, "resultat_net": rn, "bpa_dilue": num(col(r, "diluted_eps", "diluted_earnings_per_share"), 2),
                       "marge_nette": num(rn / ca) if ca and rn is not None else None,
                       "devise": r.get("reported_currency") or devise_defaut})
    if all(l["ca"] is None and l["resultat_net"] is None for l in lignes):
        raise ValueError("ni chiffre d'affaires ni résultat net")
    for i, l in enumerate(lignes):
        a = lignes[i - 1]["ca"] if i else None
        l["croissance_ca"] = num(l["ca"] / a - 1) if a and l["ca"] is not None else None
    return {"exercices": lignes, "source": source}


def comptes_sec(obb, sym):
    return mettre_en_forme_comptes(tableau(obb.sec.income_statement(symbol=sym, period="annual", limit=4)),
                                   "SEC, rapports annuels 10-K (via OpenBB obb.sec.income_statement)", "USD")


def comptes_yahoo(obb, sym, devise):
    # Yahoo ne précise pas la devise de publication : null = « devise de publication de la société »
    return mettre_en_forme_comptes(tableau(obb.yfinance.equity.fundamental.income(symbol=sym, period="annual", limit=4)),
                                   "Yahoo Finance (via OpenBB obb.yfinance.equity.fundamental.income)", devise)


# ---------------------------------------------------------------- orchestration
def etat_ok(source=None):
    return {"ok": True, "maj": maintenant(), "erreur": None, "source": source}


def etat_erreur(precedent, e):
    return {"ok": False, "maj": (precedent or {}).get("maj"), "erreur": f"{type(e).__name__}: {str(e).strip()[:300]}"}


def essayer(nom, fonction, precedent):
    try:
        res = fonction()
        return res, etat_ok(res.get("source") if isinstance(res, dict) else None)
    except Exception as e:
        print(f"[{nom}] échec : {type(e).__name__}: {str(e).strip()[:300]}")
        return None, etat_erreur(precedent, e)


def devise_base(dev):
    """('GBp' -> ('GBP', 100)) : devise ISO et diviseur pour passer en unités."""
    if not dev:
        return None, 1
    return SOUS_UNITES.get(dev, (dev.upper(), 1))


def collecter_actif(obb, cat, sym, debut, avant, avant_etat):
    """Un indice, une crypto ou une action. Garde la partie de la veille qui n'a pas pu être mise à jour."""
    nom, devise = None, None
    if cat == "indices":
        nom, devise = NOMS_INDICES.get(sym), None
        f_prix, f_comptes = (lambda: prix_indice(obb, sym, debut)), None
    elif cat == "cryptos":
        nom, devise = NOMS_CRYPTOS.get(sym, sym), "USD"
        f_prix, f_comptes = (lambda: prix_crypto(obb, sym, debut)), None
    elif cat == "actions_us":
        nom, devise = nom_nasdaq(obb, sym), "USD"
        f_prix = lambda: prix_action_us(obb, sym, debut)
        f_comptes = lambda: premier_qui_marche([("SEC", lambda: comptes_sec(obb, sym)), ("Yahoo", lambda: comptes_yahoo(obb, sym, "USD"))])[0]
    else:
        nom, devise = info_yahoo(obb, sym)
        devise = devise or avant.get("devise")
        f_prix = lambda: prix_action_monde(obb, sym, debut)
        f_comptes = lambda: comptes_yahoo(obb, sym, None)
    if cat == "indices" and not nom:
        nom = info_yahoo(obb, sym)[0]
    prix, e_prix = essayer(f"{sym} cours", f_prix, avant_etat.get("prix"))
    etats = {"prix": e_prix}
    comptes = None
    if f_comptes:
        comptes, etats["comptes"] = essayer(f"{sym} comptes", f_comptes, avant_etat.get("comptes"))
    iso, diviseur = devise_base(devise)
    contenu = {"id": identifiant(cat, sym), "symbole": sym, "categorie": cat, "nom": nom or avant.get("nom"),
               "devise": devise, "devise_iso": iso, "diviseur": diviseur,
               "prix": prix if prix is not None else avant.get("prix"),
               "comptes": comptes if comptes is not None else (avant.get("comptes") if f_comptes else None)}
    return contenu, etats


def collecter(obb, aujourdhui=None):
    aujourdhui = aujourdhui or date.today()
    config, jours = lire_config()
    debut = aujourdhui - timedelta(days=jours)
    ancien = lire_json(DATA / "meta.json", {}) or {}
    ancien_src = ancien.get("sources", {})
    sources, sections, devises = {}, {}, set()

    for nom, fonction in (("bce", lambda: collecter_bce(obb, aujourdhui)), ("eurusd", lambda: collecter_eurusd(obb, aujourdhui))):
        res, etat = essayer(nom, fonction, ancien_src.get(nom))
        if res is not None:
            ecrire_json(DATA / f"{nom}.json", res)
        sources[nom] = etat

    for cat in SECTIONS:
        sections[cat] = []
        for sym in config[cat]:
            ident = identifiant(cat, sym)
            chemin = DATA / "actifs" / f"{ident}.json"
            avant = lire_json(chemin, {}) or {}
            contenu, etats = collecter_actif(obb, cat, sym, debut, avant, ancien_src.get(ident, {}))
            if contenu["prix"] is not None or contenu["comptes"] is not None:
                ecrire_json(chemin, contenu)
            sources[ident] = etats
            sections[cat].append(ident)
            if contenu["devise_iso"] and contenu["devise_iso"] != "EUR":
                devises.add(contenu["devise_iso"])

    # cours BCE de chaque devise utilisée, pour afficher l'équivalent en euros
    change = lire_json(DATA / "change.json", {}) or {}
    taux, erreurs = dict(change.get("taux", {})), []
    for dev in sorted(devises | {"USD"}):
        try:
            df = serie_bce(obb, dev, aujourdhui - timedelta(days=10))
            taux[dev] = {"taux": num(df["close"].iloc[-1], 6), "date": jour(df["date"].iloc[-1].date())}
        except Exception as e:
            erreurs.append(f"{dev}: {type(e).__name__}: {str(e).strip()[:120]}")
    if taux:
        ecrire_json(DATA / "change.json", {"taux": taux, "source": "BCE, cours de référence (1 EUR = x devise)"})
    total = len(devises | {"USD"})
    for e in erreurs:
        print(f"[change] échec : {e}")
    if not erreurs:
        sources["change"] = etat_ok()
    elif len(erreurs) < total:                    # partiel : les devises en échec gardent leur cours précédent
        sources["change"] = {**etat_ok(), "erreur": " | ".join(erreurs)}
    else:
        sources["change"] = etat_erreur(ancien_src.get("change"), RuntimeError(" | ".join(erreurs)))

    meta = {"genere": maintenant(), "sections": sections, "jours_historique": jours, "sources": sources,
            "outil": "OpenBB Open Data Platform 5.0.0 + openbb-yfinance 2.1.0"}
    ecrire_json(DATA / "meta.json", meta)
    return meta


def parties(meta):
    for v in meta.get("sources", {}).values():
        yield from ([v] if "ok" in v else list(v.values()))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--verifier" in argv:                     # étape finale du workflow : rouge si rien n'a répondu
        meta = lire_json(DATA / "meta.json", {}) or {}
        n = sum(1 for p in parties(meta) if p.get("ok"))
        print(f"{n} source(s) ont répondu lors de la dernière collecte ({meta.get('genere')}).")
        return 0 if n else 1
    print("Chargement d'OpenBB...")
    from openbb import obb
    meta = collecter(obb)
    p = list(parties(meta))
    print(f"Terminé : {sum(1 for x in p if x.get('ok'))}/{len(p)} sources ont répondu. Données dans {DATA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
