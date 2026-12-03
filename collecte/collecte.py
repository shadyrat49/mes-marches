"""Collecte des données avec OpenBB 5.0.0, lancée chaque soir par GitHub Actions.

Ce qui est suivi : le catalogue (collecte/catalogue.json, ~150 indices, cryptos et actions) plus tes ajouts (config.json).
Dans l'application, tu choisis tes favoris parmi tout ça avec l'étoile.

Fichiers écrits dans docs/data/ (lus par l'application) :
  meta.json         date de mise à jour, favoris par défaut, compteurs, sources en échec
  resume.json       une ligne par valeur (dernier cours, variations, mini-courbe) : les listes de l'appli
  actifs/XXXX.json  le détail d'une valeur (cours sur la période, statistiques, comptes annuels), chargé à la demande
  bce.json, eurusd.json, change.json   zone euro et cours BCE des devises (conversion en euros)
  diagnostic.json   colonnes reçues des sources, pour corriger un champ manquant

Sources (toutes via OpenBB) :
  indices             Yahoo Finance (module officiel openbb-yfinance)
  cryptos             Yahoo Finance, Nasdaq en secours
  actions américaines cours Nasdaq (Yahoo en secours), comptes SEC (Yahoo en secours)
  autres actions      Yahoo Finance
Les comptes annuels changent peu : ils sont rafraîchis une fois par semaine, au plus COMPTES_PAR_SOIR par soir.
Si une source ne répond pas, les données de la veille sont gardées.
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
CATALOGUE = Path(__file__).resolve().parent / "catalogue.json"
MAX_AJOUTS = 30
COMPTES_PAR_SOIR = 45
COMPTES_AGE_MAX = timedelta(days=7)
SYMBOLE_OK = re.compile(r"^\^?[A-Z0-9][A-Z0-9.\-=]{0,14}$")

DEVISE_SUFFIXE = {".PA": "EUR", ".AS": "EUR", ".DE": "EUR", ".F": "EUR", ".MI": "EUR", ".MC": "EUR", ".BR": "EUR", ".LS": "EUR",
                  ".VI": "EUR", ".HE": "EUR", ".IR": "EUR", ".SW": "CHF", ".L": "GBp", ".CO": "DKK", ".ST": "SEK", ".OL": "NOK",
                  ".T": "JPY", ".HK": "HKD", ".KS": "KRW", ".KQ": "KRW", ".NS": "INR", ".BO": "INR", ".TO": "CAD", ".V": "CAD",
                  ".TW": "TWD", ".SS": "CNY", ".SZ": "CNY", ".AX": "AUD", ".SA": "BRL", ".MX": "MXN", ".SI": "SGD"}
EUROPE = {"EUR", "CHF", "GBp", "DKK", "SEK", "NOK"}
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


def suffixe(sym):
    i = sym.rfind(".")
    return sym[i:] if i > 0 else ""


def est_us(sym):
    return suffixe(sym) == ""


def identifiant(categorie, sym):
    base = sym.replace("^", "").replace("=", "_")
    return {"indices": f"IDX_{base}", "cryptos": f"CRYPTO_{base}"}.get(categorie, base)


def region_par_defaut(sym):
    suf = suffixe(sym)
    if suf == "":
        return "États-Unis"
    if suf == ".PA":
        return "France"
    return "Europe" if DEVISE_SUFFIXE.get(suf) in EUROPE else "Asie et autres"


def nettoyer(sym, categorie):
    s = str(sym).strip().upper()
    if categorie == "cryptos":
        s = re.sub(r"-(USD|EUR)$", "", s)
    return s if SYMBOLE_OK.match(s) else None


def univers():
    """Catalogue + ajouts de config.json, sans doublon. Renvoie (liste de valeurs, favoris par défaut, jours)."""
    cat = lire_json(CATALOGUE, {}) or {}
    cfg = lire_json(CONFIG, {}) or {}
    valeurs, vus = [], set()

    def ajouter(categorie, sym, nom=None, region=None, source="catalogue"):
        s = nettoyer(sym, categorie)
        if not s:
            print(f"[{source}] symbole ignoré (format invalide) : {sym!r}")
            return
        ident = identifiant(categorie, s)
        if ident in vus:
            return
        vus.add(ident)
        valeurs.append({"id": ident, "symbole": s, "categorie": categorie, "nom": nom,
                        "region": region or ({"indices": "Indices", "cryptos": "Cryptos"}.get(categorie) or region_par_defaut(s))})

    for s, nom in cat.get("indices", []):
        ajouter("indices", s, nom)
    for s, nom in cat.get("cryptos", []):
        ajouter("cryptos", s, nom)
    for region, liste in (cat.get("actions") or {}).items():
        for s, nom in liste:
            ajouter("actions", s, nom, region)
    # ajouts personnels ; anciennes clés acceptées
    ajouts = {"indices": cfg.get("indices", []), "cryptos": cfg.get("cryptos", []),
              "actions": list(cfg.get("actions", [])) + list(cfg.get("actions_us", [])) + list(cfg.get("actions_monde", []))}
    for categorie, liste in ajouts.items():
        for s in (liste or [])[:MAX_AJOUTS]:
            ajouter(categorie, s, source="config.json")
    favoris = []
    for s in cfg.get("favoris_par_defaut", []) or []:
        s = str(s).strip().upper()
        categorie = "indices" if s.startswith("^") else ("cryptos" if any(v["categorie"] == "cryptos" and v["symbole"] == s for v in valeurs) else "actions")
        ident = identifiant(categorie, nettoyer(s, categorie) or s)
        if ident in vus:
            favoris.append(ident)
    jours = int(cfg.get("jours_historique", 365))
    return valeurs, favoris, max(120, min(jours, 1825))


def tableau(resultat):
    """OBBject -> DataFrame avec la date en colonne (OpenBB la met parfois en index)."""
    import pandas as pd
    df = resultat.to_dataframe()
    if df.index.name is not None or not isinstance(df.index, pd.RangeIndex):
        df = df.reset_index()
    return df


def premier_qui_marche(essais):
    erreurs = []
    for nom, f in essais:
        try:
            return f()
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
            "min": num(c.min()), "max": num(c.max()), "serie": [[jour(d.date()), num(v)] for d, v in zip(df["date"], c)],
            "source": "BCE, cours de référence (via OpenBB obb.ecb.exchange_rates)"}


# ---------------------------------------------------------------- cours
def stats_prix(dates, closes, jours_an):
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
            "var_jour": num(closes[-1] / closes[-2] - 1) if n > 1 else None, "volatilite": num(vol), "pire_baisse": num(pire)}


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


def prix(obb, v, debut):
    s, cat = v["symbole"], v["categorie"]
    yf = lambda f, sym, src: (lambda: mettre_en_forme_prix(f(symbol=sym, start_date=debut), f"Yahoo Finance (via OpenBB {src})", 365 if cat == "cryptos" else 252))
    if cat == "indices":                          # OpenBB ne connaît qu'une liste d'indices : sinon cours générique Yahoo
        return premier_qui_marche([
            ("Yahoo indice", yf(obb.yfinance.index.price.historical, s, "obb.yfinance.index.price.historical")),
            ("Yahoo cours", yf(obb.yfinance.equity.price.historical, s, "obb.yfinance.equity.price.historical"))])
    if cat == "cryptos":
        return premier_qui_marche([
            ("Yahoo", yf(obb.yfinance.crypto.price.historical, f"{s}-USD", "obb.yfinance.crypto.price.historical")),
            ("Nasdaq", lambda: mettre_en_forme_prix(obb.nasdaq.crypto.historical(symbol=s, start_date=debut), "Nasdaq (via OpenBB obb.nasdaq.crypto.historical)", 365))])
    if est_us(s):
        return premier_qui_marche([
            ("Nasdaq", lambda: mettre_en_forme_prix(obb.nasdaq.equity.historical(symbol=s, start_date=debut), "Nasdaq (via OpenBB obb.nasdaq.equity.historical)", 252)),
            ("Yahoo", yf(obb.yfinance.equity.price.historical, s, "obb.yfinance.equity.price.historical"))])
    return yf(obb.yfinance.equity.price.historical, s, "obb.yfinance.equity.price.historical")()


def info_yahoo(obb, sym):
    try:
        r = tableau(obb.yfinance.equity.price.quote(symbol=sym)).iloc[0]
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
DIAGNOSTIC = {}
BPA = ("diluted_eps", "diluted_earnings_per_share", "basic_eps", "basic_earnings_per_share", "eps_diluted", "eps")
ACTIONS_DILUEES = ("weighted_average_diluted_shares_outstanding", "diluted_average_shares", "weighted_average_basic_shares_outstanding",
                   "basic_average_shares", "weighted_average_diluted_shares", "diluted_shares_outstanding",
                   "ordinary_shares_number", "share_issued")     # les deux derniers : bilan Yahoo, actions en fin d'exercice
VERSION_COMPTES = 3
RESULTAT_ACTIONNAIRES = ("net_income_attributable_to_common_shareholders", "net_income_common_stockholders", "net_income_to_common", "net_income")


def mettre_en_forme_comptes(df, source, devise_defaut, cle_diag):
    import pandas as pd
    if df.empty:
        raise ValueError("aucun exercice")
    DIAGNOSTIC.setdefault(cle_diag, sorted(map(str, df.columns)))
    df = df.copy()
    df["period_ending"] = pd.to_datetime(df["period_ending"])
    df = df.sort_values("period_ending").tail(4)
    col = lambda r, noms: next((r.get(c) for c in noms if c in r and num(r.get(c)) is not None), None)
    lignes = []
    for _, r in df.iterrows():
        ca = num(col(r, ("total_revenue", "operating_revenue", "revenue")), 0)
        rn = num(col(r, ("net_income", "net_income_common_stockholders", "consolidated_net_income")), 0)
        bpa, calcule = num(col(r, BPA), 2), False
        if bpa is None:                           # pas de BPA publié : résultat des actionnaires / nombre moyen d'actions
            res, nb = num(col(r, RESULTAT_ACTIONNAIRES), 0), num(col(r, ACTIONS_DILUEES), 0)
            if res is not None and nb:
                bpa, calcule = num(res / nb, 2), True
        fy = num(r.get("fiscal_year"))
        lignes.append({"exercice": int(fy) if fy is not None else int(r["period_ending"].year), "cloture": jour(r["period_ending"].date()),
                       "ca": ca, "resultat_net": rn, "bpa_dilue": bpa, "bpa_calcule": calcule,
                       "marge_nette": num(rn / ca) if ca and rn is not None else None,
                       "devise": r.get("reported_currency") or devise_defaut})
    if all(l["ca"] is None and l["resultat_net"] is None for l in lignes):
        raise ValueError("ni chiffre d'affaires ni résultat net")
    for i, l in enumerate(lignes):
        a = lignes[i - 1]["ca"] if i else None
        l["croissance_ca"] = num(l["ca"] / a - 1) if a and l["ca"] is not None else None
    return {"exercices": lignes, "source": source, "maj": maintenant(), "version": VERSION_COMPTES}


def comptes_yahoo(obb, s, dev):
    """Compte de résultat Yahoo. Yahoo n'y met ni BPA ni nombre d'actions : on prend le nombre d'actions du bilan
    (fin d'exercice) pour calculer un BPA approché."""
    import pandas as pd
    df = tableau(obb.yfinance.equity.fundamental.income(symbol=s, period="annual", limit=4))
    source = "Yahoo Finance (via OpenBB obb.yfinance.equity.fundamental.income)"
    if not any(c in df.columns for c in BPA + ACTIONS_DILUEES):
        try:
            bil = tableau(obb.yfinance.equity.fundamental.balance(symbol=s, period="annual", limit=4))
            DIAGNOSTIC.setdefault("yahoo_balance", sorted(map(str, bil.columns)))
            col = next((c for c in ("ordinary_shares_number", "share_issued") if c in bil.columns), None)
            if col:
                bil = bil[["period_ending", col]].copy()
                bil["annee"] = pd.to_datetime(bil["period_ending"]).dt.year
                df = df.copy()
                df["annee"] = pd.to_datetime(df["period_ending"]).dt.year
                df = df.merge(bil[["annee", col]].drop_duplicates("annee"), on="annee", how="left").drop(columns="annee")
                source = "Yahoo Finance (via OpenBB obb.yfinance.equity.fundamental.income et .balance)"
        except Exception as e:
            print(f"[{s} bilan] nombre d'actions indisponible : {type(e).__name__}: {str(e).strip()[:120]}")
    return mettre_en_forme_comptes(df, source, dev, "yahoo_income")


def comptes(obb, v):
    s = v["symbole"]
    yahoo = lambda dev: comptes_yahoo(obb, s, dev)
    if est_us(s):
        return premier_qui_marche([
            ("SEC", lambda: mettre_en_forme_comptes(tableau(obb.sec.income_statement(symbol=s, period="annual", limit=4)),
                                                    "SEC, rapports annuels (via OpenBB obb.sec.income_statement)", "USD", "sec_income")),
            ("Yahoo", lambda: yahoo("USD"))])
    return yahoo(None)                            # Yahoo ne précise pas la devise de publication


def comptes_a_rafraichir(valeurs, anciens, aujourdhui_dt, prioritaires=()):
    """Les actions dont les comptes manquent ou datent de plus d'une semaine, au plus COMPTES_PAR_SOIR.
    Ordre : favoris par défaut sans comptes, puis valeurs sans comptes, puis les comptes les plus anciens."""
    candidats = []
    for v in valeurs:
        if v["categorie"] != "actions":
            continue
        c = (anciens.get(v["id"]) or {}).get("comptes")
        if not c or c.get("version") != VERSION_COMPTES:     # absents, ou d'une version précédente (sans BPA calculé)
            rang, age = (0 if v["id"] in prioritaires else 1 if not c else 2), timedelta(days=99_999)
        else:
            try:
                rang, age = 3, aujourdhui_dt - datetime.fromisoformat(c["maj"].replace("Z", "+00:00"))
            except (KeyError, ValueError, AttributeError):
                rang, age = 3, timedelta(days=10_000)
        if age > COMPTES_AGE_MAX:
            candidats.append((rang, -age.total_seconds(), v["id"]))
    candidats.sort()
    return {i for _, _, i in candidats[:COMPTES_PAR_SOIR]}


# ---------------------------------------------------------------- orchestration
def devise_base(dev):
    if not dev:
        return None, 1
    return SOUS_UNITES.get(dev, (dev.upper(), 1))


def mini_courbe(serie, n=60):
    if not serie:
        return []
    pas = max(1, len(serie) // n)
    pts = [p[1] for p in serie[::pas]]
    if pts[-1] != serie[-1][1]:
        pts.append(serie[-1][1])
    return pts


def collecter_valeur(obb, v, debut, avant, faire_comptes):
    s, cat = v["symbole"], v["categorie"]
    nom, devise = v.get("nom") or avant.get("nom"), avant.get("devise")
    if cat == "cryptos":
        devise = "USD"
    elif cat == "actions":
        devise = "USD" if est_us(s) else DEVISE_SUFFIXE.get(suffixe(s)) or devise
    if (not nom or (cat == "actions" and not devise)) and cat != "cryptos":       # valeur ajoutée hors catalogue
        if cat == "actions" and est_us(s):
            nom = nom or nom_nasdaq(obb, s)
        else:
            n2, d2 = info_yahoo(obb, s)
            nom, devise = nom or n2, devise or (d2 if cat == "actions" else None)
    if cat == "indices":
        devise = None
    etats = {}
    try:
        p = prix(obb, v, debut)
        etats["prix"] = {"ok": True, "source": p["source"].split(" (")[0]}
    except Exception as e:
        p = avant.get("prix")
        etats["prix"] = {"ok": False, "erreur": f"{type(e).__name__}: {str(e).strip()[:240]}", "depuis": (p or {}).get("date")}
        print(f"[{s} cours] échec : {etats['prix']['erreur']}")
    c = avant.get("comptes") if cat == "actions" else None
    if faire_comptes:
        try:
            c = comptes(obb, v)
            etats["comptes"] = {"ok": True}
        except Exception as e:
            etats["comptes"] = {"ok": False, "erreur": f"{type(e).__name__}: {str(e).strip()[:240]}"}
            print(f"[{s} comptes] échec : {etats['comptes']['erreur']}")
    iso, diviseur = devise_base(devise)
    contenu = {**v, "nom": nom or s, "devise": devise, "devise_iso": iso, "diviseur": diviseur, "prix": p, "comptes": c}
    return contenu, etats


def collecter(obb, aujourdhui=None, maintenant_dt=None):
    aujourdhui = aujourdhui or date.today()
    maintenant_dt = maintenant_dt or datetime.now(timezone.utc)
    valeurs, favoris, jours = univers()
    debut = aujourdhui - timedelta(days=jours)
    ancien_meta = lire_json(DATA / "meta.json", {}) or {}
    zone = {}
    for nom, fonction in (("bce", lambda: collecter_bce(obb, aujourdhui)), ("eurusd", lambda: collecter_eurusd(obb, aujourdhui))):
        try:
            ecrire_json(DATA / f"{nom}.json", fonction())
            zone[nom] = {"ok": True, "maj": maintenant()}
        except Exception as e:
            zone[nom] = {"ok": False, "maj": (ancien_meta.get("zone", {}).get(nom) or {}).get("maj"), "erreur": f"{type(e).__name__}: {str(e).strip()[:240]}"}
            print(f"[{nom}] échec : {zone[nom]['erreur']}")

    anciens = {v["id"]: lire_json(DATA / "actifs" / f"{v['id']}.json", {}) or {} for v in valeurs}
    a_rafraichir = comptes_a_rafraichir(valeurs, anciens, maintenant_dt, set(favoris))
    resume, echecs, devises = [], [], set()
    for i, v in enumerate(valeurs, 1):
        contenu, etats = collecter_valeur(obb, v, debut, anciens[v["id"]], v["id"] in a_rafraichir)
        p = contenu["prix"]
        if p is not None or contenu["comptes"] is not None:
            ecrire_json(DATA / "actifs" / f"{v['id']}.json", contenu)
        if not etats["prix"]["ok"]:
            echecs.append({"id": v["id"], "partie": "cours", "erreur": etats["prix"]["erreur"]})
        if etats.get("comptes") and not etats["comptes"]["ok"]:
            echecs.append({"id": v["id"], "partie": "comptes", "erreur": etats["comptes"]["erreur"]})
        if contenu["devise_iso"] and contenu["devise_iso"] != "EUR":
            devises.add(contenu["devise_iso"])
        resume.append({"id": v["id"], "symbole": v["symbole"], "nom": contenu["nom"], "categorie": v["categorie"], "region": v["region"],
                       "devise": contenu["devise"], "devise_iso": contenu["devise_iso"], "diviseur": contenu["diviseur"],
                       "dernier": p["dernier"] if p else None, "date": p["date"] if p else None,
                       "var_jour": p.get("var_jour") if p else None, "var_periode": p["var_periode"] if p else None,
                       "courbe": mini_courbe(p["serie"]) if p else [], "ok": etats["prix"]["ok"],
                       "a_comptes": bool(contenu["comptes"])})
        if i % 25 == 0:
            print(f"... {i}/{len(valeurs)} valeurs")

    change = lire_json(DATA / "change.json", {}) or {}
    taux, erreurs_fx = dict(change.get("taux", {})), []
    for dev in sorted(devises | {"USD"}):
        try:
            df = serie_bce(obb, dev, aujourdhui - timedelta(days=10))
            taux[dev] = {"taux": num(df["close"].iloc[-1], 6), "date": jour(df["date"].iloc[-1].date())}
        except Exception as e:
            erreurs_fx.append(f"{dev}: {type(e).__name__}: {str(e).strip()[:120]}")
            print(f"[change {dev}] échec : {erreurs_fx[-1]}")
    if taux:
        ecrire_json(DATA / "change.json", {"taux": taux, "source": "BCE, cours de référence (1 EUR = x devise)"})
    zone["change"] = {"ok": len(erreurs_fx) < len(devises | {"USD"}), "erreur": " | ".join(erreurs_fx) or None}

    ecrire_json(DATA / "resume.json", resume)
    ecrire_json(DATA / "diagnostic.json", {"genere": maintenant(), "colonnes": DIAGNOSTIC})
    gardes = {f"{v['id']}.json" for v in valeurs}            # valeurs retirées du catalogue ou de config.json
    for f in (DATA / "actifs").glob("*.json"):
        if f.name not in gardes:
            f.unlink()
    ok = sum(1 for r in resume if r["ok"])
    meta = {"genere": maintenant(), "jours_historique": jours, "favoris_defaut": favoris, "zone": zone,
            "nb_valeurs": len(resume), "nb_cours_ok": ok, "comptes_rafraichis": len(a_rafraichir), "echecs": echecs,
            "outil": "OpenBB Open Data Platform 5.0.0 + openbb-yfinance 2.1.0"}
    ecrire_json(DATA / "meta.json", meta)
    return meta


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--verifier" in argv:                     # étape finale du workflow : rouge si rien n'a répondu
        meta = lire_json(DATA / "meta.json", {}) or {}
        n = meta.get("nb_cours_ok", 0) + sum(1 for z in meta.get("zone", {}).values() if z.get("ok"))
        print(f"{meta.get('nb_cours_ok', 0)}/{meta.get('nb_valeurs', 0)} cours à jour, collecte du {meta.get('genere')}.")
        return 0 if n else 1
    print("Chargement d'OpenBB...")
    from openbb import obb
    meta = collecter(obb)
    print(f"Terminé : {meta['nb_cours_ok']}/{meta['nb_valeurs']} cours à jour, {meta['comptes_rafraichis']} comptes rafraîchis, "
          f"{len(meta['echecs'])} échec(s). Données dans {DATA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
