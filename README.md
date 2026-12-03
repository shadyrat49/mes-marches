# Mes marchés

Une application pour le téléphone qui affiche :
- les taux de la BCE et le cours EUR/USD ;
- les **bourses mondiales** (CAC 40, DAX, S&P 500, Nikkei…) ;
- les **cryptos** (Bitcoin, Ethereum…) ;
- tes **actions**, américaines ou du monde entier : cours sur un an, équivalent en euros, comptes annuels.

Les données sont récupérées chaque soir de semaine avec **OpenBB**, sur les serveurs de GitHub. Tout est gratuit.

Comment ça marche : chaque soir, GitHub lance `collecte/collecte.py`. Ce programme interroge la BCE, le Nasdaq, la SEC et Yahoo Finance avec OpenBB et enregistre les résultats. L'application (`docs/`) les affiche ensuite sur ton téléphone, même hors ligne, avec les dernières données reçues.

Information seulement, pas un conseil d'investissement.

---

## Mise en place (une seule fois, environ 15 minutes, sur ordinateur)

> **Pour ce dépôt, c'est déjà fait.** L'application est publiée sur https://shadyrat49.github.io/mes-marches/ : il ne reste que l'étape 7, l'installation sur le téléphone. Les étapes ci-dessous servent seulement si tu refais l'installation ailleurs.

### 1. Créer un compte GitHub
Va sur https://github.com/signup et crée un compte gratuit. Ton **nom d'utilisateur** apparaîtra dans l'adresse de l'application.

### 2. Créer le dépôt
1. En haut à droite, clique sur **+**, puis sur **New repository**.
2. Nom : `mes-marches`.
3. Choisis **Public**. C'est obligatoire pour la publication gratuite. Ta liste d'actions sera donc visible publiquement : n'y mets rien de personnel.
4. Ne coche rien d'autre, puis clique sur **Create repository**.

### 3. Envoyer les fichiers
1. Décompresse le zip sur ton ordinateur.
2. Sur la page du dépôt, clique sur le lien **uploading an existing file**.
3. Ouvre le dossier `mes-marches` décompressé. Glisse **son contenu** dans la page : `config.json`, `README.md`, et les dossiers `collecte` et `docs`.
4. Clique sur **Commit changes**.

### 4. Ajouter l'automatisation
Le dossier `.github` est souvent ignoré par le glisser-déposer, donc on le crée à la main :
1. Sur la page du dépôt, clique sur **Add file**, puis sur **Create new file**.
2. Dans le champ du nom, tape exactement : `.github/workflows/donnees.yml`. Les `/` créent les dossiers tout seuls.
3. Copie **tout** le contenu du fichier `.github/workflows/donnees.yml` de ce dépôt-ci et colle-le dans la grande zone de texte.
4. Clique sur **Commit changes**, puis encore sur **Commit changes**.

### 5. Activer la publication
1. Dans le dépôt, ouvre **Settings**, puis **Pages** dans le menu de gauche.
2. Sous **Build and deployment**, à la ligne **Source**, choisis **GitHub Actions**.

### 6. Lancer la première mise à jour
1. Ouvre l'onglet **Actions**, puis **Mettre à jour les données** dans la liste de gauche.
2. Clique sur **Run workflow**, puis sur le bouton vert **Run workflow**.
3. Attends environ 5 minutes, le temps qu'OpenBB s'installe. Quand la coche devient verte, ouvre l'exécution : l'adresse de ton application apparaît dans la case **publication**. Elle a cette forme :
   `https://TON-NOM.github.io/mes-marches/`

### 7. Installer l'application sur le téléphone
Ouvre l'adresse sur ton téléphone, puis :
- **Android (Chrome)** : menu **⋮**, puis **Installer l'application** ou **Ajouter à l'écran d'accueil**.
- **iPhone (Safari)** : bouton **Partager** (carré avec une flèche), puis **Sur l'écran d'accueil**.

L'icône apparaît avec tes autres applications. L'appli s'ouvre en plein écran et garde les dernières données si tu n'as pas de réseau.

---

## Utilisation

**Changer ta liste :** sur GitHub, ouvre `config.json`, clique sur le crayon ✏️, modifie, puis **Commit changes**. La mise à jour se relance toute seule ; compte environ 5 minutes.

```json
{
  "indices": ["^FCHI", "^STOXX50E", "^GDAXI", "^FTSE", "^GSPC", "^IXIC", "^N225", "^HSI"],
  "cryptos": ["BTC", "ETH", "SOL"],
  "actions_us": ["AAPL", "MSFT", "NVDA"],
  "actions_monde": ["MC.PA", "AIR.PA", "TTE.PA", "ASML.AS", "7203.T"],
  "jours_historique": 365
}
```

Garde les guillemets et les virgules ; 15 symboles au maximum par liste. Les symboles sont ceux de Yahoo Finance : cherche le nom sur finance.yahoo.com, le symbole est affiché à côté.

- **indices** : `^FCHI` CAC 40, `^SBF120` SBF 120, `^STOXX50E` Euro Stoxx 50, `^GDAXI` DAX, `^FTSE` FTSE 100, `^AEX` AEX, `^IBEX` IBEX 35, `^SSMI` SMI, `^GSPC` S&P 500, `^DJI` Dow Jones, `^IXIC` Nasdaq, `^N225` Nikkei, `^HSI` Hang Seng, `000001.SS` Shanghai, `^BSESN` Sensex, `^BVSP` Bovespa.
- **cryptos** : le code seul (`BTC`, `ETH`, `SOL`, `XRP`, `DOGE`…). Cours en dollars, converti en euros.
- **actions_us** : le symbole américain (`AAPL`, `KO`, `TSLA`…). Cours Nasdaq et comptes SEC, avec Yahoo en secours.
- **actions_monde** : le symbole suivi du suffixe de la Bourse.
  - `.PA` Paris (MC.PA = LVMH) ;
  - `.DE` Francfort ;
  - `.AS` Amsterdam ;
  - `.MI` Milan ;
  - `.MC` Madrid ;
  - `.BR` Bruxelles ;
  - `.L` Londres ;
  - `.SW` Zurich ;
  - `.T` Tokyo (un numéro, ex. 7203.T = Toyota) ;
  - `.HK` Hong Kong ;
  - `.TO` Toronto.

**Quand les données changent :** du lundi au vendredi vers 23h17, heure de Paris (0h17 en été), après la clôture de Wall Street. GitHub retarde parfois ces tâches de quelques minutes. Tu peux aussi relancer à la main depuis **Actions** → **Run workflow**. Dans l'appli, le bouton ⟳ recharge les dernières données publiées.

**Ce que tu vois :**
- **Accueil** : EUR/USD sur un an, taux de dépôt de la BCE sur 5 ans, puis tes listes (bourses mondiales, cryptos, actions) avec la variation sur un an. Chaque prix en devise étrangère est aussi donné en euros, au cours de la BCE.
- **En touchant une ligne** :
  - la courbe sur 1 mois, 3 mois, 6 mois ou 1 an (glisse le doigt pour lire le cours à une date) ;
  - la variation, la volatilité, la pire baisse et l'écart au plus haut ;
  - pour une action, les 4 derniers exercices annuels.

---

## Si quelque chose ne marche pas

- **L'appli dit « La dernière collecte n'a rien récupéré » ou une source est « indisponible »** : dans **Actions**, ouvre la dernière exécution, puis l'étape **Collecter les données**. Chaque source en échec y est écrite avec son erreur. Les données de la veille restent affichées.
- **Une ligne affiche « Introuvable »** : le symbole n'existe pas chez Yahoo ou est mal écrit (oubli du suffixe `.PA`, du `^` d'un indice…).
- **Les cours n'arrivent jamais** : Yahoo Finance et le Nasdaq refusent parfois les requêtes venant de serveurs de cloud comme ceux de GitHub. Pour les actions américaines et les cryptos, une source prend le relais de l'autre automatiquement. Si tout reste vide plusieurs jours de suite, dis-le-moi.
- **GitHub t'envoie un mail « workflow disabled »** : GitHub met en pause les tâches planifiées d'un dépôt resté inactif 60 jours. Va dans **Actions**, puis clique sur **Enable workflow**.
- **L'adresse affiche une erreur 404** : vérifie l'étape 5 (Source sur **GitHub Actions**) et relance l'étape 6.

## Limites à connaître
- **Yahoo Finance n'est pas une source officielle.** Il fournit les indices, les actions hors États-Unis et les cryptos via le module officiel d'OpenBB (`openbb-yfinance`). Il peut changer ou bloquer son accès sans prévenir.
- **Cours de clôture**, pas de temps réel. Les cryptos s'échangent 7 jours sur 7 : tu vois le cours de fin de journée, et leur volatilité est calculée sur 365 jours.
- **Comptes :** ceux des sociétés américaines viennent de la SEC tels que publiés, ceux des autres de Yahoo. Yahoo ne précise pas la devise de publication, qui peut différer de la devise de cotation : par exemple, certaines sociétés de Londres publient en dollars.
- **Conversion en euros :** elle utilise le cours de référence de la BCE du jour. Une devise que la BCE ne publie pas reste sans équivalent en euros.
- Les données publiques peuvent contenir des erreurs.

## Fichiers
| Fichier | Rôle |
|---|---|
| `config.json` | ta liste d'actions |
| `collecte/collecte.py` | récupère les données avec OpenBB (et son module Yahoo) et écrit `docs/data/*.json` |
| `.github/workflows/donnees.yml` | lance la collecte chaque soir et publie l'appli |
| `docs/` | l'application : `index.html`, icônes, mode hors ligne (`sw.js`) |
