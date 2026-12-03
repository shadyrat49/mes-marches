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

**Les onglets** (en bas de l'écran) :
- **Favoris** ★ : tes valeurs préférées, groupées en indices, cryptos et actions.
- **Marchés** : EUR/USD, taux de la BCE et bourses mondiales.
- **Actions** : environ 115 actions (France, Europe, États-Unis, Asie et autres), avec une recherche et un filtre par région.
- **Cryptos** : les 20 principales cryptos, avec une recherche.

**Choisir tes favoris :** touche l'étoile ☆ à côté d'une valeur, ou en haut de sa fiche. Touche-la de nouveau pour la retirer. Les favoris sont enregistrés sur ton téléphone. Si tu vides les données du navigateur ou réinstalles l'appli, tu repars des favoris par défaut.

**Jour / 1 an :** le bouton en haut des listes choisit la variation affichée, sur la dernière séance ou sur un an.

**En touchant une valeur**, tu obtiens sa fiche :
- la courbe sur 1 mois, 3 mois, 6 mois ou 1 an (glisse le doigt pour lire le cours à une date) ;
- la variation, la volatilité, la pire baisse et l'écart au plus haut ;
- pour une action, les 4 derniers exercices annuels.

Les prix en devise étrangère sont aussi donnés en euros, au cours de la BCE.

**Une valeur manque ?** Le catalogue est dans `collecte/catalogue.json`. Pour tes ajouts, utilise plutôt `config.json` : le lien « modifier sur GitHub » en bas des onglets Actions et Cryptos l'ouvre directement. Ajoute le symbole Yahoo Finance dans la bonne liste, puis **Commit changes**. Il apparaît environ 5 minutes plus tard.

```json
"actions": ["SNOW", "BIC.PA", "VOW3.DE"],
"cryptos": ["PEPE"],
"indices": ["^MDAXI"]
```

Pour trouver un symbole, cherche le nom sur finance.yahoo.com. Les actions étrangères prennent le suffixe de leur Bourse :
- `.PA` Paris ;
- `.DE` Francfort ;
- `.AS` Amsterdam ;
- `.MI` Milan ;
- `.MC` Madrid ;
- `.L` Londres ;
- `.SW` Zurich ;
- `.T` Tokyo ;
- `.HK` Hong Kong ;
- `.TO` Toronto.

Les actions américaines n'ont pas de suffixe. Pour une crypto, mets le code seul (`PEPE`) ; pour un indice, garde le `^`. Tu peux faire jusqu'à 30 ajouts par liste.

**Quand les données changent :** du lundi au vendredi vers 23h17, heure de Paris (0h17 en été). Les comptes annuels sont rafraîchis une fois par semaine, au plus 45 sociétés par soir. Après une première installation, il faut donc 3 soirs pour avoir tous les comptes. Le bouton ⟳ recharge les dernières données publiées.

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
