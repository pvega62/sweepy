<div align="center">
<pre>
████  █   █  ████  ████  ████  █   █
█     █   █  █     █     █  █  █   █
████  █ █ █  ███   ███   ████   █ █ 
   █  ██ ██  █     █     █       █  
████  █   █  ████  ████  █       █  
</pre>
</div>
<h1 align="center">Sweepy : Outil de recherche d’emploi et d’évaluation des candidats utilisant plusieurs moteurs de recherche.</h1>

<p align="center">
  <strong>Recherche plus intelligente, meilleure, plus rapide et plus efficace.</strong><br>
Épluchage simultané des offres d’emploi sur les principales plateformes, évaluation automatique des CV et rédaction de rapports classés.
</p>

<p align="center">
  <a href="https://github.com/pvega62/sweepy/actions"><img src="https://github.com/pvega62/sweepy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white" alt="Python 3.10 ou une version ultérieure"></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="Licence MIT"></a>
  <a href="https://m8ven.ai/mcp/pvega62-sweepy-07ewva?s=readme"><img src="https://m8ven.ai/badge/mcp/pvega62-sweepy-07ewva?v=a2ea0bac35a4ed6e7512771f55ab2271" alt="M8ven Score"></a>
</p>

<p align="center">
  <a href="#quick-start"><strong>Début rapide.</strong></a> ·
  <a href="#features">Fonctionnalités.</a> ·
  <a href="#job-engines">Moteurs de recherche d’emploi intégrés.</a> ·
  <a href="#portfolio-support">Support pour les portefeuilles professionnels.</a> ·
  <a href="#documentation">Documentation détaillée.</a> ·
  <a href="https://github.com/pvega62/sweepy/issues/new">Possibilité de signaler un problème.</a>
</p>

<p align="center">
  <a href="../README.md">English</a> · <a href="README.es.md">Español</a> · <strong>Français</strong> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ja.md">日本語</a> · <a href="README.ar.md">العربية</a> · <a href="README.zh.md">简体中文</a>
</p>

---

Sweepy est un outil gratuit qui recherche sur les sites d’emploi et évalue chaque offre en fonction de votre CV. Il parcourt les sites web des entreprises ainsi que les plateformes de recrutement, supprime les annonces dupliquées ou expirées, puis génère un rapport classé. Vous pouvez désactiver la vérification des annonces dupliquées pour une seule recherche sans avoir à modifier votre profil. L’assistant de configuration vous permet de lancer des recherches, de paramétrer votre profil et de gérer les tâches associées à Sweepy, comme la gestion de ses moteurs de recherche et des agrégateurs d’informations.

> Pour consulter la version actuelle et l’historique des mises à jour, consultez le fichier **[CHANGELOG.md](../CHANGELOG.md)**.

## <a name="features"></a>Fonctionnalités

- Les recherches sont menées dans les sources soutenues. Les nouveaux profils sont analysés à l’aide de JobSpy ainsi que des plateformes nationales disponibles pour le pays de recherche. Il est également possible d’ajouter des listes d’employeurs spécifiques ou de choisir des listes sélectionnées pour les lecteurs d’outils de recrutement automatisés (ATS) tels que Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Personio et Rippling. Les flux publics et les agrégateurs optionnels permettent d’accéder à davantage de sources. La couverture du marché du travail varie selon le pays et la source ; Sweepy ne prétend pas offrir une couverture complète du marché du travail.
- **Restez dans votre zone de recherche.** Indiquez une ville, un État, une liste de lieux, ou un code postal accompagné d’un rayon. Sweepy exclut les offres dont l’emplacement se trouve en dehors de cette zone et affiche le nombre d’offres éliminées. Laissez tous les autres paramètres de recherche par défaut ; la recherche couvre alors l’ensemble du pays.
- **Fonctionne en dehors des États-Unis.** Toute paysée répertoriée dans le gazetteer GeoNames est prise en charge : `London, UK`, `Santo Domingo, Dominican Republic`, `Kowloon, Hong Kong`, `Timbuktu, Mali`. Le rayon de recherche est exprimé en kilomètres ; les codes postaux (ZIP) n’ont pas de signification dans ce contexte. Chaque requête est envoyée vers le site Indeed correspondant au pays concerné. Pour savoir quels pays sont couverts par Indeed, consultez la section [En dehors des États-Unis](#outside-the-united-states) ; pour connaître les modifications à apporter au profil en cas d’utilisation à l’étranger, consultez la section [Précautions relatives aux paramètres régionaux](https://pvega62.github.io/software/fr/docs/sweepy/locale-caveats).
- **Remplissez la liste des titres pour votre champ.** Les noms des 23 grands groupes SOC sont indiqués par `search.sectors` ; Sweepy recherche les titres de ce champ et reconnaît leurs noms de rôle. Le secteur 53 envoie sept requêtes et reconnaît 37 rôles ; l’ensemble du catalogue envoie 190 requêtes et reconnaît 1 005 rôles.
- **Continue à fonctionner même en cas de défaillance d’un composant.** Chaque composant du système dispose d’un délai d’attente (timeout) ainsi que d’un mécanisme de protection contre les erreurs (circuit breaker). La défaillance d’un seul point de terminaison (endpoint) ne peut ni ralentir l’exécution des tâches ni provoquer la répétition d’une même demande plus de cinq fois.
- **Ajoute plus de moteurs de recherche d’emploi sur demande.** Installez HireHunt, openroles ou jobdrop à l’aide de l’assistant sans quitter le terminal. Chaque moteur proposé est gratuit.
- **Évalue chaque offre d’emploi en fonction de votre CV.** Le système lit le contenu de votre CV sous format PDF ou Word et mesure dans quelle mesure il correspond aux exigences de l’offre.
- **Filtre les liens expirés.** Vérifie chaque URL et supprime les annonces qui n’existent plus.
- **Vérifie la présence de postes dupliqués sur différents sites d’emploi.** Compare les titres de poste, les noms d’entreprises et les localisations normalisés, même si les sites utilisent des URL différentes. Utilisez le marqueur `--no-dedupe` pour conserver toutes les annonces d’un site lors d’une seule vérification.
- **Il ignore les offres que vous avez déjà vues.** La fonction de surveillance quotidienne affiche uniquement les nouveaux postes, et non la liste d’hier. Sweepy supprime les offres signalées pendant une période de quatre jours. Si vous souhaitez les réintégrer dans le rapport, passez la valeur `--include-seen`.
- **Vous dirige vers le CV approprié.** Chaque offre d’emploi est envoyée vers la section du CV conçue pour ce poste, et la fiche correspondante est ensuite marquée par une étiquette de couleur.
- **Votre portfolio fait partie de chaque décision.** Indiquez le chemin vers votre portfolio en ligne, ou un fichier local au format PDF, Word, Markdown, texte, ou HTML. Chaque élément du portfolio est listé dans la fiche correspondante. Lorsque vous postulez pour plusieurs types de postes, conservez un portfolio distinct pour chaque CV.
- **Crée un rapport utilisable.** Produit un fichier PDF présentant des informations sur chaque poste, avec des liens cliquables, ainsi que des fichiers CSV et JSON pour votre suivi personnel.
- **Convertissez le fichier CSV en un outil de suivi des candidatures.** Le fichier CSV se termine par les valeurs `date_applied`, `status`, `interview_stage`, `offer_amount`, `offer_date`, `follow_up_date`, `contact` et `notes`. Remplissez-les à l’aide d’Excel, de Google Sheets ou de Notion. Sweepy copie vos données dans les analyses ultérieures du même profil. Le fichier PDF fournit une liste triée des offres d’emploi, avec des liens pour postuler pour chacune d’entre elles. Le tableau électronique conserve les informations concernant chaque offre au-delà du nombre maximal de lignes autorisé par le format PDF et enregistre vos actions sur chaque offre. Pour désactiver la visualisation des colonnes, utilisez la valeur `export.tracking: false`.

## <a name="quick-start"></a>Début rapide

You need **Python 3.10 or newer**. On Python 3.13, some packages build from source. You may need the Microsoft C++ Build Tools first. See [Installing Sweepy](https://pvega62.github.io/software/fr/docs/sweepy/installation).

```bash
git clone https://github.com/pvega62/sweepy.git
cd sweepy
pip install -e .
sweepy
```

`pip install -e .` installe toutes les dépendances essentielles et enregistre la commande `sweepy` dans le dossier contenant vos scripts Python. Réouvrez votre terminal pour que celui-ci prenne en compte ce dossier. Exécutez `sweepy` pour lancer l’assistant d’installation, ou ajoutez une option de commande comme `sweepy --run`. Vous pouvez également exécuter le script directement avec `python swee.py`.

### <a name="check-changes-before-pushing"></a>Vérifiez les modifications avant de les mettre en ligne

Installez les outils de test une seule fois :

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
```

Activer le hook de pré-envoi pour ce processus d’achat (pre-push hook).

```bash
git config core.hooksPath .githooks
```

Sur macOS ou Linux, exécutez également `chmod +x .githooks/pre-push`.

Avant chaque mise à jour (« push »), le hook :

- Exécute le programme Ruff.
- Exécute l’ensemble de la suite de tests avec une couverture complète.
- L’envoi est arrêté si l’une des vérifications échoue.

GitHub Actions vérifie également les versions 3.10, 3.11 et 3.12 de Python sur Ubuntu.

Cette commande vous permet d’accéder aux quatre moteurs intégrés. L’assistant vous propose les trois moteurs optionnels lorsque vous en avez besoin, et vous n’avez jamais à installer manuellement un second fichier de configuration.

To pull every compatible engine up front instead, add one flag to the same command:

```bash
pip install -e ".[all-engines]"
```

Cela inclut les services HireHunt et openroles dans la même liste. Le symbole `jobdrop` est conservé car ses métadonnées ne peuvent pas être interprétées correctement à côté de JobSpy. Installez HireHunt avec la méthode `sweepy --install-engines jobdrop --allow-engine-conflicts` si vous souhaitez utiliser ses 33 plateformes d’emploi. La section [Moteurs de recherche d’emploi](#job-engines) couvre ces deux services.

Un rayon situé en dehors des États-Unis est représenté par `data/geo/cities.csv`, et l’opération de vérification géographique inclut ce rayon (indiqué à côté de `data/geo/countries.json`). GeoNames recense les villes comptant au moins 15 000 habitants, ce qui couvre la plupart des marchés du travail ; le fichier contenant ces données occupe 3,2 Mo dans le répertoire. Référez-vous à cette liste uniquement lorsque vous souhaitez obtenir une version plus récente des informations.

```bash
python tools/fetch_geo_data.py --all
```

`--all` désigne également les fichiers ZIP et les fichiers contenant des informations sur les villes utilisés aux États-Unis. Ces deux types de fichiers ne doivent pas être pris en compte dans le processus de validation. En cas d’absence de données pertinentes, le système recourt aux tables contenant les informations sur les pays et les villes américaines.

Lancement de `sweepy` ouvre l’interface de l’assistant basée sur des « tuiles ». Utilisez les touches directionnelles pour naviguer entre **Démarer la recherche**, **Créer un profil**, ** charger un profil**, **Paramètres de recherche**, **Boîte à outils de Sweepy** et **Quitter Sweepy**, puis appuyez sur Entrée. Les sous-titres des tuiles indiquent clairement l’action à effectuer (par exemple : **Lancez votre recherche d’emploi maintenant** ou **Ouvrez une recherche que vous avez enregistrée**). La fonction ** Charger un profil** vous permet de sélectionner un profil déjà enregistré pour la prochaine recherche. La boîte à outils contient des outils pour modifier le profil, gérer le moteur de recherche, consulter les journaux d’erreur, obtenir de l’aide, afficher les journaux récents, convertir des documents et mettre à jour l’application. La fonction **Créer un profil** vous demande de saisir votre nom, les postes ciblés, votre localisation et l’emplacement de votre CV. L’assistant enregistre le profil une fois que vous avez terminé. Appuyez sur `sweepy --setup --profile profiles/your_profile.yaml` pour modifier directement un profil.

Les sous-menus s’ouvrent avec **← Retour**, ce qui permet de revenir au menu qui les a affichés. Le raccourci **Esc** fait de même. Lorsqu’on répond à une question, **Esc** réouvre la réponse précédente. À l’intérieur d’un sous-menu, **Esc** permet de monter d’un niveau dans la hiérarchie des menus. Sur le **Launchpad**, **Esc** permet de quitter l’application. **Ctrl+C** permet de quitter l’application depuis n’importe quel endroit.

Pour télécharger le nouveau code lors de la sortie d’une nouvelle version, exécutez :

```bash
sweepy --update
```

Sweepy vérifie votre répertoire distant Git et effectue une mise à jour rapide (« fast-forward »). Il réinstalle automatiquement le fichier `requirements.txt` ainsi que tous les autres modules optionnels que vous avez déjà installés. Il refuse de modifier un répertoire Git contenant des modifications non committées. Pour vérifier une nouvelle version sans rien changer, utilisez plutôt la commande `sweepy --check-update`.

Faites ensuite votre première analyse (sweep).

```bash
sweepy --run
```

`--run` analyse le dernier profil que vous avez enregistré. Pour nommer un autre profil, utilisez `sweepy --profile profiles/your_profile.yaml`.

Désactiver la vérification des doublons pour une seule exécution sans modifier les paramètres du profil :

```bash
sweepy --run --no-dedupe
sweepy --profile profiles/your_profile.yaml --no-dedupe
```

By default, Sweepy keeps one posting when different boards list the same normalized title, company, and location. The Model Context Protocol (MCP) `run_sweep` tool accepts `deduplicate=false` for the same per-run override.

Sweepy masque également les offres d’emploi issues de analyses précédentes. Revoyez-les ou recommencez l’analyse.

```bash
sweepy --run --include-seen      # report earlier postings too
sweepy --run --reset-history     # forget them, then sweep
sweepy --reset-history           # forget the last profile's history and exit
```

Construisez ou mettez à jour un profil automatiquement lorsque vous utilisez le script Sweepy.

```bash
sweepy --setup --non-interactive \
  --name "Alex Rivera" \
  --titles "Technical Writer,UX Writer" \
  --location "New York, NY" \
  --resume C:/resumes/alex.pdf \
  --sources jobspy,openroles \
  --openroles-companies figma,stripe,notion \
  --timeout 120 --no-cache
```

Sweepy valide les moteurs de recherche activés avant d’écrire le fichier. L’absence d’un champ obligatoire est immédiatement détectée et signalée avec une explication. Dans l’assistant interactif, laissez les noms des entreprises définies par OpenRoles vides pour ignorer ce moteur de recherche. Les profils non interactifs qui activent OpenRoles nécessitent tout de même l’utilisation du paramètre `--openroles-companies`. Les paramètres non interactifs couvrent les options `--sources`, `--jobspy-sites`, `--hirehunt-sources`, `--jobdrop-sites`, `--openroles-companies`, `--timeout`, `--cache-ttl`, `--no-cache`, `--history-days`, `--no-history` et `--job-tracking` / `--no-job-tracking`.

Remplissez un fichier de profil lorsque vous préférez utiliser un éditeur plutôt que des questions préétablies ou des appels de fonctionnalités.

```bash
cp profiles/template_custom.yaml profiles/my_search.yaml
# replace the four REQUIRED values, then run the copy
sweepy --profile profiles/my_search.yaml
```

Le document modèle décrit chaque paramètre de configuration ainsi que sa valeur par défaut. Sweepy affiche votre nom, vos titres et votre lieu de résidence avant le début de l’analyse. Une erreur d’orthographe apparaît sur la première ligne du résultat.

Convertir un fichier de CV ou de notes en PDF sans ouvrir de guide d'utilisation :

```bash
sweepy --convert path/to/resume.docx
```

Le fichier `--convert` accepte les fichiers `.docx`, `.doc`, `.txt`, `.md` et `.pdf`. Il en génère une version sous format PDF à côté du fichier d’origine et affiche l’emplacement final de ce nouveau fichier.

Une analyse (sweep) dure de 30 à 90 secondes. Sweepy affiche son avancement au fur et à mesure de son exécution.

1. **Chargez votre profil.**
2. 2. **Découvre les offres d’emploi** sur toutes les plateformes que vous avez activées.
3. 3. **Vérifie la validité des liens** et supprime ceux qui sont expirés.
4. Évaluez chaque poste en fonction de votre CV.
5. **Rédigez votre rapport.**

## <a name="what-you-get"></a>Ce que vous obtenez

Chaque exécution enregistre des fichiers datés dans le dossier `results/`. Les rapports précédents restent à leur place. Une analyse effectuée via MCP ajoute le suffixe `mcp` au nom du fichier (comme illustré dans l’exemple `paralegal_nyc_mcp_2026-10-27-223115.pdf`). La date est affichée selon l’heure de l’ordinateur utilisé. Vous pouvez modifier la valeur de `export.timezone` pour que les fichiers soient nommés selon une autre zone horaire.

- Un rapport sous format PDF. Une fiche par poste, classée selon le score de correspondance, incluant le salaire, les avantages et un lien pour postuler.
- Un fichier CSV. Chaque champ de la fiche, le contenu complet de l’offre d’emploi, ainsi que huit colonnes permettant de suivre l’avancement du processus de recrutement sont copiés par Sweepy lors des analyses ultérieures. Ouvrez ce fichier avec Excel, Google Sheets ou Notion. Définissez la valeur de `export.description_chars` comme un nombre positif si vous souhaitez des fichiers plus légers. Le contenu supprimé est signalé par une note indiquant le nombre de caractères omis.
- Un fichier JSON. Les mêmes données dans un format lisible par d’autres outils.

Ouvrez le [fichier PDF d'exemple](../docs/sample_report.pdf), ou visualisez [la page 1 sous forme d'image](../docs/sample_report.png).

## <a name="job-engines"></a>moteurs de recherche d'emploi

Sweepy intègre quatre moteurs de traitement des données et permet de télécharger trois autres supplémentaires. Le moteur `ats` lit directement les systèmes de suivi des candidats (ATS – Applicant Tracking Systems). Tous les moteurs fonctionnent via le même adaptateur. Les profils des candidats ont la même apparence, quel que soit le moteur utilisé pour trouver l’offre d’emploi.

| Moteur | Disponibilité | Ce qu’il scrape | Proxy | Agent utilisateur | Descriptions |
|---|---|---|---|---|---|
| `jobspy` | Intégré | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, Bayt, Naukri, BDJobs | Oui | Oui | Activer/Desactiver |
| `ats` | Intégré à l’application | Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Recruitee, Personio, Rippling, Built In NYC, Computrabajo | Non | Non | Toujours |
| `free_api` | Intégré | Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas, Working Nomads | Non | Non | Toujours |
| `keyed_api` | Fonction intégrée, clé gratuite | Adzuna, Jooble, USAJobs | Non | Non | Toujours |
| `hirehunt` | Télécharger | LinkedIn, Indeed, Naukri, Internshala, Unstop, ainsi que six plateformes d’emploi (Google Careers, Amazon, Meta, Apple, Netflix, Microsoft) | Non | Non | Toujours |
| `openroles` | Télécharger | Les plateformes Greenhouse, Lever, Ashby, Workday que vous avez sélectionnées | Non | Non | Toujours |
| `jobdrop` | Télécharger | 33 plateformes d’emploi, dont Google, Wellfound, Workday, iCIMS, Dice, USAJobs | Oui | Oui | Activer/Desactiver |

Ces lignes indiquent les informations que chaque « moteur » de recherche d’emploi demande. Les réponses dépendent du réseau depuis lequel la recherche est effectuée. LinkedIn affiche les offres d’emploi même sans compte utilisateur. Indeed et Glassdoor vérifient automatiquement les demandes ; ZipRecruiter répond par « `403` » à toutes les recherches. Une analyse complète recueille des données de LinkedIn, Google Jobs et des plateformes de gestion des candidatures (ATS). Si une source ne fournit aucun résultat, Sweepy enregistre cette information. Le rapport final présente ces manques sous forme de lignes distinctes, et le fichier PDF met en évidence ces absences. Les sections suivantes expliquent le coût de ces opérations ainsi que la manière dont la fonctionnalité « `ats` » gère ces cas.

`jobdrop` signale un conflit de métadonnées avec JobSpy : il utilise la valeur `curl-cffi<0.8`, alors que JobSpy exige la valeur `curl_cffi>=0.16.2`. La valeur utilisée est obsolète. `jobdrop` fonctionne correctement avec la nouvelle version de la bibliothèque, qui contient toujours tous les profils d’imitation nécessaires (`safari17_2_ios`, `chrome120`, `chrome124`).

Même une simple configuration de type `pip install`, dans laquelle rien ne bouge, échoue. `--install-engines all` exclut `jobdrop`. Ajoutez `--allow-engine-conflicts` pour l’installer de la manière recommandée. Les installations se déroulent en plusieurs étapes : d’abord, les exigences liées à l’installation de l’outil principal sont satisfaites (étape `--no-deps`), puis les autres conditions nécessaires sont également remplies (étape `curl_cffi`). Par conséquent, la version de cet outil reste celle fournie par JobSpy (étape `jobdrop`), et les deux moteurs fonctionnent simultanément.

```bash
sweepy --install-engines all
sweepy --install-engines openroles
sweepy --install-engines jobdrop --allow-engine-conflicts
```

`pip check` indique toujours la valeur maximale obsolète de `jobdrop` après l’installation. L’avertissement concerne les métadonnées, et non le code en cours d’exécution.

Ou ouvrez l’assistant et sélectionnez **Sweepy’s Toolbox**, puis **Download job engines**. Cette page affiche la liste des plateformes de recrutement et l’état d’installation de chaque moteur de recherche d’emploi. Avant de lancer l’installation, une demande est affichée (`pip`). Si un moteur manque lors de la création de votre profil, l’assistant propose automatiquement son téléchargement. Sweepy ne lance jamais une installation sans votre confirmation.

### <a name="free-public-feeds"></a>Feuilles de données publiques gratuites

`free_api` lit six points de terminaison (endpoints) qui répondent toutes par des informations publiques : Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas et Working Nomads. Aucun mot de passe, aucun compte, aucun navigateur requis. Une seule demande par flux (feed) par analyse. Jobicy utilise le titre de la recherche comme paramètre `tag`. Les cinq autres points de terminaison affichent une liste de postes récents préétablie.

Le moteur de recherche se lance. Mesure effectuée le 01/12/2026 : 542 offres ont été lues, aucune ne correspondait aux quatorze postes de rédacteur technique ni aux sept postes de gestionnaire de stockage recherchés par ces profils. La même recherche a retourné 170 correspondances pour des postes dans les domaines de l’ingénierie à distance, du design et du marketing, chacun avec des informations complètes. Activez-le si vos postes correspondent à ces catégories.

```yaml
sources:
  free_api:
    enabled: true
    providers: [jobicy, remoteok, working_nomads]
```

Deux limites proviennent des éditeurs, et non de Sweepy : Remotive publie au total seize offres d’emploi et ignore son paramètre `search` ; Arbeitnow affiche les offres sur plusieurs pages en utilisant le paramètre `429` ; Sweepy lit une seule page contenant 300 offres.

### <a name="keyed-aggregators"></a>Agrégateurs de données clés

`keyed_api` mentionne quatre agrégateurs qui proposent une clé d’accès gratuite : Adzuna, Jooble, USAJobs et Findwork. Adzuna indexe les offres d’emploi dans dix-neuf pays, avec des plafonds de salaire spécifiés. Jooble met en réseau des milliers d’offres proposées par des employeurs. USAJobs recense toutes les offres fédérales, que aucun autre agrégateur ne prend en charge. Findwork indexe les postes de travail à distance.

La clé est stockée dans une variable d’environnement, jamais dans un profil. Un profil désigne le service lui-même. L’outil « sweep » lit cette variable. Il faut la définir une seule fois pour toute la session.

```bash
export JOOBLE_API_KEY=your-key          # PowerShell: $env:JOOBLE_API_KEY = "your-key"
sweepy --check-keys
```

| Service | Variables d’environnement | Clé gratuite |
|---|---|---|
| Adzuna | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | https://developer.adzuna.com/ |
| Jooble | `JOOBLE_API_KEY` | https://jooble.org/api/about |
| USAJobs | `USAJOBS_API_KEY`, `USAJOBS_EMAIL` | https://developer.usajobs.gov/apirequest/ |
| Findwork | `FINDWORK_API_TOKEN` | https://findwork.dev/developers/ |

USAJobs envoie un e-mail contenant la clé requise, et son point de terminaison (endpoint) exige l’adresse que vous avez fournie, avec le symbole `USAJOBS_EMAIL` à côté de `USAJOBS_API_KEY`. Un couple manquant ou incohérent entraîne une réponse de type `401`.

`sweepy --check-keys` affiche une ligne pour chaque service : soit `ready (ADZUNA_APP_ID, ADZUNA_APP_KEY)`, soit la variable qui est encore nécessaire, accompagnée du lien d’inscription. Il n’affiche jamais de paires clé-valeur.

`sweepy --check-keys --live` va plus loin : il demande à chaque service prêt à être utilisé de fournir trois enregistrements réels, puis affiche les données retournées par ces services (`USAJobs: key accepted, 3 rows for 'administrative'`, `USAJobs: key rejected` ou `USAJobs: call limit reached (429)`). Un clé qui existe dans l’environnement ne correspond pas aux critères requis par le service ; en cas de refus, cela est signalé pendant l’opération comme une lacune dans la couverture des données.

Nommez les services dans un profil et placez le symbole `enabled` à leur début :

```yaml
sources:
  keyed_api:
    enabled: true
    providers: [adzuna, usajobs]
```

Un profil qui désigne un service dont la variable n’est pas définie s’arrête avant la première demande et affiche la variable ainsi que la page de connexion. Un mot de passe rejeté par le service, ou l’atteinte d’une limite de demandes quotidiennes, entraîne une interruption temporaire du processus ; le balayage des autres services se poursuit alors. Le moteur commence son fonctionnement sans aucune clé définie, ce qui signifie qu’aucune demande n’est envoyée au début.

### <a name="ats-seed-lists"></a>Listes de sélection pour ATS

Neuf outils de lecture proposent des listes d’employeurs optionnelles sous `data/sources/` : Greenhouse, Ashby, Lever, Workable, SmartRecruiters, Workday, Personio et Rippling. Les nouveaux profils ne contiennent pas ces listes. Pour y inclure des listes sélectionnées par l’utilisateur, indiquez leur nom directement ou définissez la valeur de `sources.seed_lists.enabled: true` comme suit.

Built In NYC utilise des chemins de catégories à la place des noms d’employeurs. Définissez `sources.builtinnyc.categories` pour sélectionner directement ces chemins ; une liste vide affiche `data/sources/builtin_categories.txt` uniquement lorsque les listes de référence sont activées.

```yaml
sources:
  seed_lists:
    enabled: true
  greenhouse:
    boards: [] # empty uses the curated list only when seed lists are enabled
```

Les identifiants des panneaux (board IDs) fonctionnent même lorsque les listes de référence (seed lists) ne sont pas utilisées. Un profil qui choisit de participer n’a pas besoin de clé API pour ces lecteurs.

```text
monzo       # 61 postings, UK, GB
cultureamp  # 7 of 25 postings in Australia, AU
deliveroo   # 197 postings, UK/FR/IE, ALL
```

Une ligne se termine par le pays auquel elle s’applique ; si l’employeur recrute à travers plusieurs pays, elle est marquée par `ALL`. Un profil contient les lignes spécifiques à son propre pays, ainsi que les lignes marquées par `ALL`. Une analyse effectuée à Sydney ne prend pas en compte les offres disponibles sur les plateformes de recrutement de Berlin. Une ligne non étiquetée est considérée comme étant destinée aux candidats américains pour Workday, et comme étant ouverte à tous les profils pour les plateformes Greenhouse, Ashby, Lever, Workable et SmartRecruiters.

Les listes de candidats proviennent des données recueillies, et chaque ligne indique le nombre d’offres d’emploi correspondant à ce candidat. La notation `engine_catalog` affiche le nombre total de candidats pour chaque pays, tenu par le lecteur.

### <a name="workday-boards"></a>Les panneaux Workday

Le moteur `ats` lit les données provenant de Workday, tandis que la page des offres d’emploi publiques est récupérée via le moteur JSON. `POST /wday/cxs/{tenant}/{site}/jobs` affiche vingt publications par page. et le chemin de détail retourne le corps de la publication sous la forme de JSON. Aucune clé, aucun navigateur, aucune extraction de données des pages web (page scraping). `data/sources/workday_boards.txt` contient les « semences » vérifiées, une ligne par employeur ; chaque ligne n’est inscrite qu’après que le conseil d’administration ait fourni le nombre de postes disponibles.

```text
nvidia.wd5/NVIDIAExternalCareerSite   # 2000 postings, tech, NVIDIA
```

Les caractères « `limit` » sont affichés en majuscule à partir de la vingtième ligne ; donc chaque carte coûte un seul appel par page. La valeur « `total` » indiquée n’est fiable que sur la première page ; c’est pourquoi la pagination s’arrête lorsqu’on atteint un lot vide (c’est-à-dire un lot ne contenant aucune donnée). Définissez `pages` comme représentant les demandes d’échange pour obtenir une couverture adéquate, et `max_details` comme délimitant le nombre de structures qui envoient la liste concernée.

```yaml
sources:
  seed_lists:
    enabled: true
  workday:
    boards: [] # empty uses curated boards because seed_lists is enabled
    pages: 3
    max_details: 15
    max_boards: 40   # seed mode reads the biggest boards first, capped here
```

Un tableau plus grand que `pages` × 20 affiche les dernières annonces publiées, qui concernent les postes de travail disponibles cette semaine, et non les fonctions que quelqu’un peut exercer. Pour chaque poste, Sweepy utilise un système de recherche spécifique : `searchText` est le système de recherche côté serveur développé par Workday ; une seule requête suffit pour accéder aux informations correspondantes (même si celles-ci se trouvent loin dans la liste). Les résultats de la recherche sont stockés en mémoire car elle est de type « flou » (c’est-à-dire qu’elle ne prend pas en compte des critères très précis). Un tableau qui ne dépasse pas les limites imposées par l’espace disponible sur la page est lu page par page, comme auparavant. Le fait qu’un employeur soit de petite taille n’entraîne aucun coût supplémentaire en termes de requêtes. La configuration `search: false` rétablit la lecture des informations uniquement sur la page actuelle, tandis que la configuration `max_searches` limite le nombre de postes affichés par tableau.

```yaml
sources:
  workday:
    search: true
    max_searches: 6
```

Sans que le paramètre `boards` ne soit spécifié, Sweepy ne lit le fichier de départ (seed file) que lorsque la condition `sources.seed_lists.enabled` est vraie. Il commence par lire le premier site d’emploi de la liste et arrête sa lecture à la position `max_boards` dans la liste des sites à analyser.

Each seed ends with the country it serves, or `ALL` when the employer hires through one board in several countries. A London profile keeps the British seeds and the global ones. A Berlin profile keeps the German seeds and the global ones. Five global boards are live today: Maersk, Salesforce, Cisco, Intel, and PPG, each verified with postings from more than one country. Two Canadian boards, Aviva Canada and BMO, complete the set. Before this, `load_workday_boards` answered a non-US profile with nothing, so the deepest keyless source was empty abroad.

```text
maersk.wd3/maersk_Careers   # 1208 postings, logistics, Maersk, ALL
aviva.wd1/External   # 132 postings, insurance, Aviva Canada, CA
```

Un grand panneau affiche deux mille offres d’emploi, et les vingt premières sont affichées en même temps. Sweepy lit l’état actuel du panneau à la première demande et filtre les résultats en fonction des noms de profil de l’utilisateur, afin que ces vingt offres correspondent bien aux postes disponibles dans sa région. La valeur `states:` annule cette règle de filtrage lorsque le profil couvre plusieurs régions.

```yaml
sources:
  workday:
    states: ["New York", "New Jersey"]
```

Workday ne publie pas toujours le nom de la ville concernée. Certains employeurs indiquent plutôt le nom du site web utilisé, par exemple `NYP/Queens Medical Group`. Des marques indiquant que l’emplacement de la publication est inconnu, et qui laissent la règle « `unknown_location` » du profil décider de ce qui sera affiché. plutôt que de prendre le nom du site pour celui d’une ville située dans un autre État et d’abandonner son emploi…

Ajoutez une ligne portant le numéro « 1 » et contenant la commande suivante : `python tools/probe_workday.py "Employer Name"`, qui teste l’extrémité publique (endpoint) et écrit une ligne uniquement si celle-ci répond.

La liste des employeurs est renouvelable et n’est pas gérée manuellement. La variable `data/sources/workday_candidates.txt` contient 286 employeurs répartis dans 18 secteurs. Parmi eux, on trouve 64 candidats du secteur public (universités et systèmes de santé publique), ainsi que 16 cabinets d’avocats et 11 agences de recrutement. Les lignes relatives aux candidats peuvent inclure le nom exact du site Workday utilisé par ces employeurs lorsque les recherches par nom générique échouent. La vérification des données est effectuée pour chaque employeur.

```bash
python tools/probe_workday_seeds.py                 # hunt the candidates not yet seeded
python tools/probe_workday_seeds.py --merge         # write the boards that answered
python tools/probe_workday_seeds.py --refresh       # re-count the seeded boards
python tools/probe_workday_seeds.py --refresh --prune --merge   # drop boards that stopped answering
```

Environ une réponse sur dix est correcte. C’est le taux d’erreur lorsqu’on essaie de deviner les noms des locataires ; c’est pourquoi aucune ligne du fichier de départ ne contient de données vérifiées concernant le nombre d’offres d’emploi. La fonction `--refresh` relit toutes les informations contenues dans le fichier de départ, car ce nombre peut changer au fil des embauches des employeurs, et un locataire qui change d’hôte cesse de répondre aux demandes d’information.

### <a name="who-a-posting-is-for"></a>À qui s’adresse cette offre d’emploi ?

Les réponses de type « `include_remote: true` » indiquent simplement si un poste de travail peut être situé loin du bureau, et non s’il se trouve sur un autre continent. Un avis d’emploi qui mentionne un pays autre que celui du profil concerné ne sera jamais pris en compte, quel que soit l’endroit où le poste est effectivement situé ; par conséquent, un profil basé à New York ne recevra plus les réponses de types « `Toronto, Canada (Remote)` » et « `Remote - EMEA` ». Le pays spécifié dans l’avis d’emploi provient de la liste « `search.country` » : soit il s’agit d’un code (indiqué par « `US` » ou « `GB` »), soit d’un nom (transmis via « `United Kingdom` » vers « `GB` »). Dans tous les autres cas, le pays correspond à l’un des États américains mentionnés dans le profil. Si l’avis d’emploi ne mentionne qu’une ville étrangère bien connue (par exemple, « `Remote, Hamburg, Berlin, München` »), ce pays sera considéré comme celui de cette ville, sauf si ce même nom désigne également un État américain ; dans ce cas, les réponses de types « `Berlin, CT` » et « `Toronto, OH` » resteront associées aux États-Unis. Un lieu pour lequel le système de classification ne peut pas trouver d’appartenance géographique claire ne sera pas pris en compte, car la suppression de ces annonces pourrait entraîner la perte d’opportunités réelles pour les candidats.

### <a name="disk-footprint"></a>Empreinte disque

Mesuré sur Windows avec Python 3.13 :

| Installez | les paquets sur le disque | Notes |
|---|---|---|
| Core (`requirements.txt`) | 283 Mo | 53 paquets, y compris pandas, pymupdf et le SDK MCP |
| `hirehunt` | +13 Mo | Ajoute des fonctionnalités avancées et le module markdown-it-py |
| `openroles` | +0,3 Mo | Seulement la bibliothèque standard de Python |
| `jobdrop` | 406 Mo | Mené par scipy, playwright, tls-client et selenium |

L’installation complète des moteurs compatibles occupe environ **310 Mo** de mémoire. L’ajout du fichier `jobdrop` porte la taille totale à environ **716 Mo** avant le téléchargement dans le navigateur.

Les fichiers binaires du navigateur se trouvent en dehors de l’environnement Python et sont chargés la première fois qu’on l’utilise.

- La version de Chromium conçue par le dramaturge pèse environ **710 Mo** (Chromium ainsi que son environnement de travail sans interface graphique).
- Un ensemble complet de logiciels Playwright, incluant Firefox et WebKit, occupe environ **1,2 Go** de mémoire.
- Camoufox, qui utilise la chaîne de chemin « `jobdrop` » pour ses fonctions de discrétion, télécharge une version de Firefox mise à jour lors de son premier lancement.

Sweepy exécute tous les moteurs intégrés sans nécessiter un navigateur web. L’installation de base ne consomme donc aucun espace supplémentaire.

Listez les moteurs et leur état d’installation à tout moment :

```bash
sweepy --list-engines
```

`openroles` lit les plateformes que vous spécifiez et nécessite les noms des entreprises concernées. Il prend en charge Workday ainsi que les autres plateformes natives, et ne requiert aucun mot de passe ou clé d’accès.

Sweepy ne comprend pas d’outil moteur payant. Apify a été supprimé : son seul rôle était de récupérer des données de LinkedIn, ce que JobSpy fait déjà, sans nécessiter de mot de passe ni de compte utilisateur.

L’installation d’un moteur ne suffit pas à l’activer. Il faut l’ajouter à un profil de trois manières possibles :

1. **Assistante (Wizard).** Exécutez `sweepy`, sélectionnez **Sweepy’s Toolbox**, puis **Gérer les moteurs de recherche d’emploi** (Manage job engines), et enfin **Sélectionner les moteurs et leurs paramètres** (Choose engines and settings). Les moteurs installés sont indiqués par une étiquette `[installed]`. Cochez-en un, et l’assistante vous demandera ses paramètres.
2. **Modification du profil.** Chargez votre profil, puis sélectionnez **Gérer les moteurs de recherche d’emploi** à partir de l’écran d’affichage.
3. 3. **Ligne de commande.** Indiquez le nom du moteur dans `--sources` et fournissez ses paramètres :

```bash
sweepy --setup --non-interactive --profile profiles/your_profile.yaml \
  --sources jobspy,ats,jobdrop --jobdrop-sites linkedin,indeed,wellfound
```

Each route validates the engine's settings before it writes the file. A missing value, such as `openroles` company slugs, fails with the reason instead of saving a broken profile.

### <a name="choosing-boards"></a>Choix des plateformes d’emploi

L’étape de la plateforme du guide de profilage liste tous les sites que Sweepy peut rechercher, classés par le moteur qui les gère, ainsi que les sites nationaux correspondant à l’adresse que vous venez de saisir. Les 79 sites en tout sont affichés en un seul endroit, et non seulement les 14 initiaux.

| Groupe | Sites d'emploi | Tag |
|---|---|---|
| `jobspy` (8) | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, Bayt, Naukri, BDJobs | `built in` |
| `ats` (12) | Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Personio, Recruitee, Rippling, Built-In-NYC, Computrabajo, Local Job Boards | `built in` |
| `free_api` (6) | Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas, Working Nomads | `built in` ; et ces services restent inactifs tant que les profils n’ont pas spécifié leurs sources de données (feeds). |
| `keyed_api` (4) | Adzuna, Jooble, USAJobs, Findwork | `built in` ; et cette liste reste inactive tant qu’une clé spécifique n’est pas définie dans l’environnement. |
| `hirehunt` (12) | LinkedIn, Indeed, Naukri, Shine, Internshala, Unstop, Google Careers, Amazon, Meta, Apple, Netflix, Microsoft | `needs download` Jusqu’à l’installation. |
| `openroles` (4) | Greenhouse, Lever, Ashby, Workday | `needs download`, et les noms des entreprises concernées. |
| `jobdrop` (33) | Google, Wellfound, Workday, iCIMS, Dice, USAJobs, Handshake, et d’autres | `needs download` ; ces outils entrent en conflit avec JobSpy. |

Each row shows its engine and install state, such as `Indeed  [jobspy · built in]` or `Wellfound  [jobdrop · needs download]`. National boards appear in their own `locale_boards` group for the location's country (for example `Reed  [national · GB]` in London or `MyCareersFuture  [national · SG]` in Singapore); new profiles select the boards available for their search country. You see the tag before you commit to the choice. Tick a board from an engine with no local install and the wizard prints the command that installs it. An installed engine shows `installed` instead. Reopening a saved profile shows its current boards already ticked. Sweepy keeps a board from an uninstalled engine in the profile, and the sweep skips that engine with a warning until the install finishes.

À l’intérieur de **Sweepy’s Toolbox > Gérer les moteurs de recherche d’emploi > Choisir les moteurs et les paramètres**, la sélection de `ats` affiche la liste des lecteurs de données provenant des systèmes ATS, les paramètres relatifs aux plateformes nationales, ainsi qu’une option pour s’abonner à des listes d’employeurs sélectionnées manuellement. Les identifiants des plateformes d’employeurs continuent de fonctionner même si cette option n’est pas activée. La sélection de `free_api` affiche la liste des sources d’informations publiques.

### <a name="engine-settings"></a>Paramètres du moteur

```yaml
sources:
  enabled: [jobspy, ats, openroles]
  seed_lists:
    enabled: false
  greenhouse:
    discovery: broad
    concurrency: 20
  openroles:
    ats: [greenhouse, lever, ashby, workday]
    companies: [figma, stripe, notion]
  jobspy:
    sites: [linkedin, indeed, google]
    request_delay_seconds: 1
    rate_limit_retries: 1
  jobdrop:
    sites: [linkedin, indeed, google, glassdoor]
    headless: true
    fetch_descriptions: true
    proxies: ["user:pass@host:port"]
cache:
  enabled: true
  ttl_seconds: 3600
history:
  enabled: true
  retention_days: 4
  match: url+role
  path: null
orchestrator:
  timeout_per_source_seconds: 180
  circuit_breaker:
    failure_threshold: 5
    cooldown_seconds: 30
```

Les profils plus anciens continuent de fonctionner. Les valeurs booléennes sous `sources.jobspy` permettent toujours d’activer ou de désactiver les différents services JobSpy. Lorsqu’un profil ne contient pas la valeur `sources.enabled`, Sweepy exécute automatiquement JobSpy et active les services correspondants pour le pays de recherche. Les lecteurs des systèmes ATS des employeurs nécessitent des identifiants de service spécifiques (board IDs) ou l’option `sources.seed_lists.enabled: true` explicite.

- Les descriptions des offres restent affichées par défaut. Le système d’évaluation compare le texte de l’offre avec votre CV. Désactivez `fetch_descriptions` uniquement si vous souhaitez obtenir des résultats plus rapides, même en cas de correspondances moins pertinentes.
- LinkedIn autorise l’ajout d’un second élément entre les titres des annonces. JobSpy envoie une seule demande par titre ; cependant, plusieurs demandes consécutives déclenchent le système de limitation mis en place par LinkedIn. Un titre refusé ne contribue en rien à la réalisation de cette victoire complète (ou « sweep »). Une valeur de type `sources.jobspy.request_delay_seconds` est par défaut égale à 1 ; une valeur de type `429` bénéficie d’une tentative de réexécution après environ huit secondes. Définissez `rate_limit_retries: 0` pour désactiver la réessai, et `rate_limit_backoff_seconds` pour modifier le temps d’attente.
- La serre peut afficher une liste plus complète des tables sur demande. `sources.greenhouse.boards` Indiquez les noms des tables que vous souhaitez. Définissez également que la valeur `sources.greenhouse.discovery: broad` parcourra l’ensemble des 619 éléments contenus dans la liste `data/sources/greenhouse_slugs_broad.txt`. l’application Sweepy ajoute automatiquement à votre profil toutes les planches dont le nom a déjà été saisi. La valeur «`sources.greenhouse.concurrency`» définit le nombre de fichiers que Sweepy peut lire en même temps : 20 en mode « large », et 1 dans tous les autres modes. Une enquête approfondie recueille délibérément un grand nombre de réponses du type « 404 ». Le rapport affiche le nombre d’échecs ainsi que les dix premiers résultats défavorables (« slugs ») dans une seule mise en garde, plutôt que d’une ligne pour chaque carte.
- Les proxy restent activés (« opt-in ») pour chaque moteur de recherche d’emploi. L’assistant les lit à partir d’un fichier ou en accepte un directement ; le mot de passe est masqué pendant la saisie et leur contenu n’est jamais affiché. Le paramètre `hirehunt` n’offre pas d’option pour définir un proxy, donc Sweepy affiche une alerte lorsque un profil en configure un.
- La mémoire cache est activée par défaut. Une requête répétée avec les mêmes moteurs et les mêmes paramètres affiche les résultats précédents pendant une heure. Veuillez la vider en utilisant `cache.enabled: false`, ou réduire sa durée d’activation en utilisant `ttl_seconds`.
- Les délais d’attente (« timeouts ») s’appliquent uniquement aux éléments de la page actuelle. Python ne peut pas interrompre un thread qui est déjà bloqué à l’intérieur d’une appel de bibliothèque. Sweepy cesse d’attendre et poursuit son exécution ; chaque bibliothèque applique ensuite ses propres délais d’attente internes.
- Le disjoncteur ignore les moteurs en panne. Après cinq échecs consécutifs, Sweepy cesse de solliciter ce moteur pendant 30 secondes et l’indique dans `skipped_sources`.

### <a name="runtime-at-national-scale"></a>Exécution à l’échelle nationale

Les lecteurs de plateformes d’annonces de emploi nécessitent une demande par employeur, quel que soit le contenu recherché ; ils permettent donc d’accéder à un large éventail d’offres. Les moteurs de recherche d’emplois, quant à eux, nécessitent une demande par poste et par lieu ; ils fournissent ainsi des résultats plus ciblés.

```yaml
search:
  locations: ["New York, NY", "Newark, NJ", "Elizabeth, NJ"]
  primary_location: "New York, NY"   # optional; defaults to `location`, then the first city
  max_queries: 12
  max_query_pairs: 12                # titles x locations; 0 disables the cap
report:
  max_postings: 300                  # PDF ceiling; 0 = no ceiling
```

- Un métro mène à Indeed, LinkedIn et autres plateformes similaires. `primary_location` sélectionne la première option, puis `search.location`, ensuite la première entrée présente dans `search.locations`, et enfin l’option liée au format ZIP. Le filtre géographique couvre toujours toutes les villes que vous avez mentionnées.
- **A ZIP and radius override a lone city.** `zip` with `radius_miles` expands to every city inside the circle, and a `location` beside it joins the list. A profile that named `New York, NY` with 25 miles of `11101` used to filter on the city alone, which dropped Brooklyn, Queens, and Jersey City; it now keeps 147 of 325 postings instead of 77.
- **`max_query_pairs` délimite la portée de l’opération de multiplication.** Le nombre de postes proposés par profil ne doit pas dépasser un plafond fixé. Un profil qui mentionne trois métropoles envoie donc quatre offres par métropole, et non douze comme prévu initialement.
- Le fichier PDF affiche uniquement les premières cartes, tandis que le fichier CSV conserve toutes les lignes. La valeur par défaut pour `report.max_postings` est 300, ce qui détermine le nombre de lignes à partir desquelles le PDF est généré ; la valeur par défaut pour `report.max_cards` est 24, ce qui indique le nombre de cartes à afficher. Le fichier CSV conserve également toutes les lignes du fichier source.
- Le cache se nettoie automatiquement. Chaque exécution supprime les lignes situées après la position `cache.ttl_seconds` et ne conserve qu’un maximum de 2 000 lignes ; par conséquent, un profil national ne peut pas faire augmenter la taille du fichier de manière illimitée.

### <a name="outside-the-united-states"></a>En dehors des États-Unis

Sweepy lit les noms de lieux à partir d’un recueil de géographie contenant 34 255 villes réparties dans 244 pays, ainsi qu’une table des pays comprenant 252 entrées avec leurs subdivisions. Ainsi, un profil rédigé pour Londres est traité de la même manière qu’un profil rédigé pour New York.

```yaml
name: "London Sales"
search:
  titles: ["Account Executive", "Sales Manager"]
  location: "London, UK"       # or "London, ENG, GB"
  radius_km: 40                # kilometres; a US profile uses radius_miles
  country: GB                  # optional: derived from the place otherwise
```

- Un rayon peut être utilisé sans avoir besoin d’informations supplémentaires (type « ZIP code »). L’option `radius_km` permet de définir un rayon autour d’une ville spécifique ; ce rayon s’applique alors à toutes les villes situées à l’intérieur de ce cercle. L’option `radius_unit` remplace la valeur par défaut : les miles pour les profils américains et les kilomètres pour tous les autres pays. L’option `data/geo/cities.csv` permet une extension plus large du rayon, mais elle consomme 3,2 Mo de mémoire lors de l’application de la commande de validation (« checkout »). Exécutez l’option `python tools/fetch_geo_data.py --all` pour rafraîchir les données.
- Les noms ambigus doivent être résolus sur la base de preuves, et non de suppositions. Les éléments `Berlin, CT`, `Hamburg, PA` et `Toronto, OH` doivent être traités conformément aux conventions américaines. Les éléments `Berlin, Germany` et `Toronto, Canada` doivent être résolus en fonction des contextes internationaux. Un nom qui pourrait appartenir à deux pays et ne contient aucune information supplémentaire doit être ignoré ; dans ce cas, l’annonce reste visible. L’espace vide présent dans certains champs laisse la recherche ouverte aux sites américains. Il suffit d’écrire `London, UK` ou de définir `country: GB` pour rediriger la recherche vers le bon site. Les modifications sont enregistrées dans le journal des opérations.
- **`min_salary` représente la monnaie du pays du profil.** Sweepy ne prend pas en charge les taux de change. Une offre tarifée dans une autre monnaie n’est jamais exclue, même si son prix est inférieur au seuil minimum, car un taux obsolète pourrait masquer des offres réelles.
- Chaque requête est envoyée au site Indeed correspondant au pays concerné. La commande `country: GB` s’applique au site indeed.co.uk ; le site américain n’est pas sollicité. Indeed propose des services dans 71 des 252 pays. Pour les autres pays (y compris la République dominicaine, le Laos, le Mali et la Russie), les données sont obtenues via LinkedIn. Le rapport indique alors l’écart entre les informations disponibles sur ces sites et celles qui devraient être fournies par Indeed, plutôt que de ne rien afficher du tout.
- La transmission des informations omet les canaux qui n’existent pas dans le contexte local. L’analyse effectuée à Londres relie les éléments indiqués par `uk.indeed.com` et exclut ZipRecruiter, GovernmentJobs et Craigslist, car ces derniers ne sont pas disponibles en Amérique du Nord (comme indiqué par `www.indeed.com` et `london.craigslist.org`). Dans un pays où Indeed n’est pas présent, la section correspondante est vide, et le rapport explique pourquoi.
- Une « graine » de Workday appartient à un pays spécifique, ou à tous les pays. Un profil lit les informations liées au pays pour lequel il a été créé, ainsi que les données communes à tous les pays ; si un pays n’a pas de données propres, le système ne tente pas de récupérer des informations pour ce pays (par exemple, en envoyant une demande aux serveurs situés à Ohio). Aujourd’hui, treize des 46 sources de données vérifiées fournissent des informations en dehors des États-Unis : Maersk, Salesforce, Cisco, Intel, PPG, Mastercard, ASML, Sony, Blackstone et Bain Capital, ainsi qu’Aviva Canada, BMO et CIBC.
- Les titres des offres d’emploi suivent la langue locale du pays concerné. Un secteur dispose de titres spécifiques pour chaque région : `sales assistant` et `staff nurse` pour le Royaume-Uni, `ejecutivo de ventas` et `enfermero` pour l’Espagne et l’Amérique latine, ainsi que des équivalents en français, allemand, portugais et italien pour les postes de vente. Neuf langues locales sont disponibles : `en-GB`, `en-CA`, `es`, `fr`, `de`, `pt`, `it`, `sv` et `nl`. Le pays sélectionné dans la case `location` détermine les titres utilisés. Un profil pour Londres nécessite l’utilisation du titre `staff nurse`, tandis qu’un profil pour Santo Domingo utilise le titre `ejecutivo de ventas` sans aucune autre configuration supplémentaire. L’utilisation d’un titre local implique un coût supplémentaire ; la valeur par défaut (`max_locale_queries`) indique le nombre de titres envoyés, tandis que les autres options permettent toujours de reconnaître toutes les offres. La case `locale` peut être utilisée pour surcharger ces règles, et la case `title_aliases` pour ajouter des titres manquants dans certains secteurs. Le système Sweepy recherche également ces titres locaux.
- **Seventeen sectors speak British English, and three speak Canadian.** A London warehouse profile now searches `warehouse operative`, `transport manager`, and `distribution centre manager`. A British hospital searches `healthcare assistant` and `carer`. A Toronto clinic searches `registered practical nurse`. Canadian English sits in its own `en-CA` block because it shares most titles with the American list. A sector with no `en-GB` block keeps the canonicals. An American sweep sends exactly the queries it sent before. Swedish and Dutch sit in the four sectors that hire across those markets: computer and mathematical, sales, office and administrative support, and transportation.

#### <a name="national-boards"></a>Tables nationales

Computrabajo couvre l’Amérique latine, car c’est le site qui s’adresse spécifiquement à cette région. Quelques autres plateformes proposent des services au niveau national ; Sweepy prend également en charge ces dernières. Chacune de ces plateformes s’adresse à un pays précis, et c’est le « country gate » (le système de gestion des pays) qui décide quel site sera utilisé pour répondre aux demandes des utilisateurs.

```yaml
sources:
  locale_boards:
    enabled: true          # off by default; turning it on reads only your country's board
    sites: ["ba"]          # optional; empty means every board that serves your country
    max_searches: 6        # titles asked of the board per sweep
    max_details: 8         # posting pages read per sweep, across every title
```

| Plateforme | Pays | Accès | Ce qu’elle retourne |
|---|---|---|---|
| `mcf` MyCareersFuture | Singapour | Poste ouvert (aucun critère de sélection particulier) | Le salaire est obligatoire par la loi. La fourchette de rémunération est indiquée de manière structurée, en fonction du district et de la date de publication de l’offre d’emploi. |
| `ba` Recherche d’emploi via l’agence | Allemagne | La clé envoyée par l’application web de l’agence elle-même | Les offres d’emploi signalées par les employeurs allemands à l’agence, accompagnées du texte complet de l’annonce depuis l’extrémité détaillée. |
| `mjm:ng` MyJobMag | Nigeria | Open, no key | Twenty cards a page, and each posting page publishes a schema.org `JobPosting` with the city, the state, and the date |
| `mjm:ke` MyJobMag | Kenya | Offre d’emploi ouverte (pas de critère de sélection spécifique) | Le même lecteur est utilisé pour consulter ces pages. Les pages kényanes ne contiennent pas de blocs structurés (schémas de données). La ville est indiquée dans la ligne de informations sur la page elle-même. |
| `mjm:za` MyJobMag | Afrique du Sud | Offre ouverte, sans critère de sélection particulier | Le même lecteur… à nouveau, en rands. |
| `cj` CareerJunction | Afrique du Sud | Offre d’emploi ouverte ; aucune condition spécifique requise pour postuler. | Vingt-cinq annonces par page, chacune indiquant la fourchette de salaires, la ville et la date de publication. |
| `tnj` Tanitjobs | Tunisie | Accès libre (pas de clé requise) | Cartes en français indiquant l’employeur et la ville |
| `jobtech` Arbetsformedlingen | Suède | Offre d'emploi ouverte (pas de critère de recherche spécifique) | L’API de recherche publique de l’agence permet de rechercher des offres par ville, profession, type de rémunération et texte de l’annonce. |
| `reed` Reed | Grande-Bretagne | Ouvert à tous ; pas de conditions particulières pour postuler. | Vingt-sept cartes par page, chacune indiquant la fourchette de salaires, la ville et le poste offert. |
| `jobbank` Job Bank Canada | Canada | Offre d’emploi ouverte ; aucune condition spécifique requise. | Le site de l’administration fédérale canadienne propose vingt-cinq offres d’emploi par page, indiquant le salaire et la ville où le poste est situé. |
| `talentca` Talent.com Canada | Canada | Offre ouverte ; aucune condition spécifique requise | Vingt offres par page ; la fourchette de salaires est indiquée dans l’icône correspondante à chaque offre. |
| `elempleo` Exemple | Colombie | Document ouvert (sans clé de sécurité) | Vingt cartes par page ; chaque carte présente l’employeur ainsi que la date de publication du document. |
| `empregos` Empregos.com.br | Brésil | Offre d’emploi ouverte ; aucune condition spécifique requise | Vingt annonces par page, avec les informations de l’employeur pour chaque offre. |
| `bayt` Bayt | Émirats arabes unis | Offre ouverte (aucun critère de sélection spécifique) | Trente postes par page ; chaque poste indique la ville, le pays et la fourchette de salaire. |
| `jbm:gh` Jobberman | Ghana | Ouvert, sans clé. | Vingt cartes par page ; la ligne des badges indique le nom de la ville, le type d’emploi et le salaire. |
| `jbm:ng` Jobberman | Nigeria | Offre ouverte, pas de critère de sélection particulier | Le même lecteur sur le serveur nigérian ; paiement en naira |
| `jwk` Jobweb Kenya | Kenya | Offre d’emploi ouverte à tous | Vingt-quatre annonces par page, avec la ville et la date de publication. |
| `jobswa` Emplois en Australie-Occidentale | Australie-Occidentale | Offres d’emploi ouvertes à tous ; aucune condition particulière requise. | Le comité du gouvernement de l’État ; les offres sont réservées exclusivement à l’Australie-Occidentale. Deux remarques importantes : la page contient cinq champs cachés, et les résultats sont affichés sous forme de flux de données (type « Turbo Stream »). |
| `ethical` Emplois éthiques | Australie | Postes disponibles ; aucune compétence spécifique requise pour postuler. | Trente cartes par page, chacune indiquant la région, le quartier et l’employeur. Il s’agit du seul guide national à être facilement lisible et couvrant à la fois Sydney et Melbourne. |
| `qldjob` SmartJobs Queensland | Queensland | Poste ouvert (aucun critère de sélection particulier) | Le conseil gouvernemental de l’État a effectué des recherches parmi les candidats disponibles (`in_position`). Seuls les postes dans le secteur public sont concernés : une seule offre d’emploi dans tout l’État.
| `nzgovt` Emplois du gouvernement néo-zélandais | Nouvelle-Zélande | Ouverts | Ce tableau concernant le secteur public indique l’employeur, la ville, la date de publication et la tranche de salaire en dollars néo-zélandais. La barre de recherche `robots.txt` permet de naviguer facilement à travers les résultats. |

L’Afrique méritait sa propre ligne dans ce tableau, car le continent compte quatre sites Indeed pour cinquante-huit pays. Selon les données du 01 décembre 2026, une analyse effectuée à Lagos a révélé 28 offres d’emploi, alors que le site d’emploi national n’en affichait aucune ; une analyse similaire à Nairobi a identifié 13 offres, bien que le pays ne dispose pas de site d’emploi officiel. Les deux fichiers CSV contenaient tous les deux le marqueur `MyJobMag` dans chaque ligne.

Vingt-et-un sites d’emploi couvrent six continents. Vingt d’entre eux ont répondu à la question « `Sweepy/2.4` » avec des offres d’emploi en date du 01 décembre 2026, et un seul a répondu à la question « `nzgovt` » en date du 02 décembre 2026 :

| Continent | Sites d’emploi |
|---|---|
| Amérique du Nord | `jobbank`, `talentca` |
| Amérique du Sud | `elempleo`, `empregos`, ainsi que les dix-huit pays couverts par Computrabajo |
| Europe | `ba`, `jobtech`, `reed` |
| Asie | `mcf`, `bayt` |
| Afrique | `mjm` (trois hôtes), `cj`, `tnj`, `jbm:gh`, `jbm:ng`, `jwk` |
| Océanie | `jobswa`, `ethical`, `qldjob`, `nzgovt` |

Chaque plateforme répond selon son propre vocabulaire ; Sweepy s’adapte lorsque l’index utilisé par la plateforme est inhabituel. Par exemple, Jobs WA recherche des emplois un par mot. Le 01/12/2026, la requête `sales associate` a retourné cinq résultats, aucun n’a été conservé ; la requête `sales` a retourné douze résultats, deux seulement ont été conservés. La plateforme déclare maintenant utiliser l’index `head_word: true`. La fonction « sweep » demande à la plateforme le mot qui figure en tête de chaque offre d’emploi et fusionne les résultats dupliqués en une seule réponse. De plus, Sweepy utilise ses propres termes pour désigner les différents types de postes (`retail`, `shop`, `store`, `customer service`) ; ainsi, le terme `Shop Supervisor` est interprété comme désignant un poste de vente. Un profil qui spécifie l’option `sources.locale_boards.queries` annule ces règles et envoie directement le contenu saisi par l’utilisateur.

Un site d’emploi peut également indiquer le temps nécessaire pour effectuer une recherche. La page de recherche de Bayt pèse 237 Ko et prend 22 secondes à charger depuis ce réseau ; par conséquent, la valeur par défaut de 20 secondes a expiré avant même que la première réponse ne soit affichée. Bayt indique désormais un temps de chargement de 45 secondes. Une recherche menée à Dubaï a permis de trouver 27 offres, alors qu’auparavant aucune n’était visible. Le problème est similaire pour MyCareersFuture : une seule réponse pèse entre 135 et 253 Ko et prend entre 8 et 13 secondes à charger. Avec une valeur par défaut de 20 secondes, la lecture des résultats a pris plus de temps que prévu, provoquant l’arrêt temporaire de la recherche pour toute la durée de cette dernière. MyCareersFuture indique également un temps de chargement de 45 secondes. Un site qui utilise un bot pour répondre aux demandes génère une erreur spécifique au lieu de signaler un marché vide.

A board that covers part of a country declares its `regions`. `jobswa` declares `WA` and `qldjob` declares `QLD`, so a Sydney or Melbourne profile skips both and reads nothing from them; before the gate, a Sydney report carried three Perth postings. The national board, `ethical`, declares no region and answers every Australian profile.

L’Australie a été le marché le plus difficile à couvrir, et la raison en est principalement l’offre d’emplois plutôt que les problèmes techniques liés à l’analyse des données. Les mesures ont été effectuées le 01/12/2026 en utilisant l’agent déclaré : SEEK. Les pages web d’Indeed, d’Adzuna, de CareerOne, de I Work for NSW et de Jobs TAS retournaient un code d’erreur 403. Jora, Workforce Australia et Career VIC interdisent l’accès à leurs données de recherche via le fichier robots.txt. APS Jobs renvoyait un code d’erreur 404. Careerjet affichait un code 200, mais aucune offre d’emploi n’était visible sur la page. Les services suivants ont fourni des résultats corrects : Indeed via JobSpy, l’API officielle d’Adzuna avec une clé gratuite, Jobs WA pour le secteur public de l’Australie-Occidentale, SmartJobs Queensland pour le secteur public du Queensland, et Ethical Jobs, l’organisation à but non lucratif nationale.

Les données ont été mesurées après que les deux lecteurs aient effectué une recherche chacun (une recherche représentée par `sales associate` ou `sales assistant`) dans chaque ville.

| Ville | Offres d’emploi | À l’intérieur de la ville | Avant |
|---|---|---|---|
| Sydney | 13 candidats proposés par Ethical Jobs | 9 | 0 |
| Melbourne | 13 candidats proposés par Ethical Jobs | 3 | 0 |
| Brisbane | Offre proposée par Ethical Jobs | 1 | 0 |
| Perth | 13 offres de Ethical Jobs, 3 offres de Jobs WA | 2 | 3 |

Ethical Jobs is where Australia's sales work actually sits on a readable board: charity retail. The Sydney rows are `Shop Assistant` postings from St Vincent de Paul across Brookvale, Surry Hills, Greystanes, Mosman, and North Parramatta, plus `Store Manager` at Caringbah and Glebe, `Inside Sales Representative` at Rydalmere, and a `Customer Service Sales Specialist` role in Parramatta. The site's index demands every word of a query: `sales associate` answered zero tiles while `sales` answered thirty. The board therefore declares `head_word: true`, and its alias list is what lets a `Shop Assistant` count as sales work.

That leaves two honest limits. Private retail hiring still happens on SEEK and Indeed, and Sweepy reads it only through Indeed, or through Adzuna once a free key is set. And SmartJobs Queensland is a public-sector board: its entire state supply of sales titles is one posting. A Queensland sales profile gains its rows from Ethical Jobs, not from the government board.

Le journal nomme cette plateforme « un marché », même si le bloc correspondant n’est pas encore activé (indiqué par le code `Locale board MyCareersFuture serves SG; set sources.locale_boards.enabled: true to read it.`). Un pays qui ne dispose pas encore de telle plateforme mentionne ce fait une seule fois, puis passe à autre chose.

Soixante plateformes ont été évaluées le 01 décembre 2026, dix par continent. La plupart n’ont pas été prises en compte, car un refus constitue en soi une réponse.

| Plateforme | Pays | Ce qui a été répondu |
|---|---|---|
| SEEK, CareerOne | Australie, Nouvelle-Zélande | `403` : Envoyer les offres d’emploi à un agent désigné. Il s’agit d’une fonctionnalité de type « mur de bots » (bot wall), et non d’une règle appliquée par des robots. |
| Je travaille pour NSW, OCC Mundial, Catho, Pracuj.pl, CV-Library, TopCV, Monster, Snagajob et CareerBuilder. | Australie, Mexique, Brésil, Pologne, Grande-Bretagne, Vietnam, États-Unis | `403` |
| JobStreet, JobsDB | Philippines, Malaysia, Thailand, Indonesia, Hong Kong | `403` ou `404`. SEEK est le propriétaire de la plateforme. |
| Dice, USAJOBS, HelloWork, GaijinPot | États-Unis, France, Japon | `robots.txt` Ne permet pas l’utilisation de ce chemin de recherche. |
| Totaljobs, IrishJobs, Eluta | Grande-Bretagne, Irlande, Canada | Timeout de lecture ou réinitialisation du protocole TLS |
| Jobindex | Danemark | La liste s’affiche dans le navigateur ; le lien HTML ne contient aucune offre d’emploi. |
| Bumeran, Zonajobs, Laborum, Aptitus, Vagas.com.br | Mexique, Argentine, Chili, Pérou, Brésil | Un site web qui ne contient aucune offre d’emploi. |
| APS Jobs | Australie | `404`. Son arbre de navigation liste les pages du site, pas les offres d’emploi. |
| Careerjet | Australie | `200` Aucune offre d’emploi sur la page. |
| Talent.com Canada, Tanqeeb, AllJobs | Canada, Égypte, Israël | Cinq cartes ou moins ; la liste est filtrée du côté du client. |
| hh.ru | Russie, Le Kazakhstan… Biélorussie Ouzbékistan | `403 forbidden` pour chaque agent utilisateur, et `/vacancies` pour tous les autres agents utilisateurs. y compris un « crawler » (un programme conçu pour parcourir des données) déclaré explicitement. Le site a pris une décision concernant l’accès aux données, et non commis d’erreur de traitement des informations (parcours des données).
| JustJoin.it | Pologne | `/api/offers` renvoie un message d’erreur 404 ; l’API correspondante a été déplacée. |
| Emplois dans la fonction publique britannique | Grande-Bretagne | `<title>Quick Check Needed</title>` Défi de bot |
| NEOGOV / GovernmentJobs | États-Unis, Canada | `robots.txt` interdit aux robots de parcourir l’intégralité du site. |
| Wuzzuf, Emploi.ma | Égypte, Maroc | Cloudflare `<title>Just a moment...</title>` |
| Recruter | Maroc | Un simple `403 access denied` |
| PNet | Afrique du Sud | La connexion est réinitialisée lors de l’échange de données TLS (TLS handshake). |
| BrighterMonday | Kenya, Ouganda | Une liste JavaScript ne contenant aucun contenu caché (payload). |
| BrighterMonday TZ | Tanzanie | Le domaine redirige désormais vers une agence de recrutement, et non vers un site d’emploi. |

ReliefWeb gère une API qui permet de diffuser des offres d’emploi provenant d’ONG et des Nations Unies dans tous les pays africains ; il s’agirait ainsi de l’ajout le plus important jamais réalisé à son système. Il a mis hors service les éléments `v1` et `v2` ; en outre, il refuse l’élément `appname` qui n’est pas enregistré. L’élément `You are not using an approved appname. Kindly request an appname from ReliefWeb` est accepté. L’enregistrement est gratuit et officiellement documenté ; il s’agit donc d’une étape à effectuer plutôt que d’un obstacle à contourner.

Adzuna couvre dix-neuf pays avec une seule clé gratuite ; l’adaptateur demande désormais à l’index le pays spécifique du profil, plutôt que celui des États-Unis. Ces pays sont l’Autriche, l’Australie, la Belgique, le Brésil, le Canada, la Suisse, l’Allemagne, l’Espagne, la France, la Grande-Bretagne, l’Inde, l’Italie, le Mexique, les Pays-Bas, la Nouvelle-Zélande, la Pologne, Singapour, l’Afrique du Sud et les États-Unis. Pour tout autre pays, le service ne fonctionne pas et affiche la valeur `no site for NG`, au lieu de consulter l’index américain et d’indiquer que le pays est pris en charge.

### <a name="reported-postings"></a>Offres d’emploi signalées

Sweepy enregistre chaque offre d’emploi qu’il détecte et saute par-dessus les mêmes offres lors de ses prochaines analyses. Sweepy stocke ces informations dans la variable `~/.sweepy/history.db`, en fonction du profil de l’utilisateur. La variable `SWEEPY_HISTORY_PATH` est utilisée pour stocker ces données ailleurs. L’écran des **Paramètres de balayage** (Sweep Settings) permet de désactiver ou d’activer cette fonction ainsi que de définir la durée pendant laquelle les données sont conservées.

```yaml
history:
  enabled: true
  retention_days: 4   # 0 reports every posting on every run
  match: url+role     # url (strict) or url+role (default)
  path: null          # null uses ~/.sweepy/history.db
```

- La « rétention » est une fréquence de réactualisation des informations publiées. Sweepy supprime une offre d’emploi jusqu’à ce que la condition `retention_days` soit remplie, puis la réaffiche. Une liste des offres restant actives est mise à jour au maximum tous les quatre jours.
- Par défaut, le système de correspondance des offres est indulgent. Sweepy compare les URL canoniales après avoir supprimé les paramètres de suivi et les autres éléments inutiles. Il recourt ensuite aux informations normalisées telles que le titre de l’offre, le nom de l’entreprise et la localisation ; par conséquent, une réposte sur un autre site d’emploi est considérée comme correspondant à la même offre. Pour imposer une correspondance stricte des URL canoniales, définissez la valeur de `match: url` comme « oui ».
- **Seules les offres actives sont prises en compte.** Une offre est considérée comme active après que son URL ait été validée. Les liens expirés ne disparaissent jamais des listes.
- Les appelants utilisant le protocole MCP bénéficient de la même configuration par défaut. Les rapports `run_sweep`, `previously_seen_count` et `new_count` confirment ce point. Appuyez sur `include_seen=true` pour revoir les publications antérieures, ou appelez sur `clear_history` pour les oublier. `create_profile` accepte `history_config`.

### <a name="shift-schedule-and-credential-filters"></a>Filtres de décalage horaire, d'horaire et de crédences

Un titre de recherche affiche toutes les offres d’emploi disponibles sur le site. Quatre paramètres (indiqués par `search`) permettent de filtrer la liste en fonction des informations fournies dans l’annonce elle-même. Sweepy lit à la fois le titre et le contenu de l’annonce, et conserve uniquement celles qui ne contiennent aucune information utile ou pertinente.

```yaml
search:
  shifts: [first, second]           # allowed shifts; others drop
  schedules: [full-time]            # commitment pattern; never trips the shift filter
  credentials_required: [forklift]  # keep only postings that name one of these
  credentials_excluded: [CDL-A]     # drop postings that name one of these
```

- Les noms des « shifts » correspondent aux termes utilisés dans les annonces (« postings »). Les symboles `first`, `1st`, `day`, `second`, `2nd`, `afternoon`, `swing`, `evening`, `third`, `3rd`, `night`, `overnight` et `graveyard` désignent chacun un « shift ». Les symboles `rotating` et `on-call` sont également utilisés lorsque l’annonce associe un terme à un « shift » (`rotating shifts`, `on-call rotation`).
- Les horaires de travail et les plannings répondent à des questions différentes. La case `shifts` indique l’heure de la journée ; les cases `schedules`, `full-time`, `part-time`, `weekend` et `seasonal` définissent le niveau d’engagement des employés. Un « jeton » (un élément symbolique représentant ces informations) se positionne toujours sur son axe correspondant, quelle que soit l’option choisie. Par conséquent, une annonce indiquant la case `full-time` ne provoquera jamais d’erreur dans le système de filtrage des horaires de travail.
- Le silence préserve l’offre d’emploi en question. Une offre qui ne mentionne aucune horaire de travail reste incluse dans le rapport. Sweepy ne supprime une offre que si elle concerne un horaire qui n’est pas présent dans votre liste.
- **`credentials_required`** désigne une condition « ou l’une quelconque des ». Une offre d’emploi est considérée comme correspondant à cette condition si elle mentionne au moins l’un des termes listés dans son titre ou son contenu.
- Un filtre qui viderait le résultat de l’analyse ne serait pas utile… Vous ne recevez jamais un rapport vide provenant de votre propre filtre. Sweepy enregistre toutes les offres disponibles et conserve chaque information.
- Les informations sur le nombre de données supprimées par chaque filtre restent visibles. Sweepy enregistre ce qui est effacé, écrit la même information dans le fichier PDF et consigne ces données dans les champs `skipped_sources` et `kind: filter`.

Mesure effectuée le 01/12/2026 sur **522 offres d’emploi en ligne** provenant des six sources publiques : `shifts: [first, second]` a supprimé **9** de ces offres. Une version simplifiée (à un seul axe) du même filtre a supprimé **101** offres, car 82 d’entre elles ne contenaient que l’indication « `full-time` » et rien d’autre. `credentials_excluded: [CDL]` n’a supprimé aucune des 522 offres, ce qui correspond à la manière dont une source d’offres d’emploi pour des postes de type ingénierie à distance devrait se comporter.

### <a name="channels-sweepy-leaves-to-you"></a>Les canaux que Sweepy met à votre disposition…

Indeed, ZipRecruiter, GovernmentJobs et Craigslist refusent la lecture automatique des données. Sweepy ne s’oppose pas à cette mesure ; il génère plutôt l’URL de recherche que l’utilisateur verrait s’il effectuait lui-même la recherche, en incluant les titres des offres, l’emplacement et le rayon de recherche. Ensuite, il affiche un bloc intitulé « Recherchez vous-même » après avoir terminé l’analyse des données, et cette même liste est réaffichée dans le fichier PDF sous forme de liens cliquables. La valeur `run_sweep` renvoie à la même liste que celle indiquée sous `handoff`.

```yaml
report:
  handoff: true        # false omits the block
  handoff_titles: 2    # links per channel, taken from the top of your title list
```

Indeed indique explicitement la portée de sa recherche. Craigslist utilise un sous-domaine basé sur la ville ; par conséquent, Sweepy ignore Craigslist lorsque l’adresse fournie ne contient que le code postal.

### <a name="adding-another-engine"></a>Ajouter un autre moteur

1. 1. Créez la classe `engine/adapters/<name>_adapter.py` et dérivez-la en une sous-classe `ScraperAdapter`.
2. Définir la valeur de `name`, ainsi que les valeurs des trois flags `supports_*`, `default_concurrency` et `library`.
3. Écrivez « `preflight()` » pour vérifier la configuration et « `scrape()` » pour retourner un DataFrame.
4. Enregistrez-le dans `engine/adapters/__init__.py`.
5. 5. Décrivez-le dans `engine/engines.py` afin que l’assistant puisse l’afficher et l’installer.
6. Ajoutez un bloc de configuration à `engine/sweep_config.py` et une instruction d’utilisation à `_ENGINE_PROMPTS` dans la ligne `engine/config.py`.
7. Ajoutez le paquet à `requirements-engines.txt` ainsi qu’aux extras de pyproject.
8. Testez l’adaptateur séparément, puis activez-le uniquement lors d’une analyse complète des données.

The orchestrator handles the rest. It dispatches by name and enforces the timeout. Any frame that comes back gets normalized.

## <a name="sectors"></a>Secteurs

Toute personne ne recherche pas par titre de poste. Un responsable de entrepôt connaît le domaine concerné, mais pas le nom exact du poste ; une recherche avec le mot « warehouse manager » manquera les informations essentielles (indiquées par les placeholders `distribution center manager`, `fulfillment supervisor` et `receiving manager`). C’est le secteur lui-même qui complète la liste des titres de postes disponibles.

```bash
sweepy --profile profiles/warehouse_ops.yaml         # ships with sector 53
sweepy --profile profiles/my_search.yaml --sector 53 # add a sector to your own profile
sweepy --profile profiles/my_search.yaml --sector 53,43   # stack two
sweepy --profile profiles/my_search.yaml --sector all     # the whole catalogue
```

Ou dans un profil :

```yaml
search:
  sectors: ["53"]
  max_queries: 12
```

The catalogue covers all 23 SOC major groups, one file each in `data/sectors/`. Each file carries the titles to search, aliases that widen what counts as a match, titles to exclude, and the credentials and shifts the field uses.

| Code | Secteur | Couverture |
|---|---|---|
| 11 | Gestion | haut niveau |
| 13 | Opérations commerciales et financières | haut niveau |
| 15 | Informatique et Mathématiques | niveau avancé |
| 17 | Architecture et Ingénierie | moyen |
| 19 | Sciences de la vie, physiques et sociales | moyen |
| 21 | Communauté et services sociaux | moyen |
| 23 | Juridique | Bas |
| 25 | Enseignement et Bibliothèques | moyen |
| 27 | Arts, Design, Loisirs, Sport et Médias | haut |
| 29 | Professionnels de la santé et techniciens | haut |
| 31 | Soutien aux soins de santé | haut niveau |
| 33 | Service de protection | moyen |
| 35 | Préparation et service des aliments | élevé |
| 37 | Nettoyage et entretien des bâtiments et des terrains | moyen |
| 39 | Soins personnels et services | moyen |
| 41 | Ventes et domaines connexes | élevé |
| 43 | Support administratif et de bureau | haut niveau |
| 45 | Agriculture, Pêche et Sylviculture | faible |
| 47 | Construction et extraction | faible |
| 49 | Installation, maintenance et réparation | niveau de difficulté moyen |
| 51 | Production | moyen |
| 53 | Transport et manutention de matériaux | élevé |
| 55 | Spécifique à l’armée | faible |

**Deux listes, un seul coût.** Un secteur contient une liste courte de titres qui servent de critères de recherche, ainsi qu’une liste plus longue qui ne reconnaît que les annonces mises en ligne. Le secteur 53 envoie 7 requêtes et reconnaît 37 noms de rôles. L’ensemble du catalogue envoie 190 requêtes et reconnaît 1 005 éléments. Seule la liste des requêtes nécessite une demande par titre et par emplacement ; par conséquent, la valeur par défaut (`search.max_queries`) limite le nombre de titres à 12.

**Exclusion des titres de poste génériques.** Le terme « Manager », ainsi qu’une liste d’alias correspondants, inclut en réalité tous les types de managers. Par conséquent, les références `product manager`, `project manager`, `account manager` et sept autres sont exclues. Lorsque plusieurs secteurs sont sélectionnés, si l’un d’eux contient le titre « Manager », cette exclusion est annulée : par exemple, le secteur 53 exclut la référence `case manager`, mais comme le secteur 21 l’inclut également, la référence est conservée dans le résultat final.

**Les étiquettes de couverture correspondent à leur signification.** `high` indique que le champ est publié sur les plateformes que Sweepy peut lire. `low` signifie que la plupart des recrutements ont lieu dans des secteurs pour lesquels il n’existe aucune annonce publique. Un résultat « faible » décrit le canal de diffusion, et non le marché lui-même. Le journal des analyses affiche l’étiquette ainsi que les noms des secteurs concernés avant le début de l’opération de recherche.

### <a name="build-a-field-profile-in-minutes"></a>Construire un profil de champ en quelques minutes

Authoring a new vertical used to cost about an hour, and almost none of it was writing. Most of the hour went to two chores: finding out which employer boards still answer, and reading a page of results to confirm the titles land on the right postings. `tools/make_sector_profile.py` does both.

```bash
python tools/make_sector_profile.py --sector 29 --name "Healthcare" \
  --location "New York, NY" --zip 10029 --radius 20 \
  --companies "Mount Sinai" "Northwell Health" \
  --workday cigna.wd5/cignacareers \
  --out profiles/healthcare.yaml --verify
```

Ce qu’il fait, dans l’ordre :

1. Lise le fichier du secteur pour obtenir les titres de recherche, les alias reconnus, les exclusions, les informations d’identification et les horaires de travail.
2. Les noms contenus dans les éléments `--companies` sont vérifiés en parallèle auprès des points de terminaison des systèmes d’administration des talents (ATS – Applicant Tracking Systems) publics, et seuls les résultats qui contiennent au moins une offre d’emploi sont conservés. Les entreprises qui n’ont pas de système d’ATS sont considérées comme manquantes et ne sont pas incluses dans le résultat final.
3. 3. Accepte les listes d’offres (boards) que vous avez déjà vérifiées (`--workday`), ainsi que celles qui correspondent aux critères spécifiés (`tools/probe_workday.py`) ; refuse toute ligne qui ne respecte pas ces critères (`tenant.wdN/Site`).
4. 4. Rédige un profil commenté, structuré de la même manière que `profiles/warehouse_ops.yaml` : la section de recherche de secteurs, les informations d’identification comme indiquées dans `must_have_skills`, les plateformes vérifiées, ainsi que toutes les autres plateformes pour lesquelles la fonctionnalité de création de projets n’est pas désactivée. Ainsi, les « semences technologiques » proposées ne génèrent aucune demande supplémentaire.
5. 5. Avec la valeur `--verify`, une page est consultée parmi les plateformes vérifiées ; les annonces correspondantes, les employeurs concernés, la répartition des données par plateforme, ainsi que le fait que certains postes aient pu être exclus du résultat final sont affichés. La valeur `1` indique que des postes ont été délibérément exclus du processus de sélection. L’absence de plateformes vérifiées signifie que le profil n’est analysé qu’à l’aide de l’outil JobSpy, et c’est ce qui est indiqué par l’outil lui-même, au lieu d’un résultat « zéro » faux.


## <a name="connect-to-antigravity"></a>Se connecter à Antigravity

Sweepy fonctionne à l’intérieur de l’application desktop Antigravity et s’appuie sur deux composantes principales : le serveur MCP fournit les outils de recherche, tandis que la fonctionnalité `/sweepy` permet d’accéder rapidement au chat.

**Demandez de l’aide à l’agent.** Ouvrez Antigravity, lancez une conversation en ligne et envoyez ce message :

> Configurez Sweepy pour moi. Enregistrez son serveur MCP local en cours d’exécution (indiqué par `python <PATH_TO_SWEEPY>/server.py`), et installez la compétence nécessaire (indiquée par `<PATH_TO_SWEEPY>/skills/sweepy`).

Antigravity génère les fichiers de configuration et les ajoute sur votre ordinateur.

**Le configurer manuellement.** Suivez ces étapes dans l’ordre indiqué.

1. **Ajouter le serveur MCP.** Ouvrez **Paramètres** (icône de roue dentée) > **Serveurs MCP** et ajoutez un serveur nommé `sweepy`. Définissez la commande comme `python` et les arguments comme `["<PATH_TO_SWEEPY>/server.py"]`.
2. **Installez la compétence.** Ouvrez votre dossier des compétences : `%USERPROFILE%\.gemini\config\skills` sous Windows, ou `~/.gemini/config/skills` sous macOS. Copiez le dossier `sweepy` depuis `skills/sweepy` dans ce dossier, puis redémarrez Antigravity.
3. **Effectuer une recherche.** Tapez `/sweepy` dans la chatbox. Pour formuler votre demande de manière plus claire, envoyez ceci : „Créez un profil à partir de mon CV situé à `C:/path/to/resume.pdf` pour des postes de rédacteur technique en télétravail, et effectuez ma première analyse des offres d’emploi.“

Antigravity utilise les mêmes outils MCP que n’importe quel autre hébergeur. La page [intégration MCP](https://pvega62.github.io/software/fr/docs/sweepy/reference/mcp-integration) décrit les fonctionnalités disponibles sur Claude Desktop, VS Code, ainsi que la liste complète des outils MCP.

### <a name="guided-setup-over-mcp"></a>Configuration guidée via MCP

The wizard's interview is available to an agent. `profile_interview_questions` returns the seventeen questions in the order the wizard asks them, each with its id, the profile field it writes, a required flag, and the default a saved profile already holds. Ask the user each question, then hand the answers to `create_profile_from_interview` keyed by id. The tool validates every answer, resolves the resume path, and writes the same YAML the wizard writes, so a profile built in chat opens in the wizard and the reverse. Pass `profile_path` to update a saved profile: omitted answers keep their saved values, and sections the interview never asks about survive.

`create_profile` accède aux autres écrans de l’assistant. `boards` sélectionne les options relatives à chaque moteur de recherche dans le sélecteur, y compris `locale_boards`, `free_api` et `keyed_api`. `custom_platforms` définit les outils d’agrégation des résultats. `export_formats` et `output_dir` configurent les paramètres d’exportation des données. `timezone` nomme les fichiers de rapport. `report_config` choisit le style visuel des informations affichées ainsi que le nombre de cartes présentées. `debug` active la fonction de rotation automatique des données enregistrées dans le journal. `sources_config` conserve également les paramètres relatifs aux moteurs de recherche, tels que les proxy, les fournisseurs de données utilisés et les plafonds budgétaires spécifiés par Workday.

`engine_catalog` reports the evidence an agent needs to pick engines, and it makes no choice. It lists every engine with its install state, capabilities, preflight errors, and boards. It also lists every locale board with the countries and states it serves, plus the seed count each native reader keeps for the profile's country. A keyed provider names the countries its route reaches, plus `serves_country` for the profile's own, so an agent sees that Adzuna answers in 19 markets while USAJobs answers only in the United States. The same call reports what the profile already searches. Pass `profile_path` so the country and subdivision resolve from that profile, or pass `location` and `country` before a profile exists. `configure_engines` writes the agent's choice: `engines` replaces `sources.enabled`, `boards` takes a picker answer, and `locale_sites` turns on named national boards after checking that each one serves the profile's country. `dry_run` validates the plan without writing. `create_profile` takes the same `engines` and `locale_sites` arguments. An agent builds a profile from its own judgment in one call.

## <a name="agent-judgment"></a>Jugement de l’agent

Sweepy évalue les offres en fonction du vocabulaire commun utilisé dans ces offres, et ce système d’évaluation ne fait appel à aucun modèle ni à aucune base de données externe. Les mêmes données entrées produisent toujours le même résultat, qui mesure la qualité de la rédaction des offres, et non leur pertinence par rapport aux besoins des candidats. Le serveur MCP considère l’évaluation effectuée par l’agent comme étant la procédure attendue pour l’évaluation des offres.

`run_sweep` n’appelle pas de modèle ; il retourne plutôt les valeurs `assessment_mode: "agent"`, `assessment_required: true` et `assessed_count: 0`. Le flux de travail se poursuit avec `get_jobs`, qui consiste à évaluer indépendamment chaque poste en fonction du CV de l’ candidat, puis avec `submit_judgments` et `render_report`. Transmettre tous les résultats dans une seule liste `judgments` afin de gérer l’évaluation de 24 postes en une seule fois. Les postes évalués sont affichés sous `NN% MATCH`, tandis que ceux qui ne l’ont pas été restent dans la liste `NN% KEYWORD OVERLAP`.

`get_jobs` retourne `resume_documents`, accompagné du texte analysé pour chaque section (« track ») du CV. Jugez ce texte, et non les valeurs `must_have_skills` et `synonyms` du profil, qui ne servent qu’à alimenter le processus de recherche basé sur des mots-clés déterministes. Lisez le document comme un recruteur le lirait : compétences transférables, la portée et le niveau de responsabilité associés à chaque point, le domaine concerné, les outils utilisés, ainsi que les résultats obtenus grâce à ces compétences. Ensuite, notez-le de la manière dont le système de suivi des candidats utilisé par l’organisation qui a publié l’information l’interprète. Un terme que le解析eur (parser) trouve dans une section « Expérience » ou « Compétences » standard est considéré comme une preuve (evidence). Le même terme, s’il se trouve à l’intérieur d’une table, d’un en-tête, d’un pied de page, d’une image ou d’une barre latérale à deux colonnes, n’arrivera peut-être jamais jusqu’à la personne qui consulte le document ; par conséquent, il a moins d’importance. Sweepy donne un nom à la famille de fichiers ATS lorsque l’URL de candidature le révèle ; en outre, ces jugements illustrent ce que un analyseur (un « parser ») perdrait en tentant de traiter ces données de manière efficace.

`match_pct` sert à évaluer les qualifications du candidat ; les aspects logistiques de l’emploi doivent être traités dans `concerns`. Un poste que le candidat peut occuper ne perd des points que si ses compétences ou son expérience ne correspondent pas aux exigences spécifiées dans l’offre d’emploi. Le classement reflète alors la pertinence du candidat par rapport aux besoins du poste, et non sa disponibilité.

Évaluez les deux aspects de la situation. La ligne `alignment` présente les points forts, les preuves les plus convaincantes montrant que le candidat est adapté au poste. La ligne `concerns` énumère les éléments défavorables au candidat (manque de qualifications, interruption dans la carrière, horaires à temps partiel, durée du contrat obligatoire, nécessité de déménager, salaire inférieur au minimum requis, etc.). Le rapport affiche ces informations sur une même ligne sous la rubrique des exigences, tandis que le fichier CSV contient une colonne `concerns` répertoriant ces éléments défavorables. Une analyse basée uniquement sur les mots-clés du poste remplit la colonne `concerns` avec les informations manquantes dans le CV du candidat.

`submit_judgments` accepte également la valeur `portfolio_highlight`. Transmettez les éléments de votre portfolio pour cette offre d’emploi ; les cartes affichées seront alors marquées comme **en surbrillance**. Une carte sans aucune information en surbrillance liste simplement les éléments trouvés par Sweepy.

## <a name="portfolio-support"></a>Support pour le portfolio

Sweepy lit un portfolio une seule fois par cycle de traitement et liste ses contenus sur chaque carte correspondante. Il collecte tous les éléments du portfolio avant de créer le profil associé à la personne concernée. Fournissez-lui une adresse URL en ligne ou un fichier local au format `.pdf`, `.docx`, `.md`, `.txt` ou `.html`. Pour cibler plusieurs familles de postes, transmettez une entrée pour chaque profil de candidat.

```yaml
portfolio:
  # One entry per resume track. An entry without `track` serves every track.
  sources:
    - track: "UX Writer Resume"
      url: "https://example.com/work"
    - track: "Technical Writer Resume"
      path: "C:/portfolios/technical-writing.pdf"
  pieces_per_card: 3
```

Sweepy récupère un portfolio en ligne pour en lire les titres et les liens. Lorsqu’une page bloque la demande, la carte affiche tout de même le lien et saute l’ensemble des éléments du portfolio. La carte en format PDF présente le portfolio ainsi que ses différents éléments. Les exports en format CSV et JSON incluent les valeurs `portfolio_url`, `portfolio_pieces` et `portfolio_highlight`.

To attach a portfolio to a saved profile, call `set_portfolio` from the MCP or answer the wizard's portfolio step. A headless setup accepts `--portfolio` and `--portfolio-track`.

`render_report` accepte un argument de type `playbook` pour définir la stratégie à utiliser lors de la fermeture d’une session. La sortie de cette fonction est présentée sous forme de texte simple ; les symboles sont supprimés et les sauts de ligne sont convertis en nouveaux paragraphes. Les éléments de type `**bold**` sont affichés en texte gras, tandis que les crochets angulaires deviennent simplement des caractères textuels ordinaires. La fonction Sweepy stocke le « playbook » (le fichier contenant les instructions de la stratégie) avec les données de la session ; lors d’une nouvelle exécution de la session, ce même playbook est réutilisé au lieu d’un nouveau fichier généré. Lancer une nouvelle opération de type « sweep » efface automatiquement le contenu précédent du playbook.

En mode `agent`, le système `render_report` refuse de générer un rapport mixte et retourne une erreur listant les identifiants des offres d’emploi qui n’ont pas été évaluées. L’assistant lit cette liste et soumet des jugements pour ces offres manquantes. Les profils qui nécessitent des rapports contenant uniquement des mots-clés doivent avoir `report.assessment: "keyword"` activé. L’exécution depuis la ligne de commande indique également les cas d’overlap de mots-clés, car aucun agent n’a fourni de jugement pour ces offres. Activez `SWEEPY_REQUIRE_JUDGMENTS=1` lorsque cette règle doit s’appliquer à tous les profils, et aussi `export_report`.

A live sweep scrapes boards for a minute or longer. The MCP server runs it in the background. `run_sweep` waits at most 45 seconds and then returns `sweep_status: "running"` with a `job_id`. Poll `get_sweep_status` until it reports `completed`. The sweep keeps running if the client disconnects. Set `SWEEPY_MCP_WAIT_SECONDS` to lower the wait for hosts with tighter tool timeouts.

- Les profils créés par MCP utilisent les moteurs intégrés ainsi que les moteurs optionnels installés, qui respectent toutes les vérifications de configuration par défaut.
- Fournissez `sources_config` pour sélectionner explicitement les moteurs.
- OpenRoles a besoin d’un identifiant unique (« slug ») pour chaque entreprise.

The assistant can verify results and fill gaps with its search tools. It should check skipped sources and postings against employer career pages. It should add verified omissions and label inaccessible listings as unverified. It must disclose when it can't confirm full coverage.

Consultez la section [Intégration MCP](https://pvega62.github.io/software/fr/docs/sweepy/reference/mcp-integration) pour les étapes de configuration.

Chaque outil MCP publie des indications de type « lecture seule », « destructives », « idempotentes » et relatives à un « monde ouvert ». Les hôtes compatibles lisent ces indications avant d’appeler l’outil.

## <a name="before-you-upload-your-resume"></a>Avant de télécharger votre CV

Le format de votre page détermine la quantité de texte que le système Sweepy peut lire. Un design à deux colonnes, une table ou une page scannée perturbent la lecture du texte par le système, ce qui diminue vos résultats. Une seule colonne bien organisée contenant du texte réel permet une extraction plus fiable des informations ; les systèmes de suivi des candidats interprètent également ces données de la même manière.

Read [Resume formatting tips](https://pvega62.github.io/software/fr/docs/sweepy/guides/resume-tips) before your first sweep.

## <a name="documentation"></a>Documentation

### <a name="getting-started"></a>Débuter

- [Introduction](https://pvega62.github.io/software/fr/docs/sweepy/intro)
- [Installation](https://pvega62.github.io/software/fr/docs/sweepy/installation)
- [Configuration](https://pvega62.github.io/software/fr/docs/sweepy/setup)
- [Lancer votre première analyse](https://pvega62.github.io/software/fr/docs/sweepy/first-sweep)
- [Comprendre vos résultats](https://pvega62.github.io/software/fr/docs/sweepy/understanding-results)
- [Précautions relatives aux paramètres régionaux](https://pvega62.github.io/software/fr/docs/sweepy/locale-caveats)

### <a name="resumes-and-match-scores"></a>CV et scores de correspondance

- [Conseils de formatage des CV](https://pvega62.github.io/software/fr/docs/sweepy/guides/resume-tips)
- [Critères d’évaluation et limites](https://pvega62.github.io/software/fr/docs/sweepy/guides/scoring-and-limits)

### <a name="command-and-configuration-reference"></a>Référence des commandes et de la configuration

- [Commandes et options d’utilisation](https://pvega62.github.io/software/fr/docs/sweepy/reference/cli-reference)
- [Référence de la configuration](https://pvega62.github.io/software/fr/docs/sweepy/reference/configuration-reference)
- [Sources et plateformes d’offres d’emploi](https://pvega62.github.io/software/fr/docs/sweepy/reference/sources-and-platforms)
- [Secteurs d’activité](https://pvega62.github.io/software/fr/docs/sweepy/reference/sectors)
- [Intégration avec MCP](https://pvega62.github.io/software/fr/docs/sweepy/reference/mcp-integration)
- [Référence de l’outil MCP](https://pvega62.github.io/software/fr/docs/sweepy/reference/mcp-tool-reference)
- [Référence pour les développeurs](https://pvega62.github.io/software/fr/docs/sweepy/reference/developer-reference)

## <a name="legal-and-responsible-use"></a>Utilisation légale et responsable

Sweepy récupère des données des sites d’emploi publics ainsi que des API associées. Cette activité peut enfreindre les conditions d’utilisation de certaines plateformes ; veillez à consulter ces conditions avant de l’utiliser.

- L’utilisez uniquement à des fins personnelles de recherche d’emploi. Interdisez toute collecte ou redistribution de données en masse.
- Respectez les limites de fréquence d’utilisation : Sweepy envoie un identifiant d’utilisateur approprié et impose un léger délai entre les demandes ; vous pouvez augmenter ce délai en utilisant la variable d’environnement `SWEEPY_SOURCE_DELAY`.
- Sweepy ne fournit pas de conseil juridique.

L’outil fonctionne avec les technologies suivantes : [`python-jobspy`](https://github.com/Bunsly/JobSpy), [`hirehunt`](https://pypi.org/project/hirehunt/), [`openroles`](https://pypi.org/project/openroles/), [`jobdrop`](https://pypi.org/project/jobdrop/). Chaque projet publie ses propres instructions d’utilisation. La récupération de données sur Google Jobs, LinkedIn et Glassdoor peut violer les conditions d’utilisation de ces plateformes. L’envoi des demandes via un proxy payant ou un intermédiaire géré change l’identité de l’expéditeur, même si la plateforme le permet.

## <a name="license"></a>Licence

Sweepy est distribué sous la [Licence MIT](../LICENSE).
