<div align="center">
<pre>
████  █   █  ████  ████  ████  █   █
█     █   █  █     █     █  █  █   █
████  █ █ █  ███   ███   ████   █ █ 
   █  ██ ██  █     █     █       █  
████  █   █  ████  ████  █       █  
</pre>
</div>
<h1 align="center">Sweepy : recherche et notation d'offres multi-moteurs</h1>

<p align="center">
  <strong>Cherchez plus intelligemment, mieux, plus vite, plus fort.</strong><br>
Épluchage simultané des offres d’emploi sur les principales plateformes, évaluation automatique des CV et rédaction de rapports classés.
</p>

<p align="center">
  <a href="https://github.com/pvega62/sweepy/actions"><img src="https://github.com/pvega62/sweepy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white" alt="Python 3.10 ou version ultérieure"></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="Licence MIT"></a>
  <a href="https://m8ven.ai/mcp/pvega62-sweepy-07ewva?s=readme"><img src="https://m8ven.ai/badge/mcp/pvega62-sweepy-07ewva?v=a2ea0bac35a4ed6e7512771f55ab2271" alt="M8ven Score"></a>
</p>

<p align="center">
  <a href="#quick-start"><strong>Démarrage rapide</strong></a> ·
  <a href="#features">Fonctionnalités</a> ·
  <a href="#job-engines">Moteurs d'offres</a> ·
  <a href="#portfolio-support">Prise en charge du portfolio</a> ·
  <a href="#documentation">Documentation</a> ·
  <a href="https://github.com/pvega62/sweepy/issues/new">Signaler un problème</a>
</p>

<p align="center">
  <a href="../README.md">English</a> · <a href="README.es.md">Español</a> · <strong>Français</strong> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ja.md">日本語</a> · <a href="README.ar.md">العربية</a> · <a href="README.zh.md">简体中文</a>
</p>

---

Sweepy est un outil gratuit qui recherche sur les sites d’emploi et évalue chaque offre en fonction de votre CV. Il parcourt les sites web des entreprises ainsi que les plateformes de recrutement, supprime les annonces dupliquées ou expirées, puis génère un rapport classé. Vous pouvez désactiver la vérification des annonces dupliquées pour une seule recherche sans avoir à modifier votre profil. L’assistant de configuration vous permet de lancer des recherches, de paramétrer votre profil et de gérer les tâches associées à Sweepy, comme la gestion de ses moteurs de recherche et des agrégateurs d’informations.

> Pour consulter la version actuelle et l’historique des mises à jour, consultez le fichier **[CHANGELOG.md](../CHANGELOG.md)**.

## <a name="features"></a>Fonctionnalités

- **Effectue des recherches sur les sources prises en charge.** Les nouveaux profils utilisent JobSpy et les sites nationaux disponibles pour le pays de recherche. Ajoutez des sites d'employeurs nommés ou optez pour des listes sélectionnées pour les lecteurs ATS tels que Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Personio, Recruitee et Rippling. Les flux publics et les agrégateurs à clé optionnels ajoutent d'autres sources. La couverture varie selon le pays et la source ; Sweepy ne prétend pas couvrir l'intégralité du marché de l'emploi.
- **Restez dans votre zone de recherche.** Indiquez une ville, un État, une liste de lieux, ou un code postal accompagné d’un rayon. Sweepy exclut les offres dont l’emplacement se trouve en dehors de cette zone et affiche le nombre d’offres éliminées. Laissez tous les autres paramètres de recherche par défaut ; la recherche couvre alors l’ensemble du pays.
- **Fonctionne en dehors des États-Unis.** Toute paysée répertoriée dans le gazetteer GeoNames est prise en charge : `London, UK`, `Santo Domingo, Dominican Republic`, `Kowloon, Hong Kong`, `Timbuktu, Mali`. Le rayon de recherche est exprimé en kilomètres ; les codes postaux (ZIP) n’ont pas de signification dans ce contexte. Chaque requête est envoyée vers le site Indeed correspondant au pays concerné. Pour savoir quels pays sont couverts par Indeed, consultez la section [En dehors des États-Unis](#outside-the-united-states) ; pour connaître les modifications à apporter au profil en cas d’utilisation à l’étranger, consultez la section [Précautions relatives aux paramètres régionaux](https://pvega62.github.io/software/fr/docs/sweepy/locale-caveats).
- **Remplissez la liste des titres pour votre champ.** Les noms des 23 grands groupes SOC sont indiqués par `search.sectors` ; Sweepy recherche les titres de ce champ et reconnaît leurs noms de rôle. Le secteur 53 envoie sept requêtes et reconnaît 37 rôles ; l’ensemble du catalogue envoie 190 requêtes et reconnaît 1 005 rôles.
- **Continue même lorsqu'un site échoue.** Chaque moteur dispose d'un délai d'expiration et d'un disjoncteur. Un point de terminaison défaillant ne peut ni bloquer l'exécution ni répéter cinq fois la même requête.
- **Trouve des boards sans que vous ayez à les nommer.** `sweepy --discover-boards` enrichit les listes d'ATS à partir de sources qui ne demandent aucune édition manuelle : le fil d'embauche de Hacker News, la page clients d'Ashby, chaque employeur trouvé lors du dernier balayage, et un scan de tenants sur urlscan.io. Aucun ATS ne publie d'annuaire de tenants, c'est donc ce qui s'en rapproche le plus. Un board qui répond 404 ou 410 est enregistré pendant sept jours puis ignoré, et un 403, un 429 ou un timeout ne le retire jamais.
- **Recherche les offres hébergées sur les sites via une API de recherche que vous possédez.** `Sweepy's Toolbox → Set up API search` stocke une clé Brave, Tavily ou SearXNG dans le magasin de secrets de votre système d'exploitation — jamais dans le profil, jamais dans un fichier. Sweepy interroge ensuite ces moteurs pour les offres sur les hôtes de sites, cadence les requêtes selon une fréquence que vous choisissez et met les réponses en cache pendant 24 heures. Sans clé, la couche ne fait rien et ne coûte rien.
- **Vous êtes payé dans la devise dans laquelle vous pensez.** Un balayage canadien lit des CAD sur Job Bank et des USD sur LinkedIn ; la carte affiche les deux, et le montant converti indique la date du taux de change. La conversion ne modifie jamais le montant propre de l'offre et n'écarte jamais une offre : un montant dans une autre devise est toujours conservé.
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

Avant chaque push, le hook :

- Exécute Ruff.
- Exécute la suite de tests complète avec la couverture.
- Interrompt le push si l'une des vérifications échoue.

Le hook utilise le premier interpréteur qui s'exécute réellement, en essayant `python`, `python3`, puis `py -3`. Ce repli compte sous Windows, où l'alias du Microsoft Store peut masquer `python` par un stub qui se termine avec le code 9009 avant que Ruff ne démarre.

GitHub Actions vérifie également Python 3.10, 3.11 et 3.12 sur Ubuntu.

Cette seule commande vous donne les quatre moteurs intégrés. L'assistant propose les trois moteurs optionnels lorsque vous en avez besoin, et vous n'installez jamais un second fichier de dépendances à la main.

Pour récupérer d'emblée tous les moteurs compatibles, ajoutez un indicateur à la même commande :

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

Les sous-menus s'ouvrent avec **← Retour**, qui ramène au menu qui les a ouverts. Échap fait de même. À une question, Échap rouvre la réponse précédente. Dans un sous-menu, Échap remonte d'un niveau. Au launchpad, Échap quitte. Ctrl+C quitte depuis n'importe où.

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

Par défaut, Sweepy conserve une seule annonce lorsque différents tableaux publient le même intitulé normalisé, la même entreprise et le même lieu. L’outil `run_sweep` du Model Context Protocol (MCP) accepte `deduplicate=false` pour la même dérogation par exécution.

Sweepy masque également les offres d’emploi issues de analyses précédentes. Revoyez-les ou recommencez l’analyse.

```bash
sweepy --run --include-seen      # report earlier postings too
sweepy --run --reset-history     # forget them, then sweep
sweepy --reset-history           # forget the last profile's history and exit
```

Développez les listes de sites, ou revérifiez celles qu'une analyse précédente a retirées :

```bash
sweepy --discover-boards                     # names and indexes, no seed file
sweepy --discover-boards --deep              # add the paced Wayback CDX walk
sweepy --discover-boards --platforms lever --limit 40
sweepy --run --recheck-boards                # ignore the seven-day dead registry
```

Une analyse affiche par défaut les en-têtes d'étape et un bloc de clôture, et regroupe les sources qui n'ont rien renvoyé sur une seule ligne au lieu d'une ligne chacune. Demandez plus ou moins :

```bash
sweepy --run --verbose-sources   # one line per source, board, and URL
sweepy --run --quiet             # stage headers and the closing block only
```

Définissez `log.console` dans un profil sur `verbose` ou `quiet` et omettez l'indicateur. Supprimez un identifiant de recherche stocké avec `sweepy --forget-search-key`.

Créez ou mettez à jour un profil sans invites lorsque vous scriptez Sweepy :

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
4. 4. **Note chaque poste** par rapport à votre CV.
5. **Rédigez votre rapport.**

## <a name="what-you-get"></a>Ce que vous obtenez

Chaque exécution enregistre des fichiers datés dans le dossier `results/`. Les rapports précédents restent à leur place. Une analyse effectuée via MCP ajoute le suffixe `mcp` au nom du fichier (comme illustré dans l’exemple `paralegal_nyc_mcp_2026-10-27-223115.pdf`). La date est affichée selon l’heure de l’ordinateur utilisé. Vous pouvez modifier la valeur de `export.timezone` pour que les fichiers soient nommés selon une autre zone horaire.

- **Un rapport PDF.** Une fiche par poste, triée par score de correspondance, avec la rémunération, les avantages et un lien pour postuler.
- **Un fichier CSV.** Tous les champs des fiches, le corps complet de l'offre et huit colonnes de suivi des emplois que Sweepy recopie dans les analyses suivantes. Ouvrez-le dans Excel, Google Sheets ou Notion. Définissez `export.description_chars` sur un nombre positif lorsque vous voulez des fichiers plus petits. Un corps tronqué se termine par une note qui compte les caractères omis.
- **Un fichier JSON.** Les mêmes données dans un format lisible par d'autres outils.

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

Le moteur démarre désactivé. Mesuré le 2026-12-01, une analyse fraîche par flux : **542 offres lues, aucune correspondance** avec les quatorze intitulés de rédacteur technique ni les sept intitulés d'entrepôt que ces profils recherchent. La même analyse a renvoyé **170 correspondances** pour des intitulés d'ingénierie, de design et de marketing à distance, chacun avec un corps complet. Activez-le lorsque vos intitulés correspondent à ces familles :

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

Une ligne se termine par le pays qu'elle dessert, ou par `ALL` lorsque l'employeur recrute via un seul site dans plusieurs pays. Un profil lit les lignes étiquetées pour son propre pays plus les lignes `ALL`. Une analyse à Sydney ne dépense aucune requête sur un site berlinois. Une ligne non étiquetée est lue comme américaine pour Workday, et comme ouverte à tous les profils pour Greenhouse, Ashby, Lever, Workable et SmartRecruiters. Une ligne SmartRecruiters peut aussi porter une étiquette `sect:` nommant les secteurs pour lesquels l'employeur recrute, et un profil qui a sélectionné des secteurs ne lit que les lignes qui les desservent.

Les listes de départ s'enrichissent à partir des candidats collectés, et chaque ligne conserve le nombre d'offres qui l'a validée. `engine_catalog` indique le nombre de départ que chaque lecteur conserve pour le pays d'un profil.

Aucun ATS ne publie d'annuaire de ses locataires, donc un identifiant de site doit venir de quelque part. `sweepy --discover-boards` trouve des sites sans demander à l'utilisateur qui recrute. Il collecte les noms d'employeurs depuis trois endroits qui ne nécessitent aucune édition manuelle :

- **La page clients d'Ashby** — Ashby nomme les entreprises qu'elle sert dans le JSON intégré à la page. Mesuré le 2026-12-08 : 161 noms, dont 89 sites actifs.
- **Le fil « Who is hiring » de Hacker News** — des centaines d'employeurs par mois.
- **Le fichier de résultats le plus récent** — chaque employeur que la dernière analyse a déjà trouvé faisant la publicité de vos intitulés.

Une analyse urlscan.io ajoute des locataires que ces noms ne mentionnent jamais, et `--discover-boards --deep` ajoute un parcours cadencé de l'index de l'Internet Archive, qui nomme directement les locataires. Les deux sont optionnels car chacun coûte des minutes de requêtes. [Découverte de sites](https://pvega62.github.io/software/fr/docs/sweepy/reference/cli-reference) liste tous les indicateurs.

Il sonde chaque ATS et n'écrit que les identifiants dont le site répond avec une offre active :

```text
sweepy --discover-boards
  * Employer names: 30 from Hacker News, 60 from the Ashby customer page, 20 from the last sweep
  * Probing 110 employers against greenhouse, ashby, lever, workable
  * New boards: ashby +45
```

Exécutez-le chaque fois qu'une analyse renvoie peu de résultats. Il ne supprime jamais un site, et un identifiant deviné n'atteint un fichier de départ qu'après que le point de terminaison a renvoyé un nombre d'offres.

### <a name="workday-boards"></a>Sites Workday

Le moteur `ats` lit Workday via le JSON que récupère la page carrières publique : `POST /wday/cxs/{tenant}/{site}/jobs` liste vingt offres par page, et le chemin de détail renvoie le corps de l'offre en JSON. Pas de clé, pas de navigateur, pas d'extraction de page. `data/sources/workday_boards.txt` contient les graines vérifiées, une ligne par employeur, chacune écrite uniquement après que le site a répondu avec un nombre d'offres :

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

Chaque seed se termine par le pays qu'il dessert, ou `ALL` lorsque l'employeur recrute via un seul tableau dans plusieurs pays. Un profil londonien conserve les seeds britanniques et les seeds globaux. Un profil berlinois conserve les seeds allemands et les seeds globaux. Cinq tableaux globaux sont actifs aujourd'hui : Maersk, Salesforce, Cisco, Intel et PPG, chacun vérifié avec des offres provenant de plus d'un pays. Deux tableaux canadiens, Aviva Canada et BMO, complètent l'ensemble. Avant cela, `load_workday_boards` ne renvoyait rien pour un profil non américain, de sorte que la source sans clé la plus profonde était vide à l'étranger.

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

Chaque route valide les paramètres du moteur avant d’écrire le fichier. Une valeur manquante, comme les slugs d’entreprise `openroles`, échoue avec la raison au lieu d’enregistrer un profil défectueux.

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

Chaque ligne indique son moteur et son état d’installation, par exemple `Indeed  [jobspy · built in]` ou `Wellfound  [jobdrop · needs download]`. Les sites nationaux apparaissent dans leur propre groupe `locale_boards` pour le pays de la localisation (par exemple `Reed  [national · GB]` à Londres ou `MyCareersFuture  [national · SG]` à Singapour) ; les nouveaux profils sélectionnent les sites disponibles pour leur pays de recherche. Vous voyez l’étiquette avant de valider le choix. Cochez un site d’un moteur sans installation locale et l’assistant affiche la commande qui l’installe. Un moteur installé affiche `installed` à la place. La réouverture d’un profil enregistré montre ses sites actuels déjà cochés. Sweepy conserve dans le profil un site d’un moteur non installé, et le balayage ignore ce moteur avec un avertissement jusqu’à la fin de l’installation.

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

- **Les descriptions restent activées par défaut.** La notation compare le texte de l'offre à votre CV. Désactivez `fetch_descriptions` uniquement si vous acceptez des correspondances plus faibles pour une analyse plus rapide.
- **LinkedIn dispose d'une seconde entre les intitulés.** JobSpy envoie une requête par intitulé, et des requêtes consécutives déclenchent le limiteur de LinkedIn. Un intitulé refusé ne contribue rien à l'analyse. `sources.jobspy.request_delay_seconds` vaut 1 par défaut, et un `429` obtient une nouvelle tentative après environ huit secondes. Définissez `rate_limit_retries: 0` pour désactiver la nouvelle tentative, et `rate_limit_backoff_seconds` pour modifier l'attente.
- **Greenhouse lit une liste de sites plus large sur demande.** `sources.greenhouse.boards` nomme les sites que vous voulez. Définissez `sources.greenhouse.discovery: broad` pour analyser également la liste groupée de 619 identifiants dans `data/sources/greenhouse_slugs_broad.txt`, et Sweepy ajoute tout site que votre profil nomme déjà. `sources.greenhouse.concurrency` définit combien de sites Sweepy lit à la fois : 20 en mode large, 1 sinon. Une sonde large génère volontairement de nombreuses réponses HTTP 404. Sweepy signale le nombre d'échecs et les dix premiers identifiants dans un seul avertissement au lieu d'une ligne par site.
- **Les proxys restent optionnels par moteur.** L'assistant les lit depuis un fichier ou en accepte un en ligne, masque le mot de passe pendant la saisie et n'affiche jamais le contenu. `hirehunt` ne propose pas d'option de proxy, donc Sweepy consigne un avertissement lorsqu'un profil en configure un.
- **Le cache démarre activé.** Une requête répétée avec les mêmes moteurs et paramètres renvoie les résultats précédents pendant une heure. Videz-le avec `cache.enabled: false`, ou raccourcissez `ttl_seconds`.
- **Les délais d'expiration s'arrêtent à la frontière.** Python ne peut pas arrêter un thread déjà bloqué dans un appel de bibliothèque. Sweepy cesse d'attendre et passe à la suite, et chaque bibliothèque applique ses propres délais d'expiration HTTP en dessous.
- **Le disjoncteur ignore un moteur défaillant.** Après cinq échecs consécutifs, Sweepy cesse d'appeler ce moteur pendant 30 secondes et le signale dans `skipped_sources`.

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

- **Un seul métro est transmis à Indeed, LinkedIn et consorts.** `primary_location` le choisit, puis `search.location`, puis la première entrée de `search.locations`, puis le ZIP. Le filtre de zone couvre toujours chaque ville que vous avez nommée.
- **Un code ZIP et un rayon remplacent une ville seule.** `zip` avec `radius_miles` s'étend à chaque ville située dans le cercle, et un `location` à côté s'y ajoute à la liste. Un profil qui indiquait `New York, NY` avec 25 miles autour de `11101` filtrait auparavant sur la seule ville, ce qui écartait Brooklyn, Queens et Jersey City ; il conserve désormais 147 offres sur 325 au lieu de 77.
- **`max_query_pairs` délimite la portée de l’opération de multiplication.** Le nombre de postes proposés par profil ne doit pas dépasser un plafond fixé. Un profil qui mentionne trois métropoles envoie donc quatre offres par métropole, et non douze comme prévu initialement.
- **Le PDF imprime les meilleures fiches et le CSV conserve chaque ligne.** `report.max_postings` (300 par défaut) borne l'ensemble dans lequel le PDF puise, et `report.max_cards` (24 par défaut) définit combien de fiches il imprime. Le CSV et JSON contiennent chaque ligne.
- **Le cache se purge lui-même.** Chaque exécution supprime les lignes dépassant `cache.ttl_seconds` et en conserve au plus 2 000, afin qu'un profil national ne puisse pas faire croître le fichier sans limite.

### <a name="paid-in-the-currency-you-think-in"></a>Payé dans la devise dans laquelle vous pensez

Une carte affiche le montant propre de l'annonce, et à côté, le même montant dans votre devise :

```yaml
report:
  currency_conversion:
    enabled: true      # default
    target: ""         # blank follows the profile's country; or write "USD", "CAD", "EUR"
```

- **La conversion est purement présentationnelle.** `min_amount`, `max_amount` et `currency` restent exactement tels que l'offre les a imprimés. Le chiffre converti atterrit dans `converted_currency`, `converted_min_amount`, `converted_max_amount`, `fx_rate`, `fx_as_of` et `converted_comp`, et la fiche l'imprime sous la forme `≈ 70K - 81K USD @ 2026-12-08`.
- **Il ne supprime jamais une offre.** `min_salary` compare toujours uniquement des chiffres dans la devise du profil, car un taux obsolète masquerait de vrais emplois.
- **Les taux proviennent du flux de référence de la BCE** via `api.frankfurter.app` : pas de clé, pas de compte. Les réponses sont mises en cache pendant un jour, et `data/fx/rates.json` est un instantané versionné pour qu'une exécution hors ligne s'affiche quand même. Une paire sans taux conserve son chiffre d'origine au lieu d'en afficher un inventé.

### <a name="searching-board-hosts-with-your-own-api-key"></a>Rechercher les offres sur les hôtes de sites avec votre propre clé API

Certaines offres se trouvent sur un hôte de site qu'aucun annuaire ATS ne répertorie. Sweepy peut les demander à un moteur de recherche :

```yaml
site_search:
  enabled: true        # default; with no stored key the layer does nothing
  provider: brave      # brave, tavily, or searxng
  cadence: weekly      # every_sweep, weekly, or custom
  rotate_days: 7       # used only when cadence is custom
  queries_per_sweep: 0 # 0 means one full pass for the chosen cadence
  cache_hours: 24
```

Exécutez `Sweepy's Toolbox → Set up API search` pour choisir un fournisseur, collez la clé dans une invite masquée et laissez Sweepy dépenser une requête en direct pour la valider avant de stocker quoi que ce soit. La clé va dans le magasin de secrets de votre système d'exploitation — DPAPI sous Windows, Keychain sous macOS, Secret Service sous Linux — et il n'existe aucun repli en clair. Le profil n'enregistre que le fournisseur et la fréquence. `sweepy --forget-search-key` la supprime, et `SWEEPY_BRAVE_KEY`, `SWEEPY_TAVILY_KEY` ou `SWEEPY_SEARXNG_URL` dans l'environnement ont priorité sur le magasin.

Une instance SearXNG ne nécessite aucune clé, donc son URL de base est le seul identifiant et elle reste dans le profil sous `site_search.base_url`. Sweepy appelle le fournisseur que le profil nomme, et une analyse, l'outil MCP `site_search` et `engine_catalog` lisent tous la même réponse.

Le coût est la raison d'être de la fréquence. Brave offre 20 $ de crédit par mois, Tavily 1 000 crédits sans carte, et une instance SearXNG que vous hébergez répond gratuitement. `weekly` fait tourner un hôte de site par analyse, de sorte qu'un profil quotidien paie une fraction des requêtes qu'un passage complet coûte.


### <a name="outside-the-united-states"></a>Hors des États-Unis

Sweepy lit un nom de lieu depuis un gazetier intégré de 34 255 villes dans 244 pays, plus une table de pays de 252 entrées avec leurs subdivisions, afin qu'un profil rédigé à Londres se comporte comme un profil rédigé à New York :

```yaml
name: "London Sales"
search:
  titles: ["Account Executive", "Sales Manager"]
  location: "London, UK"       # or "London, ENG, GB"
  radius_km: 40                # kilometres; a US profile uses radius_miles
  country: GB                  # optional: derived from the place otherwise
```

- **Un rayon fonctionne sans ZIP.** `radius_km` autour d'une ville nommée s'étend à chaque ville à l'intérieur du cercle. `radius_unit` remplace la valeur par défaut, qui est en miles pour un profil américain et en kilomètres pour tout autre pays. L'expansion lit `data/geo/cities.csv`, qui occupe 3,2 Mo dans le dépôt. Exécutez `python tools/fetch_geo_data.py --all` pour l'actualiser.
- **Les noms ambigus exigent des preuves, pas une supposition.** `Berlin, CT`, `Hamburg, PA` et `Toronto, OH` restent américains. `Berlin, Germany` et `Toronto, Canada` se résolvent à l'étranger. Un nom qui pourrait appartenir à deux pays et ne porte aucune autre preuve laisse le filtre de pays désactivé. L'offre est conservée au lieu de disparaître. Ce vide laisse aussi la route Indeed non définie, ce qui signifie que l'analyse interroge le site américain. Écrivez `London, UK` ou définissez `country: GB` pour l'acheminer, et le journal imprime ce correctif chaque fois qu'il s'applique.
- **`min_salary` représente la monnaie du pays du profil.** Sweepy ne prend pas en charge les taux de change. Une offre tarifée dans une autre monnaie n’est jamais exclue, même si son prix est inférieur au seuil minimum, car un taux obsolète pourrait masquer des offres réelles.
- **Chaque requête va au site Indeed de ce pays.** `country: GB` interroge indeed.co.uk ; le site américain n'est pas interrogé. Indeed publie un site pour 71 des 252 pays. Les autres, dont la République dominicaine, le Laos, le Mali et la Russie, obtiennent LinkedIn et les flux publics à distance, et le rapport nomme la lacune au lieu d'imprimer une analyse vide.
- **Le transfert omet les canaux qui n'existent pas là-bas.** Une analyse à Londres renvoie vers `uk.indeed.com` et écarte ZipRecruiter, GovernmentJobs, Snagajob et Craigslist, car `www.indeed.com` et `london.craigslist.org` pointent tous deux vers l'Amérique du Nord. Dans un pays qu'Indeed ne dessert pas, le bloc de transfert est vide et le rapport en explique la raison.
- **Une graine Workday appartient à un pays, ou à tous les pays.** Un profil lit les graines étiquetées avec son propre pays plus les graines globales, et le signale lorsqu'un pays n'en a aucune plutôt que de dépenser des requêtes sur l'Ohio. Treize des 46 graines vérifiées répondent aujourd'hui hors des États-Unis : Maersk, Salesforce, Cisco, Intel, PPG, Mastercard, ASML, Sony, Blackstone et Bain Capital comme sites globaux, et Aviva Canada, BMO et CIBC comme sites canadiens.
- **Les intitulés suivent la langue.** Un secteur porte des intitulés locaux à côté de ses intitulés canoniques anglais : `sales assistant` et `staff nurse` pour la Grande-Bretagne, `ejecutivo de ventas` et `enfermero` pour l'Espagne et l'Amérique latine, plus les équivalents français, allemand, portugais et italien pour les ventes. Neuf locales sont disponibles : `en-GB`, `en-CA`, `es`, `fr`, `de`, `pt`, `it`, `sv` et `nl`. Le pays dans `location` les sélectionne. Un profil à Londres demande `staff nurse` et un profil à Saint-Domingue demande `ejecutivo de ventas` sans réglage supplémentaire. Un intitulé local coûte une requête, il dispose donc de sa propre allocation : `max_locale_queries` (4 par défaut) plafonne combien sont envoyés, et le reste reconnaît quand même les offres. Définissez `locale` pour remplacer le pays, ou écrivez `title_aliases` pour ajouter des équivalents que les secteurs manquent. Sweepy les recherche aussi.
- **Dix-sept secteurs parlent l’anglais britannique, et trois parlent le canadien.** Un profil d’entrepôt londonien recherche désormais `warehouse operative`, `transport manager` et `distribution centre manager`. Un hôpital britannique recherche `healthcare assistant` et `carer`. Une clinique de Toronto recherche `registered practical nurse`. L’anglais canadien se trouve dans son propre bloc `en-CA` parce qu’il partage la plupart des intitulés avec la liste américaine. Un secteur sans bloc `en-GB` conserve les canoniques. Un balayage américain envoie exactement les requêtes qu’il envoyait auparavant. Le suédois et le néerlandais figurent dans les quatre secteurs qui recrutent sur ces marchés : informatique et mathématiques, ventes, soutien administratif et de bureau, et transport.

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
| `mcf` MyCareersFuture | Singapour | Ouvert, sans clé | Le salaire est obligatoire par la loi. Une fourchette de rémunération arrive structurée, avec le district et la date de publication |
| `ba` Arbeitsagentur Jobsuche | Allemagne | La clé client qu'envoie l'application web de l'agence elle-même | Les offres que les employeurs allemands déclarent à l'agence, avec le corps de l'offre issu du point de terminaison de détail |
| `mjm:ng` MyJobMag | Nigeria | Ouvert, sans clé | Vingt cartes par page, et chaque page d'offre publie un schéma schema.org `JobPosting` avec la ville, la région et la date |
| `mjm:ke` MyJobMag | Kenya | Ouvert, sans clé | Le même lecteur. Les pages kényanes ne publient aucun bloc schema. La ville provient de la ligne d'informations clés de la page elle-même |
| `mjm:za` MyJobMag | Afrique du Sud | Ouvert, sans clé | Le même lecteur encore, en rands |
| `cj` CareerJunction | Afrique du Sud | Ouvert, sans clé | Vingt-cinq cartes par page, chacune affichant la fourchette en rands, la ville et la date de publication |
| `tnj` Tanitjobs | Tunisie | Ouvert, sans clé | Des cartes en français indiquant l'employeur et la ville |
| `jobtech` Arbetsformedlingen | Suède | Ouvert, sans clé | L'API de recherche publique de l'agence : ville, métier, type de rémunération et corps de l'offre sous forme de champs structurés |
| `reed` Reed | Grande-Bretagne | Ouvert, sans clé | Vingt-sept cartes par page, chacune affichant la fourchette de rémunération, la ville et l'auteur de l'annonce |
| `jobbank` Job Bank Canada | Canada | Ouvert, sans clé | Le site fédéral, vingt-cinq cartes par page avec la rémunération et la ville |
| `talentca` Talent.com Canada | Canada | Ouvert, sans clé | Vingt cartes par page ; la fourchette de rémunération figure dans le libellé d'icône propre à la carte |
| `eluta` Eluta | Canada | Ouvert, sans clé | Vingt cartes par page, chacune affichant l'employeur, la ville et la fourchette de rémunération. Le site affiche un taux horaire avec `/hr` et un montant annuel sans suffixe, si bien que le lecteur interprète l'ordre de grandeur comme l'unité |
| `alberta` Alberta Job Postings | Alberta | Ouvert, sans clé | Le site du gouvernement provincial, cinquante lignes par page. Alberta uniquement : un profil de Toronto ne le lit pas. Le site n'affiche aucun employeur, car la province est l'employeur |
| `bandana` Bandana | États-Unis | Ouvert, sans clé | Un index local d'abord. Sa recherche exige un centre-ville et une zone de délimitation, et ses lignes ne portent aucun titre, si bien que le lecteur lit jusqu'à douze pages d'offres par requête. Une ville qu'il ne peut pas localiser ne renvoie rien plutôt que des résultats américains venus de n'importe où |
| `elempleo` Elempleo | Colombie | Ouvert, sans clé | Vingt cartes par page avec l'employeur et une date de publication relative |
| `empregos` Empregos.com.br | Brésil | Ouvert, sans clé | Vingt cartes par page avec l'employeur sur chacune |
| `bayt` Bayt | Émirats arabes unis | Ouvert, sans clé | Trente cartes par page, chacune affichant la ville, le pays et la fourchette de rémunération |
| `jbm:gh` Jobberman | Ghana | Ouvert, sans clé | Vingt cartes par page ; la rangée de badges porte la ville, le type d'emploi et la rémunération |
| `jbm:ng` Jobberman | Nigeria | Ouvert, sans clé | Le même lecteur sur l'hôte nigérian, en nairas |
| `jwk` Jobweb Kenya | Kenya | Ouvert, sans clé | Vingt-quatre cartes par page avec la ville et la date |
| `jobswa` Jobs WA | Australie-Occidentale | Ouvert, sans clé | Le site du gouvernement de l'État, et uniquement pour WA. Deux requêtes : la page inclut cinq champs cachés, et les résultats arrivent sous forme de Turbo Stream |
| `ethical` Ethical Jobs | Australie | Ouvert, sans clé | Trente cartes par page, chacune affichant la région, la banlieue et l'employeur. Le site national à but non lucratif, et le seul site lisible qui couvre Sydney et Melbourne |
| `qldjob` SmartJobs Queensland | Queensland | Ouvert, sans clé | Le site du gouvernement de l'État, interrogé via `in_position`. Titres du secteur public uniquement : une seule offre commerciale dans tout l'État |
| `nzgovt` NZ Government Jobs | Nouvelle-Zélande | Ouvert, sans clé | Le tableau du secteur public, avec l'employeur, la ville, la date de publication, la date de clôture et la tranche de rémunération en NZD lorsque l'offre en affiche une. `robots.txt` autorise le chemin de recherche |

L'Afrique avait besoin de sa propre ligne dans ce tableau, car le continent compte quatre sites Indeed pour cinquante-huit pays. Mesuré le 2026-12-01, une analyse à Lagos a trouvé 28 offres à Lagos là où le site national n'avait rien renvoyé, et une analyse à Nairobi a trouvé 13 offres à Nairobi là où le pays n'avait aucun site. Les deux CSV portaient `MyJobMag` sur chaque ligne.

Vingt-quatre sites couvrent six continents. Vingt-trois d'entre eux ont répondu avec des offres le 2026-12-01 et le 2026-12-02 ; `eluta`, `alberta` et `bandana` ont répondu le 2026-12-08 :

| Continent | Sites |
|---|---|
| Amérique du Nord | `jobbank`, `talentca`, `eluta`, `alberta`, `bandana` |
| Amérique du Sud | `elempleo`, `empregos`, ainsi que les dix-huit pays couverts par Computrabajo |
| Europe | `ba`, `jobtech`, `reed` |
| Asie | `mcf`, `bayt` |
| Afrique | `mjm` (trois hôtes), `cj`, `tnj`, `jbm:gh`, `jbm:ng`, `jwk` |
| Océanie | `jobswa`, `ethical`, `qldjob`, `nzgovt` |

Chaque plateforme répond selon son propre vocabulaire ; Sweepy s’adapte lorsque l’index utilisé par la plateforme est inhabituel. Par exemple, Jobs WA recherche des emplois un par mot. Le 01/12/2026, la requête `sales associate` a retourné cinq résultats, aucun n’a été conservé ; la requête `sales` a retourné douze résultats, deux seulement ont été conservés. La plateforme déclare maintenant utiliser l’index `head_word: true`. La fonction « sweep » demande à la plateforme le mot qui figure en tête de chaque offre d’emploi et fusionne les résultats dupliqués en une seule réponse. De plus, Sweepy utilise ses propres termes pour désigner les différents types de postes (`retail`, `shop`, `store`, `customer service`) ; ainsi, le terme `Shop Supervisor` est interprété comme désignant un poste de vente. Un profil qui spécifie l’option `sources.locale_boards.queries` annule ces règles et envoie directement le contenu saisi par l’utilisateur.

Un site d’emploi peut également indiquer le temps nécessaire pour effectuer une recherche. La page de recherche de Bayt pèse 237 Ko et prend 22 secondes à charger depuis ce réseau ; par conséquent, la valeur par défaut de 20 secondes a expiré avant même que la première réponse ne soit affichée. Bayt indique désormais un temps de chargement de 45 secondes. Une recherche menée à Dubaï a permis de trouver 27 offres, alors qu’auparavant aucune n’était visible. Le problème est similaire pour MyCareersFuture : une seule réponse pèse entre 135 et 253 Ko et prend entre 8 et 13 secondes à charger. Avec une valeur par défaut de 20 secondes, la lecture des résultats a pris plus de temps que prévu, provoquant l’arrêt temporaire de la recherche pour toute la durée de cette dernière. MyCareersFuture indique également un temps de chargement de 45 secondes. Un site qui utilise un bot pour répondre aux demandes génère une erreur spécifique au lieu de signaler un marché vide.

Un tableau qui couvre une partie d'un pays déclare ses `regions`. `jobswa` déclare `WA` et `qldjob` déclare `QLD`, donc un profil de Sydney ou de Melbourne ignore les deux et ne lit rien auprès d'eux ; avant le filtre, un rapport de Sydney contenait trois annonces de Perth. Le tableau national, `ethical`, ne déclare aucune région et répond à chaque profil australien.

L’Australie a été le marché le plus difficile à couvrir, et la raison en est principalement l’offre d’emplois plutôt que les problèmes techniques liés à l’analyse des données. Les mesures ont été effectuées le 01/12/2026 en utilisant l’agent déclaré : SEEK. Les pages web d’Indeed, d’Adzuna, de CareerOne, de I Work for NSW et de Jobs TAS retournaient un code d’erreur 403. Jora, Workforce Australia et Career VIC interdisent l’accès à leurs données de recherche via le fichier robots.txt. APS Jobs renvoyait un code d’erreur 404. Careerjet affichait un code 200, mais aucune offre d’emploi n’était visible sur la page. Les services suivants ont fourni des résultats corrects : Indeed via JobSpy, l’API officielle d’Adzuna avec une clé gratuite, Jobs WA pour le secteur public de l’Australie-Occidentale, SmartJobs Queensland pour le secteur public du Queensland, et Ethical Jobs, l’organisation à but non lucratif nationale.

Les données ont été mesurées après que les deux lecteurs aient effectué une recherche chacun (une recherche représentée par `sales associate` ou `sales assistant`) dans chaque ville.

| Ville | Offres d’emploi | À l’intérieur de la ville | Avant |
|---|---|---|---|
| Sydney | 13 candidats proposés par Ethical Jobs | 9 | 0 |
| Melbourne | 13 candidats proposés par Ethical Jobs | 3 | 0 |
| Brisbane | Offre proposée par Ethical Jobs | 1 | 0 |
| Perth | 13 offres de Ethical Jobs, 3 offres de Jobs WA | 2 | 3 |

Ethical Jobs est l’endroit où le travail commercial australien figure réellement sur un tableau lisible : le commerce caritatif. Les lignes de Sydney sont des annonces de `Shop Assistant` de St Vincent de Paul à Brookvale, Surry Hills, Greystanes, Mosman et North Parramatta, ainsi que `Store Manager` à Caringbah et Glebe, `Inside Sales Representative` à Rydalmere, et un poste de `Customer Service Sales Specialist` à Parramatta. L’index du site exige chaque mot d’une requête : `sales associate` n’a renvoyé aucune tuile tandis que `sales` en a renvoyé trente. Le tableau déclare donc `head_word: true`, et c’est sa liste d’alias qui permet à un `Shop Assistant` d’être compté comme travail commercial.

Cela laisse deux limites honnêtes. Le recrutement privé dans le commerce de détail se fait toujours sur SEEK et Indeed, et Sweepy ne le lit que via Indeed, ou via Adzuna une fois qu'une clé gratuite est configurée. Et SmartJobs Queensland est un site du secteur public : toute son offre publique de postes de vente dans l'État se résume à une seule annonce. Un profil de vente dans le Queensland tire ses lignes d'Ethical Jobs, et non du site gouvernemental.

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

- **La rétention est une cadence de re-signalement.** Sweepy masque une offre jusqu'à ce que `retention_days` s'écoulent, puis la signale de nouveau. Une annonce active en continu revient au plus tous les quatre jours.
- **La correspondance est indulgente par défaut.** Sweepy compare les URL canoniques après avoir retiré les paramètres de suivi et les fragments. Il se rabat ensuite sur le titre, l'entreprise et le lieu normalisés, si bien qu'une republication sur un autre site compte comme le même poste. Définissez `match: url` pour exiger une correspondance d'URL canonique.
- **Seules les offres actives sont prises en compte.** Une offre est considérée comme active après que son URL ait été validée. Les liens expirés ne disparaissent jamais des listes.
- **Les appelants MCP obtiennent le même comportement par défaut.** `run_sweep` signale `previously_seen_count` et `new_count`. Passez `include_seen=true` pour revoir les offres antérieures, ou appelez `clear_history` pour les oublier. `create_profile` accepte `history_config`.

### <a name="shift-schedule-and-credential-filters"></a>Filtres de décalage horaire, d'horaire et de crédences

Un titre de recherche affiche toutes les offres d’emploi disponibles sur le site. Quatre paramètres (indiqués par `search`) permettent de filtrer la liste en fonction des informations fournies dans l’annonce elle-même. Sweepy lit à la fois le titre et le contenu de l’annonce, et conserve uniquement celles qui ne contiennent aucune information utile ou pertinente.

```yaml
search:
  shifts: [first, second]           # allowed shifts; others drop
  schedules: [full-time]            # commitment pattern; never trips the shift filter
  credentials_required: [forklift]  # keep only postings that name one of these
  credentials_excluded: [CDL-A]     # drop postings that name one of these
```

- **Les noms de postes correspondent aux mots employés dans les offres.** `first`, `1st`, `day`, `second`, `2nd`, `afternoon`, `swing`, `evening`, `third`, `3rd`, `night`, `overnight` et `graveyard` correspondent chacun à un poste. `rotating` et `on-call` comptent aussi, lorsque l'offre associe le mot à un poste (`rotating shifts`, `on-call rotation`).
- **Les postes et les horaires répondent à des questions différentes.** `shifts` détermine le moment de la journée. `schedules` détermine l'engagement : `full-time`, `part-time`, `weekend`, `seasonal`. Un jeton se place sur son propre axe où que vous l'écriviez, si bien qu'une offre qui indique `full-time` ne déclenche jamais un filtre de poste.
- **Le silence conserve l'offre.** Une offre qui ne nomme aucun poste reste dans le rapport. Sweepy n'écarte une offre que lorsqu'elle nomme un poste hors de votre liste.
- **`credentials_required`** désigne une condition « ou l’une quelconque des ». Une offre d’emploi est considérée comme correspondant à cette condition si elle mentionne au moins l’un des termes listés dans son titre ou son contenu.
- **Un filtre qui viderait l'analyse se retire.** Vous ne recevez jamais un rapport vide à cause de votre propre filtre. Sweepy journalise la protection et conserve toutes les offres.
- **Les décomptes restent visibles.** Sweepy journalise ce que chaque filtre a retiré, écrit la même ligne dans le PDF et consigne l'entrée dans `skipped_sources` avec `kind: filter`.

Mesure effectuée le 01/12/2026 sur **522 offres d’emploi en ligne** provenant des six sources publiques : `shifts: [first, second]` a supprimé **9** de ces offres. Une version simplifiée (à un seul axe) du même filtre a supprimé **101** offres, car 82 d’entre elles ne contenaient que l’indication « `full-time` » et rien d’autre. `credentials_excluded: [CDL]` n’a supprimé aucune des 522 offres, ce qui correspond à la manière dont une source d’offres d’emploi pour des postes de type ingénierie à distance devrait se comporter.

### <a name="channels-sweepy-leaves-to-you"></a>Les canaux que Sweepy met à votre disposition…

Indeed, ZipRecruiter, GovernmentJobs, Snagajob et Craigslist refusent la lecture automatisée. Sweepy ne les combat pas. Il construit l'URL de recherche sur laquelle une personne arriverait, avec vos titres, votre lieu et votre rayon, puis imprime un bloc **Search these yourself** après l'analyse et le répète dans le PDF sous forme de liens cliquables. `run_sweep` renvoie la même liste sous `handoff`.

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

L'orchestrateur gère le reste. Il distribue par nom et applique le délai d'expiration. Toute trame qui revient est normalisée.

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

Le catalogue couvre les 23 grands groupes SOC, un fichier chacun dans `data/sectors/`. Chaque fichier contient les intitulés à rechercher, des alias qui élargissent ce qui compte comme correspondance, des intitulés à exclure, ainsi que les diplômes et les horaires propres au domaine.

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

Créer un nouveau secteur prenait environ une heure, et presque rien de ce temps n'était consacré à l'écriture. L'essentiel de cette heure passait dans deux corvées : déterminer quels tableaux d'employeurs répondent encore, et lire une page de résultats pour confirmer que les intitulés correspondent aux bonnes offres. `tools/make_sector_profile.py` fait les deux.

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

L'entretien de l'assistant est accessible à un agent. `profile_interview_questions` renvoie les dix-sept questions dans l'ordre où l'assistant les pose, chacune avec son id, le champ de profil qu'elle renseigne, un indicateur obligatoire et la valeur par défaut qu'un profil enregistré contient déjà. Posez chaque question à l'utilisateur, puis transmettez les réponses à `create_profile_from_interview` indexées par id. L'outil valide chaque réponse, résout le chemin du CV et écrit le même YAML que l'assistant, de sorte qu'un profil créé dans le chat s'ouvre dans l'assistant et inversement. Passez `profile_path` pour mettre à jour un profil enregistré : les réponses omises conservent leurs valeurs enregistrées, et les sections sur lesquelles l'entretien ne pose jamais de question sont préservées.

`create_profile` accède aux autres écrans de l’assistant. `boards` sélectionne les options relatives à chaque moteur de recherche dans le sélecteur, y compris `locale_boards`, `free_api` et `keyed_api`. `custom_platforms` définit les outils d’agrégation des résultats. `export_formats` et `output_dir` configurent les paramètres d’exportation des données. `timezone` nomme les fichiers de rapport. `report_config` choisit le style visuel des informations affichées ainsi que le nombre de cartes présentées. `debug` active la fonction de rotation automatique des données enregistrées dans le journal. `sources_config` conserve également les paramètres relatifs aux moteurs de recherche, tels que les proxy, les fournisseurs de données utilisés et les plafonds budgétaires spécifiés par Workday.

`engine_catalog` rapporte les éléments de preuve dont un agent a besoin pour choisir des moteurs, et il ne fait aucun choix. Il liste chaque moteur avec son état d'installation, ses capacités, ses erreurs de préflight et ses boards. Il liste aussi chaque board de locale avec les pays et les États qu'il dessert, ainsi que le nombre de seeds que chaque lecteur natif conserve pour le pays du profil. Un fournisseur à clé nomme les pays que sa route atteint, plus `serves_country` pour celui du profil lui-même, afin qu'un agent voie qu'Adzuna répond sur 19 marchés tandis que USAJobs ne répond qu'aux États-Unis. Le même appel rapporte ce que le profil recherche déjà. Passez `profile_path` pour que le pays et la subdivision soient résolus depuis ce profil, ou passez `location` et `country` avant qu'un profil n'existe. `configure_engines` écrit le choix de l'agent : `engines` remplace `sources.enabled`, `boards` reprend une réponse de sélecteur, et `locale_sites` active des boards nationaux nommés après avoir vérifié que chacun dessert le pays du profil. `dry_run` valide le plan sans écrire. `create_profile` accepte les mêmes arguments `engines` et `locale_sites`. Un agent construit un profil à partir de son propre jugement en un seul appel.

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

Sweepy récupère un portfolio en ligne pour en lire les titres et les liens. Lorsqu'une page bloque la requête, la carte conserve le lien et ignore la liste des pièces. La carte PDF affiche le portfolio et ses pièces. Les exports CSV et JSON ajoutent `portfolio_url`, `portfolio_pieces` et `portfolio_highlight`.

Pour associer un portfolio à un profil enregistré, appelez `set_portfolio` depuis le MCP ou répondez à l'étape portfolio de l'assistant. Une configuration sans interface accepte `--portfolio` et `--portfolio-track`.

`render_report` prend un argument `playbook` pour la zone de stratégie de clôture. Écrivez en prose simple. Sweepy échappe les esperluettes et transforme les sauts de ligne en retours à la ligne. `**bold**` s'affiche en texte gras, et les chevrons deviennent du texte simple. Sweepy stocke le playbook avec la session, et un rendu ultérieur le réutilise au lieu de celui généré. Le démarrage d'une nouvelle analyse l'efface.

En mode `agent`, `render_report` refuse de construire un rapport mixte. Il renvoie une erreur listant les identifiants d'offres non évaluées. L'assistant lit cette liste et soumet des jugements pour les identifiants manquants. Les profils qui veulent des rapports par mots-clés uniquement définissent `report.assessment: "keyword"`. Une exécution en ligne de commande signale aussi le chevauchement de mots-clés, puisqu'aucun agent ne fournit de jugements. Définissez `SWEEPY_REQUIRE_JUDGMENTS=1` lorsque le contrôle doit s'appliquer à chaque profil et aussi à `export_report`.

Une analyse en direct parcourt les sites pendant une minute ou plus. Le serveur MCP l'exécute en arrière-plan. `run_sweep` attend au plus 45 secondes puis renvoie `sweep_status: "running"` avec un `job_id`. Interrogez `get_sweep_status` jusqu'à ce qu'il signale `completed`. L'analyse continue si le client se déconnecte. Définissez `SWEEPY_MCP_WAIT_SECONDS` pour réduire l'attente sur les hôtes aux délais d'outil plus stricts.

- Les profils créés via MCP utilisent les moteurs intégrés plus les moteurs optionnels installés qui passent leurs contrôles de configuration par défaut.
- Fournissez `sources_config` pour choisir les moteurs explicitement.
- OpenRoles exige un slug pour chaque entreprise.

L'assistant peut vérifier les résultats et combler les lacunes avec ses outils de recherche. Il doit vérifier les sources et les offres ignorées par rapport aux pages carrière des employeurs. Il doit ajouter les omissions vérifiées et étiqueter comme non vérifiées les annonces inaccessibles. Il doit signaler lorsqu'il ne peut pas confirmer une couverture complète.

Lisez [MCP integration](https://pvega62.github.io/software/fr/docs/sweepy/reference/mcp-integration) pour les étapes de configuration.

Chaque outil MCP publie des indications en lecture seule, destructives, idempotentes et à monde ouvert. Les hôtes compatibles lisent ces indications avant d'appeler l'outil.

## <a name="before-you-upload-your-resume"></a>Avant de téléverser votre CV

Votre mise en page détermine la quantité de texte que Sweepy peut lire. Une conception sur deux colonnes, un tableau ou une page numérisée brouille le texte que lit le moteur et fait baisser vos scores. Une seule colonne propre de vrai texte s'extrait le plus fiablement, et les systèmes de suivi des candidatures la lisent de la même manière.

Lisez [Resume formatting tips](https://pvega62.github.io/software/fr/docs/sweepy/guides/resume-tips) avant votre première analyse.

## <a name="documentation"></a>Documentation

### <a name="getting-started"></a>Premiers pas

- [Introduction](https://pvega62.github.io/software/fr/docs/sweepy/intro)
- [Installation](https://pvega62.github.io/software/fr/docs/sweepy/installation)
- [Configuration](https://pvega62.github.io/software/fr/docs/sweepy/setup)
- [Lancer votre première analyse](https://pvega62.github.io/software/fr/docs/sweepy/first-sweep)
- [Comprendre vos résultats](https://pvega62.github.io/software/fr/docs/sweepy/understanding-results)
- [Précautions liées aux paramètres régionaux](https://pvega62.github.io/software/fr/docs/sweepy/locale-caveats)

### <a name="resumes-and-match-scores"></a>CV et scores de correspondance

- [Conseils de mise en forme du CV](https://pvega62.github.io/software/fr/docs/sweepy/guides/resume-tips)
- [Notation et limites](https://pvega62.github.io/software/fr/docs/sweepy/guides/scoring-and-limits)

### <a name="command-and-configuration-reference"></a>Référence des commandes et de la configuration

- [Commandes et options](https://pvega62.github.io/software/fr/docs/sweepy/reference/cli-reference)
- [Référence de la configuration](https://pvega62.github.io/software/fr/docs/sweepy/reference/configuration-reference)
- [Sources d'offres et plateformes](https://pvega62.github.io/software/fr/docs/sweepy/reference/sources-and-platforms)
- [Secteurs](https://pvega62.github.io/software/fr/docs/sweepy/reference/sectors)
- [Intégration MCP](https://pvega62.github.io/software/fr/docs/sweepy/reference/mcp-integration)
- [Référence des outils MCP](https://pvega62.github.io/software/fr/docs/sweepy/reference/mcp-tool-reference)
- [Référence pour les développeurs](https://pvega62.github.io/software/fr/docs/sweepy/reference/developer-reference)

## <a name="legal-and-responsible-use"></a>Utilisation légale et responsable

Sweepy collecte les offres des sites d'emploi publics et des API des sites d'emploi. La collecte peut enfreindre les conditions d'utilisation de certaines plateformes. Consultez ces conditions avant de vous appuyer sur l'outil.

- Utilisez-le pour une **recherche d'emploi personnelle**. Ne l'utilisez pas pour une collecte massive ou une redistribution.
- Respectez les limites de débit. Sweepy envoie un User-Agent courtois et un court délai entre les requêtes. Augmentez le délai avec la variable d'environnement `SWEEPY_SOURCE_DELAY`.
- Sweepy ne fournit pas de conseils juridiques.

La collecte s'exécute via [`python-jobspy`](https://github.com/Bunsly/JobSpy) et, si vous les installez, [`hirehunt`](https://pypi.org/project/hirehunt/), [`openroles`](https://pypi.org/project/openroles/) et [`jobdrop`](https://pypi.org/project/jobdrop/). Chaque projet publie ses propres notes d'utilisation. La collecte sur Google Jobs, LinkedIn, Indeed et Glassdoor peut enfreindre les conditions d'utilisation de ces plateformes. Faire passer une requête par un proxy payant ou un acteur géré change qui l'envoie, pas si la plateforme l'autorise.

## <a name="license"></a>Licence

Sweepy est publié sous [MIT License](../LICENSE).
