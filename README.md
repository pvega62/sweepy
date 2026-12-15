<div align="center">
<pre>
████  █   █  ████  ████  ████  █   █
█     █   █  █     █     █  █  █   █
████  █ █ █  ███   ███   ████   █ █ 
   █  ██ ██  █     █     █       █  
████  █   █  ████  ████  █       █  
</pre>
</div>
<h1 align="center">Sweepy: Multi-Engine Job Search and Scoring</h1>

<p align="center">
  <strong>Search smarter, better, faster, stronger.</strong><br>
  Parallel job scraping across top platforms, automated resume scoring, and ranked reporting.
</p>

<p align="center">
  <a href="https://github.com/pvega62/sweepy/actions"><img src="https://github.com/pvega62/sweepy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white" alt="Python 3.10 or newer"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License"></a>
  <a href="https://m8ven.ai/mcp/pvega62-sweepy-07ewva?s=readme"><img src="https://m8ven.ai/badge/mcp/pvega62-sweepy-07ewva?v=a2ea0bac35a4ed6e7512771f55ab2271" alt="M8ven Score"></a>
</p>

<p align="center">
  <a href="#quick-start"><strong>Quick start</strong></a> ·
  <a href="#features">Features</a> ·
  <a href="#job-engines">Job engines</a> ·
  <a href="#portfolio-support">Portfolio support</a> ·
  <a href="#documentation">Documentation</a> ·
  <a href="https://github.com/pvega62/sweepy/issues/new">Report an issue</a>
</p>

<p align="center">
  <strong>English</strong> · <a href="readme/README.es.md">Español</a> · <a href="readme/README.fr.md">Français</a> · <a href="readme/README.hi.md">हिन्दी</a> · <a href="readme/README.ja.md">日本語</a> · <a href="readme/README.ar.md">العربية</a> · <a href="readme/README.zh.md">简体中文</a>
</p>

---

Sweepy is a free tool that searches job boards and scores each posting against your resume. It reads company career sites and job boards, drops duplicate and expired listings, then writes a ranked report. You can turn off duplicate checking for one sweep without changing your profile. The setup wizard opens a launchpad for searches, profile setup, search tuning, and Sweepy's Toolbox tasks such as engine and aggregator management.

> See **[CHANGELOG.md](CHANGELOG.md)** for the current version and release history.

## Features

- **Searches across supported sources.** New profiles use JobSpy and national boards available for the search country. Add named employer boards or opt into curated lists for ATS readers such as Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Personio, Recruitee, and Rippling. Public feeds and optional keyed aggregators add more sources. Coverage varies by country and source; Sweepy does not claim complete job-market coverage.
- **Keeps to your area.** Name a city, a state, a list of places, or a ZIP plus a radius. Sweepy drops postings whose location falls outside it and reports how many it dropped. Leave every place setting out and the search covers the whole country.
- **Works outside the United States.** Any country in the GeoNames gazetteer resolves: `London, UK`, `Santo Domingo, Dominican Republic`, `Kowloon, Hong Kong`, `Timbuktu, Mali`. A radius takes kilometres where a ZIP would mean nothing, and each query goes to that country's Indeed site. See [Outside the United States](#outside-the-united-states) for which countries Indeed serves, and read [Locale caveats](https://pvega62.github.io/software/docs/sweepy/locale-caveats) for what to change in a profile abroad.
- **Fills the title list for your field.** `search.sectors` names any of the 23 SOC major groups, and Sweepy searches that field's titles and recognizes its role names. Sector 53 sends seven queries and recognizes 37 roles; the whole catalogue sends 190 and recognizes 1,005.
- **Keeps going when a board fails.** Each engine gets a timeout and a circuit breaker. One failing endpoint can't stall the run or repeat the same request five times.
- **Finds boards without you naming them.** `sweepy --discover-boards` grows the ATS lists from sources that need no hand editing: the Hacker News hiring thread, Ashby's own customers page, every employer the last sweep found, and a urlscan.io tenant scan. No ATS publishes a tenant directory, so this is the closest thing to one. A board that answers 404 or 410 is recorded for seven days and skipped, and a 403, a 429, or a timeout never retires one.
- **Searches board-hosted postings through a search API you own.** `Sweepy's Toolbox → Set up API search` stores a Brave, Tavily, or SearXNG key in your operating system's secret store — never in the profile, never in a file. Sweepy then asks those engines for postings on board hosts, paces the queries by a cadence you choose, and caches answers for 24 hours. Without a key the layer does nothing, and it costs nothing.
- **Pays you in the currency you think in.** A Canadian sweep reads CAD from Job Bank and USD from LinkedIn; the card shows both, and the converted figure names the exchange rate's date. Conversion never changes the posting's own figure and never drops a posting: a price in another currency is always kept.
- **Adds more engines on demand.** Install HireHunt, openroles, or jobdrop from the wizard without leaving the terminal. Every engine it offers is free.
- **Scores every posting against your resume.** Reads the text of your PDF or Word resume and measures how much of it matches the posting.
- **Filters out expired links.** Checks each URL and removes the postings that no longer exist.
- **Checks for duplicate postings across boards.** Matches normalized job title, company, and location, even when boards use different URLs. Pass `--no-dedupe` to keep every board's listing for one run.
- **Skips postings you already saw.** A daily sweep reports new roles instead of yesterday's list. Sweepy suppresses reported postings for a four-day window. Pass `--include-seen` to bring them back for one run.
- **Routes you to the right resume.** Sends each job to the resume track you wrote for that role, then labels the card with a color badge.
- **Makes your portfolio part of every decision.** Point Sweepy at an online portfolio or a local PDF, Word, Markdown, text, or HTML file. Every card lists that portfolio's pieces. When you apply for more than one kind of role, keep one portfolio per resume track.
- **Builds a report you can use.** Produces a card-per-page PDF with clickable links, plus CSV and JSON files for your own tracking.
- **Turns the CSV into an application tracker.** The CSV ends with `date_applied`, `status`, `interview_stage`, `offer_amount`, `offer_date`, `follow_up_date`, `contact`, and `notes`. Fill them in through Excel, Google Sheets, or Notion. Sweepy copies your entries into later sweeps of the same profile. The PDF gives you one ranked reading list with apply links on each card. The spreadsheet keeps roles past the PDF card limit and records what you did about each one. Turn the columns off with `export.tracking: false`.

## Quick start

You need **Python 3.10 or newer**. On Python 3.13, some packages build from source. You may need the Microsoft C++ Build Tools first. See [Installing Sweepy](https://pvega62.github.io/software/docs/sweepy/installation).

```bash
git clone https://github.com/pvega62/sweepy.git
cd sweepy
pip install -e .
sweepy
```

`pip install -e .` installs every core dependency and registers the `sweepy` command in your Python Scripts folder. Reopen your terminal once so your shell picks up that folder from PATH. Run `sweepy` to start the wizard, or add a command option such as `sweepy --run`. You can also run the script directly with `python swee.py`.

### Check changes before pushing

Install the test tools once:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
```

Enable the pre-push hook for this checkout:

```bash
git config core.hooksPath .githooks
```

On macOS or Linux, also run `chmod +x .githooks/pre-push`.

Before each push, the hook:

- Runs Ruff.
- Runs the full test suite with coverage.
- Stops the push if either check fails.

The hook uses the first interpreter that actually runs, trying `python`, `python3`, then `py -3`. That fallback matters on Windows, where the Microsoft Store alias can shadow `python` with a stub that exits 9009 before Ruff starts.

GitHub Actions also checks Python 3.10, 3.11, and 3.12 on Ubuntu.

That one command gives you the four built-in engines. The wizard offers the three optional engines when you need them, and you never install a second requirements file by hand.

To pull every compatible engine up front instead, add one flag to the same command:

```bash
pip install -e ".[all-engines]"
```

That adds HireHunt and openroles in one resolution. `jobdrop` stays out because its metadata can't resolve next to JobSpy. Install it with `sweepy --install-engines jobdrop --allow-engine-conflicts` when you want its 33 boards. The [Job engines](#job-engines) section covers both paths.

A radius outside the United States reads `data/geo/cities.csv`, and the checkout includes it beside `data/geo/countries.json`. GeoNames lists cities of 15,000 people and up, which covers most hiring markets and costs 3.2 MB in the repository. Rebuild it only when you want a newer snapshot:

```bash
python tools/fetch_geo_data.py --all
```

`--all` also writes the American ZIP and city files that a US radius reads. Those two stay out of the checkout. The American path falls back to the country and city tables until they exist.

Running `sweepy` opens the wizard's tile-based launchpad. Use the arrow keys to move between **Start Sweep**, **Build Profile**, **Load Profile**, **Sweep Settings**, **Sweepy's Toolbox**, and **Exit Sweepy**, then press Enter. Tile subtitles state the action in plain words, as in **Run your job search now** or **Open a search you saved**. **Load Profile** lets you choose a saved profile to use for the next sweep. The toolbox contains profile editing, engine management, debug logging, help, recent logs, document conversion, and updates. **Build Profile** collects your name, target job titles, location, and resume path. The wizard saves the profile when you finish. Run `sweepy --setup --profile profiles/your_profile.yaml` to edit a profile directly.

Submenus open with **← Back**, which returns to the menu that opened them. Esc does the same. At a question, Esc reopens the previous answer. Inside a submenu, Esc steps up one level. At the launchpad, Esc exits. Ctrl+C quits from anywhere.

To pull new code when a version releases, run:

```bash
sweepy --update
```

Sweepy checks your Git remote and fast-forwards the checkout. It reinstalls `requirements.txt` and any optional engines you already installed. It refuses to change a checkout with uncommitted changes. Prefer `sweepy --check-update` to check for a new version without changing anything.

Then run your first sweep:

```bash
sweepy --run
```

`--run` sweeps with the last profile you saved. To name a different profile, use `sweepy --profile profiles/your_profile.yaml`.

Turn off duplicate checking for one run without editing a profile setting:

```bash
sweepy --run --no-dedupe
sweepy --profile profiles/your_profile.yaml --no-dedupe
```

By default, Sweepy keeps one posting when different boards list the same normalized title, company, and location. The Model Context Protocol (MCP) `run_sweep` tool accepts `deduplicate=false` for the same per-run override.

Sweepy also hides postings from earlier sweeps. Review them again or start over:

```bash
sweepy --run --include-seen      # report earlier postings too
sweepy --run --reset-history     # forget them, then sweep
sweepy --reset-history           # forget the last profile's history and exit
```

Grow the board lists, or re-check the ones a previous sweep retired:

```bash
sweepy --discover-boards                     # names and indexes, no seed file
sweepy --discover-boards --deep              # add the paced Wayback CDX walk
sweepy --discover-boards --platforms lever --limit 40
sweepy --run --recheck-boards                # ignore the seven-day dead registry
```

A sweep prints stage headers and a closing block by default, and groups the sources that returned nothing into one line instead of one line each. Ask for more or less:

```bash
sweepy --run --verbose-sources   # one line per source, board, and URL
sweepy --run --quiet             # stage headers and the closing block only
```

Set `log.console` in a profile to `verbose` or `quiet` and skip the flag. Delete a stored search credential with `sweepy --forget-search-key`.

Build or update a profile without prompts when you script Sweepy:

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

Sweepy validates the enabled engines before it writes the file. A missing required field fails fast with the reason. In the interactive wizard, leave OpenRoles company slugs blank to skip that engine. OpenRoles only searches named company boards. Non-interactive profiles that enable OpenRoles still need `--openroles-companies`. Non-interactive flags cover `--sources`, `--jobspy-sites`, `--hirehunt-sources`, `--jobdrop-sites`, `--openroles-companies`, `--timeout`, `--cache-ttl`, `--no-cache`, `--history-days`, `--no-history`, and `--job-tracking` / `--no-job-tracking`.

Fill in a profile file when you prefer an editor to prompts and tool calls:

```bash
cp profiles/template_custom.yaml profiles/my_search.yaml
# replace the four REQUIRED values, then run the copy
sweepy --profile profiles/my_search.yaml
```

The template documents every setting with its default. Sweepy prints your name, titles, and location before discovery starts. A typo shows up on the first output line.

Convert a resume or notes file to PDF without opening the wizard:

```bash
sweepy --convert path/to/resume.docx
```

`--convert` accepts `.docx`, `.doc`, `.txt`, `.md`, and `.pdf` files. It writes the PDF beside the original file and prints the final path.

A sweep takes 30 to 90 seconds. Sweepy prints its progress as it works:

1. **Loads your profile.**
2. **Discovers openings** across the platforms you turned on.
3. **Validates links** and drops the expired ones.
4. **Scores each role** against your resume.
5. **Writes your report.**

## What you get

Every run writes date-stamped files to the `results/` folder. Earlier reports stay in place. A sweep that runs through MCP adds `mcp` to the filename, as in `paralegal_nyc_mcp_2026-10-27-223115.pdf`. The stamp follows your machine's clock. Set `export.timezone` to name files in another zone.

- **A PDF report.** One card per role, sorted by match score, with pay, benefits, and a link to apply.
- **A CSV file.** Every card field, the whole posting body, and eight job-tracking columns that Sweepy copies into later sweeps. Open it in Excel, Google Sheets, or Notion. Set `export.description_chars` to a positive number when you want smaller files. A cut body ends with a note that counts the omitted characters.
- **A JSON file.** The same data in a format other tools can read.

Open the [sample PDF](docs/sample_report.pdf), or view [page 1 as an image](docs/sample_report.png).

## Job engines

Sweepy includes four engines and can download three more. The `ats` engine reads applicant tracking systems (ATS) directly. Every engine runs behind the same adapter. Profiles look the same no matter which one found the posting.

| Engine | Availability | What it scrapes | Proxies | User-Agent | Descriptions |
|---|---|---|---|---|---|
| `jobspy` | Built in | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, Bayt, Naukri, BDJobs | Yes | Yes | Toggle |
| `ats` | Built in | Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Recruitee, Personio, Rippling, BuiltinNYC, Computrabajo, Locale boards | No | No | Always |
| `free_api` | Built in | Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas, Working Nomads | No | No | Always |
| `keyed_api` | Built in, free key | Adzuna, Jooble, USAJobs, Findwork | No | No | Always |
| `hirehunt` | Download | LinkedIn, Indeed, Naukri, Shine, Internshala, Unstop, and six company boards (Google Careers, Amazon, Meta, Apple, Netflix, Microsoft) | No | No | Always |
| `openroles` | Download | Greenhouse, Lever, Ashby, Workday boards you name | No | No | Always |
| `jobdrop` | Download | 33 boards including Google, Wellfound, Workday, iCIMS, Dice, USAJobs | Yes | Yes | Toggle |

These rows name what each engine asks for. What answers depends on the network you run from. LinkedIn returns postings without an account. Indeed and Glassdoor put a bot check in front of automated requests, and ZipRecruiter answers `403` to every job search. A typical sweep collects from LinkedIn, Google Jobs, and the ATS boards, while those three return nothing. Sweepy logs each source that returns nothing instead of folding it into the total, and the PDF repeats the gaps next to the counts. The sections below name what that costs and how the `ats` route covers it.

`jobdrop` reports a metadata conflict with JobSpy: it pins `curl-cffi<0.8`, while JobSpy requires `curl_cffi>=0.16.2`. The pin is stale. `jobdrop` runs fine on the newer library, which still includes every impersonation profile it uses (`safari17_2_ios`, `chrome120`, `chrome124`).

A plain `pip install` of both still fails. `--install-engines all` leaves `jobdrop` out. Add `--allow-engine-conflicts` to install it the supported way. Sweepy installs `jobdrop` with `--no-deps`, then resolves its other requirements, so `curl_cffi` stays at JobSpy's version and both engines run.

```bash
sweepy --install-engines all
sweepy --install-engines openroles
sweepy --install-engines jobdrop --allow-engine-conflicts
```

`pip check` still reports `jobdrop`'s stale upper bound after that install. The warning describes the metadata, not the running code.

Or open the wizard and choose **Sweepy's Toolbox** then **Download job engines**. That screen lists each engine's boards and install state. It asks before it runs `pip`. Pick a missing engine while building a profile and the wizard offers the same download. Sweepy never runs an install without your confirmation.

### Free public feeds

`free_api` reads six endpoints that answer with public JSON: Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas, and Working Nomads. No key, no account, no browser. One request per feed per sweep. Jobicy takes the search title as a `tag`. The other five publish a fixed recent window.

The engine starts off. Measured 2026-12-01, one fresh sweep per feed: **542 postings read, zero matched** any of the fourteen technical-writer titles or the seven warehouse titles these profiles search. The same sweep returned **170 matches** for remote engineering, design, and marketing titles, each with a full body. Turn it on when your titles fit those families:

```yaml
sources:
  free_api:
    enabled: true
    providers: [jobicy, remoteok, working_nomads]
```

Two limits come from the publishers, not from Sweepy. Remotive publishes sixteen jobs in total and ignores its `search` parameter. Every term returns the same window. Arbeitnow answers a paged burst with `429`, and Sweepy reads one page of 300.

### Keyed aggregators

`keyed_api` reads four aggregators that issue a free key: Adzuna, Jooble, USAJobs, and Findwork. Adzuna indexes postings across nineteen countries with salary ranges. Jooble syndicates thousands of employer boards. USAJobs holds every federal opening, which no other engine reads. Findwork indexes remote roles.

The key lives in an environment variable, never in a profile. A profile names the service. The sweep reads the variable. Set it once for the session:

```bash
export JOOBLE_API_KEY=your-key          # PowerShell: $env:JOOBLE_API_KEY = "your-key"
sweepy --check-keys
```

| Service | Environment variables | Free key |
|---|---|---|
| Adzuna | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | https://developer.adzuna.com/ |
| Jooble | `JOOBLE_API_KEY` | https://jooble.org/api/about |
| USAJobs | `USAJOBS_API_KEY`, `USAJOBS_EMAIL` | https://developer.usajobs.gov/apirequest/ |
| Findwork | `FINDWORK_API_TOKEN` | https://findwork.dev/developers/ |

USAJobs emails the key, and its endpoint wants the address you asked with as `USAJOBS_EMAIL` beside `USAJOBS_API_KEY`. A missing or mismatched pair answers `401`.

`sweepy --check-keys` prints one line per service: either `ready (ADZUNA_APP_ID, ADZUNA_APP_KEY)` or the variable it still needs with the signup link. It never prints a key value.

`sweepy --check-keys --live` goes one step further. It asks each ready service for three real rows and prints what came back: `USAJobs: key accepted, 3 rows for 'administrative'`, `USAJobs: key rejected`, or `USAJobs: call limit reached (429)`. A key that sits in the environment isn't a key the service accepts, and a rejection otherwise surfaces mid-sweep as a coverage gap.

Name the services in a profile and set `enabled`:

```yaml
sources:
  keyed_api:
    enabled: true
    providers: [adzuna, usajobs]
```

A profile that names a service whose variable is unset stops before the first request and prints the variable and the signup page. One key that the service rejects, or a daily call limit reached, records a coverage gap and the sweep continues with the other services. The engine starts off: with no keys set, a default sweep sends it no requests at all.

### ATS seed lists

Nine native readers have optional employer lists under `data/sources/`: Greenhouse, Ashby, Lever, Workable, SmartRecruiters, Workday, Personio, Recruitee, and Rippling. New profiles leave these lists off. Name employer boards directly or set `sources.seed_lists.enabled: true` to add the curated lists:

Built In NYC uses category paths instead of employer names. Set `sources.builtinnyc.categories` to choose paths directly; an empty list reads `data/sources/builtin_categories.txt` only when seed lists are enabled.

```yaml
sources:
  seed_lists:
    enabled: true
  greenhouse:
    boards: [] # empty uses the curated list only when seed lists are enabled
```

Named board ids work even when seed lists stay off. A profile that opts in needs no API key for these readers:

```text
monzo       # 61 postings, UK, GB
cultureamp  # 7 of 25 postings in Australia, AU
deliveroo   # 197 postings, UK/FR/IE, ALL
```

A line ends with the country it serves, or `ALL` when the employer hires through one board in several countries. A profile reads the lines tagged for its own country plus the `ALL` lines. A Sydney sweep spends no request on a Berlin board. An untagged line reads as American for Workday, and reads as open to every profile for Greenhouse, Ashby, Lever, Workable, and SmartRecruiters. A SmartRecruiters line may also carry a `sect:` tag naming the sectors the employer hires for, and a profile that selected sectors reads only the lines that serve them.

The seed lists grow from harvested candidates, and each line keeps the posting count that proved it. `engine_catalog` reports the seed count each reader keeps for a profile's country.

No ATS publishes a directory of its tenants, so a board slug has to come from somewhere. `sweepy --discover-boards` finds boards without asking the user who is hiring. It collects employer names from three places that need no hand editing:

- **Ashby's own customers page** — Ashby names the companies it serves in the page's embedded JSON. Measured 2026-12-08: 161 names, 89 of them live boards.
- **The Hacker News "Who is hiring" thread** — hundreds of employers a month.
- **The newest result file** — every employer the last sweep already found advertising your titles.

A urlscan.io scan adds tenants those names never mention, and `--discover-boards --deep` adds a paced walk of the Internet Archive's index, which names tenants directly. Both are optional because each costs minutes of requests. [Board discovery](https://pvega62.github.io/software/docs/sweepy/reference/cli-reference) lists every flag.

It probes each ATS and writes only the slugs whose board answers with a live posting:

```text
sweepy --discover-boards
  * Employer names: 30 from Hacker News, 60 from the Ashby customer page, 20 from the last sweep
  * Probing 110 employers against greenhouse, ashby, lever, workable
  * New boards: ashby +45
```

Run it whenever a sweep returns thin. It never removes a board, and a guessed slug reaches a seed file only after the endpoint returns a posting count.

### Workday boards

The `ats` engine reads Workday through the JSON the public careers page fetches: `POST /wday/cxs/{tenant}/{site}/jobs` lists twenty postings a page, and the detail path returns the posting body as JSON. No key, no browser, no page scraping. `data/sources/workday_boards.txt` holds the verified seeds, one line per employer, each written only after the board answered with a posting count:

```text
nvidia.wd5/NVIDIAExternalCareerSite   # 2000 postings, tech, NVIDIA
```

`limit` caps at twenty, so one board costs one request per page. The reported `total` is only reliable on the first page, which is why paging stops on an empty batch. Set `pages` to trade requests for coverage, and `max_details` to bound how many posting bodies arrive with the list:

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

A board bigger than `pages` × 20 answers with its newest postings, which are the roles that opened this week rather than the role someone can do. Sweepy asks such a board for each title instead: `searchText` is Workday's own server-side search, and one request per title reaches a posting hundreds of rows down the list. Titles are still matched in memory because that search is fuzzy. A board that fits inside the page budget is read page by page as before. A small employer costs no extra request. `search: false` restores page-only reading, and `max_searches` caps the titles asked per board:

```yaml
sources:
  workday:
    search: true
    max_searches: 6
```

With no `boards` listed, Sweepy reads the seed file only when `sources.seed_lists.enabled` is true. It reads the biggest board first and caps the list at `max_boards`.

Each seed ends with the country it serves, or `ALL` when the employer hires through one board in several countries. A London profile keeps the British seeds and the global ones. A Berlin profile keeps the German seeds and the global ones. Five global boards are live today: Maersk, Salesforce, Cisco, Intel, and PPG, each verified with postings from more than one country. Two Canadian boards, Aviva Canada and BMO, complete the set. Before this, `load_workday_boards` answered a non-US profile with nothing, so the deepest keyless source was empty abroad.

```text
maersk.wd3/maersk_Careers   # 1208 postings, logistics, Maersk, ALL
aviva.wd1/External   # 132 postings, insurance, Aviva Canada, CA
```

A large board lists two thousand postings and answers twenty at a time. Sweepy reads the board's own state facet on the first request and filters the pages to the state your profile names, so those twenty are jobs you can reach instead of headquarters roles elsewhere. `states:` overrides the derivation when a profile covers more than one state:

```yaml
sources:
  workday:
    states: ["New York", "New Jersey"]
```

Workday doesn't always publish a city. Some employers write a site name instead, such as `NYP/Queens Medical Group`. Sweepy marks that posting's location as unknown and lets the profile's `unknown_location` rule decide, rather than reading the site name as a city in another state and dropping the job.

Add one board with `python tools/probe_workday.py "Employer Name"`, which probes the public endpoint and writes a line only when the board answers.

The seed list is renewable, not hand-maintained. `data/sources/workday_candidates.txt` holds 286 employers across 18 sectors with a sector tag: 64 public-sector candidates, since public universities and public health systems are the part of government that runs Workday, plus 16 law firms and 11 staffing agencies. Candidate rows can include an exact Workday site name when common-name probing misses the board. The batch probe verifies each one:

```bash
python tools/probe_workday_seeds.py                 # hunt the candidates not yet seeded
python tools/probe_workday_seeds.py --merge         # write the boards that answered
python tools/probe_workday_seeds.py --refresh       # re-count the seeded boards
python tools/probe_workday_seeds.py --refresh --prune --merge   # drop boards that stopped answering
```

Roughly one guess in ten answers. That's the cost of guessing tenant slugs, and it's why no line reaches the seed file without a verified posting count. `--refresh` re-reads every seeded board because a count moves as an employer hires, and a tenant that changes host stops answering.

### Who a posting is for

`include_remote: true` answers whether a job may sit far from the office, not whether it sits on another continent. A posting that names a country other than the profile's own never matches, whatever its workplace, so a New York profile stops receiving `Toronto, Canada (Remote)` and `Remote - EMEA`. The country comes from `search.country` when the profile sets it, as a code (`US`, `GB`) or a name (`United Kingdom` reaches `GB`). Otherwise it comes from the states the area names, and a US state means US. A posting that names only a well-known foreign city, such as `Remote, Hamburg, Berlin, München`, counts as that city's country, unless the same string names a US state: `Berlin, CT` and `Toronto, OH` stay American. A place the parser can't put in any country leaves the gate off, because dropping postings it can't classify would cost a real job.

### Disk footprint

Measured on Windows with Python 3.13:

| Install | Packages on disk | Notes |
|---|---|---|
| Core (`requirements.txt`) | 283 MB | 53 packages, including pandas, pymupdf, and the MCP SDK |
| `hirehunt` | +13 MB | Adds rich and markdown-it-py |
| `openroles` | +0.3 MB | Python standard library only |
| `jobdrop` | +406 MB | Led by scipy (134 MB), playwright (113 MB), tls-client (93 MB), and selenium (34 MB) |

A full install of the compatible engines takes about **310 MB**. Adding `jobdrop` brings the total to about **716 MB** before it downloads a browser.

Browser binaries live outside the Python environment and arrive on first use:

- Playwright's Chromium build is about **710 MB** (Chromium plus its headless shell).
- A full Playwright set, including Firefox and WebKit, runs about **1.2 GB**.
- Camoufox, which `jobdrop` uses for its stealth path, downloads a patched Firefox on first launch.

Sweepy runs every built-in engine without a browser. The core install needs none of that space.

List engines and their install state at any time:

```bash
sweepy --list-engines
```

`openroles` reads boards you name and requires company slugs. It reads Workday as well as the native platforms, and needs no key.

Sweepy bundles no paid engine. Apify was removed: its only actor read LinkedIn, which JobSpy already reads with no key and no account.

Installing an engine doesn't switch it on. Add it to a profile in one of three ways:

1. **Wizard.** Run `sweepy`, choose **Sweepy's Toolbox**, then **Manage job engines**, then **Choose engines and settings**. Installed engines show an `[installed]` tag. Tick one and the wizard prompts for its settings.
2. **Profile edit.** Load the profile, then pick **Manage job engines** from the review screen.
3. **Command line.** Name the engine in `--sources` and supply its settings:

```bash
sweepy --setup --non-interactive --profile profiles/your_profile.yaml \
  --sources jobspy,ats,jobdrop --jobdrop-sites linkedin,indeed,wellfound
```

Each route validates the engine's settings before it writes the file. A missing value, such as `openroles` company slugs, fails with the reason instead of saving a broken profile.

### Choosing boards

The profile wizard's platform step lists every board Sweepy can search, grouped under the engine that reads it, plus the national boards that serve the location you just typed. All 79 boards (and the country's national boards) appear in one place instead of only the original 14.

| Group | Boards | Tag |
|---|---|---|
| `jobspy` (8) | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, Bayt, Naukri, BDJobs | `built in` |
| `ats` (12) | Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Personio, Recruitee, Rippling, BuiltinNYC, Computrabajo, Locale boards | `built in` |
| `free_api` (6) | Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas, Working Nomads | `built in`, and off until a profile names its feeds |
| `keyed_api` (4) | Adzuna, Jooble, USAJobs, Findwork | `built in`, and off until a key is in the environment |
| `hirehunt` (12) | LinkedIn, Indeed, Naukri, Shine, Internshala, Unstop, Google Careers, Amazon, Meta, Apple, Netflix, Microsoft | `needs download` until installed |
| `openroles` (4) | Greenhouse, Lever, Ashby, Workday | `needs download`, and needs company slugs |
| `jobdrop` (33) | Google, Wellfound, Workday, iCIMS, Dice, USAJobs, Handshake, and more | `needs download`, and conflicts with JobSpy |

Each row shows its engine and install state, such as `Indeed  [jobspy · built in]` or `Wellfound  [jobdrop · needs download]`. National boards appear in their own `locale_boards` group for the location's country (for example `Reed  [national · GB]` in London or `MyCareersFuture  [national · SG]` in Singapore); new profiles select the boards available for their search country. You see the tag before you commit to the choice. Tick a board from an engine with no local install and the wizard prints the command that installs it. An installed engine shows `installed` instead. Reopening a saved profile shows its current boards already ticked. Sweepy keeps a board from an uninstalled engine in the profile, and the sweep skips that engine with a warning until the install finishes.

Inside **Sweepy's Toolbox > Manage job engines > Choose engines and settings**, selecting `ats` opens the ATS-reader checklist, national-board settings, and an opt-in for curated employer lists. Named employer board ids continue to work when that opt-in stays off. Selecting `free_api` opens the public-feed checklist.

### Engine settings

```yaml
sources:
  enabled: [jobspy, ats, openroles]
  seed_lists:
    enabled: false
  routing:
    enabled: true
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
    fetch_descriptions: false
  jobdrop:
    sites: [linkedin, indeed, google, glassdoor]
    headless: true
    fetch_descriptions: false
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
  parallel_engines: true
  engine_stagger_seconds: 3
  circuit_breaker:
    failure_threshold: 5
    cooldown_seconds: 30
```

Older profiles keep working. The board booleans under `sources.jobspy` still turn individual JobSpy boards on and off. When a profile omits `sources.enabled`, Sweepy runs JobSpy and enables national boards that serve the search country. Employer ATS readers need named board ids or the explicit `sources.seed_lists.enabled: true` option.

- **Parallel backfill replaces per-posting JobSpy fetches.** When `search.backfill` is enabled (the default), Sweepy skips per-posting description fetches in JobSpy, runs initial scoring once from cached résumé signals, fetches missing bodies in parallel for the top roles, and re-scores only the cards that gained a body.
- **Board routing prevents duplicate queries.** Set `sources.routing.enabled: true` (default on new MCP profiles) to assign each shared board between `jobspy` and `jobdrop` using learned row-per-title yields (`data/sources/routing_yields.json`). When an owner returns nothing or hits HTTP `429`, the sibling tops up that board (capped at 30 s per title) unless it already hit `429` in the same sweep.
- **LinkedIn gets a second between titles.** JobSpy sends one request per title, and back-to-back requests trip LinkedIn's limiter. `sources.jobspy.request_delay_seconds` defaults to 1, and a `429` retries only the refused board after the `Retry-After` delay (or `rate_limit_backoff_seconds`, default 8 s). Set `rate_limit_retries: 0` to turn the retry off.
- **Greenhouse reads listings first.** `sources.greenhouse.boards` names the boards you want, and `sources.greenhouse.discovery: broad` adds the 619-slug list in `data/sources/greenhouse_slugs_broad.txt`. Sweepy requests listings without `content=true`, fetches individual posting bodies only for matching titles, and skips slugs recorded as 404/410 in `data/sources/greenhouse_dead.txt` for seven days.
- **Proxies stay opt-in per engine.** The wizard reads them from a file or accepts one inline, hides the password while you type, and never prints the contents. `hirehunt` doesn't offer a proxy option, so Sweepy logs a warning when a profile configures one.
- **The cache starts on.** A repeated query with the same engines and settings returns the previous results for an hour. Clear it with `cache.enabled: false`, or shorten `ttl_seconds`.
- **Timeouts stop at the boundary.** Python can't stop a thread that already blocks inside a library call. Sweepy stops waiting and moves on, and each library applies its own HTTP timeouts underneath.
- **The circuit breaker skips a failing engine.** After five consecutive failures, Sweepy stops calling that engine for 30 seconds and reports it in `skipped_sources`.

### Runtime at national scale

Board readers cost one request per employer whatever you search, so they carry the breadth. The query engines cost one request per title per location, so they get one metro:

```yaml
search:
  locations: ["New York, NY", "Newark, NJ", "Elizabeth, NJ"]
  primary_location: "New York, NY"   # optional; defaults to `location`, then the first city
  max_queries: 12
  max_query_pairs: 12                # titles x locations; 0 disables the cap
report:
  max_postings: 300                  # PDF ceiling; 0 = no ceiling
```

- **One metro goes to Indeed, LinkedIn, and the like.** `primary_location` picks it, then `search.location`, then the first entry in `search.locations`, then the ZIP. The area filter still covers every city you named.
- **A ZIP and radius override a lone city.** `zip` with `radius_miles` expands to every city inside the circle, and a `location` beside it joins the list. A profile that named `New York, NY` with 25 miles of `11101` used to filter on the city alone, which dropped Brooklyn, Queens, and Jersey City; it now keeps 147 of 325 postings instead of 77.
- **`max_query_pairs` bounds the multiplication.** Titles × locations stays at or under the cap. A profile that names three metros sends four titles per metro instead of twelve each.
- **The PDF prints the top cards and the CSV keeps every row.** `report.max_postings` (default 300) bounds the set the PDF draws from, and `report.max_cards` (default 24) sets how many cards it prints. The CSV and JSON carry every row.
- **The cache sweeps itself.** Each run deletes rows past `cache.ttl_seconds` and keeps at most 2,000, so a national profile can't grow the file without bound.

### Paid in the currency you think in

A card shows the posting's own figure, and beside it the same figure in your currency:

```yaml
report:
  currency_conversion:
    enabled: true      # default
    target: ""         # blank follows the profile's country; or write "USD", "CAD", "EUR"
```

- **Conversion is presentational.** `min_amount`, `max_amount`, and `currency` stay exactly as the posting printed them. The converted figure lands in `converted_currency`, `converted_min_amount`, `converted_max_amount`, `fx_rate`, `fx_as_of`, and `converted_comp`, and the card prints it as `≈ 70K - 81K USD @ 2026-12-08`.
- **It never drops a posting.** `min_salary` still compares only figures in the profile's own currency, because a stale rate would hide real jobs.
- **Rates come from the ECB reference feed** through `api.frankfurter.app`: no key, no account. Answers cache for a day, and `data/fx/rates.json` is a committed snapshot so an offline run still renders. A pair with no rate keeps its original figure instead of showing an invented one.

### Searching board hosts with your own API key

Some postings live on a board host that no ATS directory lists. Sweepy can ask a search engine for them:

```yaml
site_search:
  enabled: true        # default; with no stored key the layer does nothing
  provider: brave      # brave, tavily, or searxng
  cadence: weekly      # every_sweep, weekly, or custom
  rotate_days: 7       # used only when cadence is custom
  queries_per_sweep: 0 # 0 means one full pass for the chosen cadence
  cache_hours: 24
```

Run `Sweepy's Toolbox → Set up API search` to pick a provider, paste the key into a hidden prompt, and let Sweepy spend one live query validating it before storing anything. The key goes to your operating system's secret store — DPAPI on Windows, Keychain on macOS, Secret Service on Linux — and there is no plaintext fallback. The profile records only the provider and the cadence. `sweepy --forget-search-key` deletes it, and `SWEEPY_BRAVE_KEY`, `SWEEPY_TAVILY_KEY`, or `SWEEPY_SEARXNG_URL` in the environment take precedence over the store.

A SearXNG instance needs no key, so its base URL is the only credential and it stays in the profile as `site_search.base_url`. Sweepy calls whichever provider the profile names, and a sweep, the MCP `site_search` tool, and `engine_catalog` all read the same answer.

Cost is the reason the cadence exists. Brave gives $20 of credit a month, Tavily 1,000 credits without a card, and a SearXNG instance you host answers for free. `weekly` rotates one board host per sweep, so a daily profile pays for a fraction of the queries a full pass costs.


### Outside the United States

Sweepy reads a place name from a bundled gazetteer of 34,255 cities across 244 countries, plus a country table of 252 entries with their subdivisions, so a profile written in London behaves like one written in New York:

```yaml
name: "London Sales"
search:
  titles: ["Account Executive", "Sales Manager"]
  location: "London, UK"       # or "London, ENG, GB"
  radius_km: 40                # kilometres; a US profile uses radius_miles
  country: GB                  # optional: derived from the place otherwise
```

- **A radius works without a ZIP.** `radius_km` around a named city expands to every city inside the circle. `radius_unit` overrides the default, which is miles for a US profile and kilometres for every other country. The expansion reads `data/geo/cities.csv`, which takes 3.2 MB in the checkout. Run `python tools/fetch_geo_data.py --all` to refresh it.
- **Ambiguous names take evidence, not a guess.** `Berlin, CT`, `Hamburg, PA`, and `Toronto, OH` stay American. `Berlin, Germany` and `Toronto, Canada` resolve abroad. A name that could belong to two countries and carries no other evidence leaves the country gate off. The posting stays instead of vanishing. That blank also leaves the Indeed route unset, which means the sweep asks the American site. Write `London, UK` or set `country: GB` to route it, and the log prints that fix whenever it applies.
- **`min_salary` is in the profile country's currency.** Sweepy bundles no exchange rates. A posting priced in another currency is never dropped for being under the floor, because a stale rate would hide real jobs.
- **Each query goes to that country's Indeed site.** `country: GB` asks indeed.co.uk; the American site isn't asked. Indeed publishes a site for 71 of 252 countries. The rest, including the Dominican Republic, Laos, Mali, and Russia, get LinkedIn and the public remote feeds, and the report names the gap instead of printing an empty sweep.
- **The handoff leaves out the channels that don't exist there.** A London sweep links `uk.indeed.com` and drops ZipRecruiter, GovernmentJobs, Snagajob, and Craigslist, because `www.indeed.com` and `london.craigslist.org` both point at North America. In a country Indeed doesn't serve, the handoff block is empty and the report says why.
- **A Workday seed belongs to one country, or to every country.** A profile reads the seeds tagged with its own country plus the global ones, and says so when a country has none rather than spending requests on Ohio. Thirteen of the 46 verified seeds answer outside the United States today: Maersk, Salesforce, Cisco, Intel, PPG, Mastercard, ASML, Sony, Blackstone, and Bain Capital as global boards, and Aviva Canada, BMO, and CIBC as Canadian boards.
- **Titles follow the language.** A sector carries local titles beside its English canonicals: `sales assistant` and `staff nurse` for Britain, `ejecutivo de ventas` and `enfermero` for Spain and Latin America, plus French, German, Portuguese, and Italian equivalents for sales. Nine locales are available: `en-GB`, `en-CA`, `es`, `fr`, `de`, `pt`, `it`, `sv`, and `nl`. The country in `location` selects them. A London profile asks for `staff nurse` and a Santo Domingo profile asks for `ejecutivo de ventas` with no extra setting. A local title costs a request, so it gets its own allowance: `max_locale_queries` (default 4) caps how many are sent, and the rest still recognize postings. Set `locale` to override the country, or write `title_aliases` to add equivalents the sectors miss. Sweepy searches those too.
- **Seventeen sectors speak British English, and three speak Canadian.** A London warehouse profile now searches `warehouse operative`, `transport manager`, and `distribution centre manager`. A British hospital searches `healthcare assistant` and `carer`. A Toronto clinic searches `registered practical nurse`. Canadian English sits in its own `en-CA` block because it shares most titles with the American list. A sector with no `en-GB` block keeps the canonicals. An American sweep sends exactly the queries it sent before. Swedish and Dutch sit in the four sectors that hire across those markets: computer and mathematical, sales, office and administrative support, and transportation.

#### National boards

Computrabajo covers Latin America because that's the board the region reads. A few other markets publish a national site, so Sweepy reads those too. Each one serves exactly one country, the block starts off, and the country gate decides which board can answer:

```yaml
sources:
  locale_boards:
    enabled: true          # off by default; turning it on reads only your country's board
    sites: ["ba"]          # optional; empty means every board that serves your country
    max_searches: 6        # titles asked of the board per sweep
    max_details: 8         # posting pages read per sweep, across every title
```

| Board | Country | Access | What it returns |
|---|---|---|---|
| `mcf` MyCareersFuture | Singapore | Open, no key | Salary is mandatory by law. A pay range arrives structured, with the district and posting date |
| `ba` Arbeitsagentur Jobsuche | Germany | The client key the agency's own web app sends | The vacancies German employers report to the agency, with the posting body from the detail endpoint |
| `mjm:ng` MyJobMag | Nigeria | Open, no key | Twenty cards a page, and each posting page publishes a schema.org `JobPosting` with the city, the state, and the date |
| `mjm:ke` MyJobMag | Kenya | Open, no key | The same reader. The Kenyan pages publish no schema block. The city comes from the page's own key-info line |
| `mjm:za` MyJobMag | South Africa | Open, no key | The same reader again, in rand |
| `cj` CareerJunction | South Africa | Open, no key | Twenty-five cards a page, each printing the rand range, the city, and the posted date |
| `tnj` Tanitjobs | Tunisia | Open, no key | French-language cards naming the employer and the city |
| `jobtech` Arbetsformedlingen | Sweden | Open, no key | The agency's public search API: town, occupation, pay type, and the posting body as structured fields |
| `reed` Reed | Britain | Open, no key | Twenty-seven cards a page, each printing the pay range, the town, and the poster |
| `jobbank` Job Bank Canada | Canada | Open, no key | The federal board, twenty-five cards a page with the pay and the town |
| `talentca` Talent.com Canada | Canada | Open, no key | Twenty cards a page; the pay range sits in the card's own icon label |
| `eluta` Eluta | Canada | Open, no key | Twenty cards a page, each printing the employer, the town, and the pay range. The board prints an hourly rate with `/hr` and an annual figure with no suffix, so the reader reads the magnitude as the unit |
| `alberta` Alberta Job Postings | Alberta | Open, no key | The provincial government board, fifty rows a page. Alberta-only: a Toronto profile does not read it. The board prints no employer because the province is the employer |
| `bandana` Bandana | United States | Open, no key | A local-first index. Its search needs a city centre and a bounding box, and its rows carry no title, so the reader reads up to twelve posting pages per query. A city it cannot place returns nothing rather than US results from anywhere |
| `elempleo` Elempleo | Colombia | Open, no key | Twenty cards a page with the employer and a relative posted date |
| `empregos` Empregos.com.br | Brazil | Open, no key | Twenty cards a page with the employer on each |
| `bayt` Bayt | United Arab Emirates | Open, no key | Thirty cards a page, each printing the city, the country, and the pay range |
| `jbm:gh` Jobberman | Ghana | Open, no key | Twenty cards a page; the badge row carries the town, the employment type, and the pay |
| `jbm:ng` Jobberman | Nigeria | Open, no key | The same reader on the Nigerian host, in naira |
| `jwk` Jobweb Kenya | Kenya | Open, no key | Twenty-four cards a page with the town and the date |
| `jobswa` Jobs WA | Western Australia | Open, no key | The state government board, and only for WA. Two requests: the page includes five hidden fields, and the results arrive as a Turbo Stream |
| `ethical` Ethical Jobs | Australia | Open, no key | Thirty cards a page, each printing the region, the suburb, and the employer. The national nonprofit board, and the only readable board that covers Sydney and Melbourne |
| `qldjob` SmartJobs Queensland | Queensland | Open, no key | The state government board, searched through `in_position`. Public-sector titles only: one sales posting in the whole state |
| `nzgovt` NZ Government Jobs | New Zealand | Open, no key | The public-sector table, with the employer, the town, the posted date, the closing date, and the pay band in NZD when the posting prints one. `robots.txt` allows the search path |

Africa needed its own line in that table because the continent has four Indeed sites for fifty-eight countries. Measured on 2026-12-01, a Lagos sweep found 28 postings in Lagos where the country board had returned nothing, and a Nairobi sweep found 13 in Nairobi where the country had no board at all. Both CSVs carried `MyJobMag` on every row.

Twenty-four boards cover six continents. Twenty-three of them answered with postings on 2026-12-01 and 2026-12-02; `eluta`, `alberta`, and `bandana` answered on 2026-12-08:

| Continent | Boards |
|---|---|
| North America | `jobbank`, `talentca`, `eluta`, `alberta`, `bandana` |
| South America | `elempleo`, `empregos`, plus Computrabajo's eighteen countries |
| Europe | `ba`, `jobtech`, `reed` |
| Asia | `mcf`, `bayt` |
| Africa | `mjm` (three hosts), `cj`, `tnj`, `jbm:gh`, `jbm:ng`, `jwk` |
| Oceania | `jobswa`, `ethical`, `qldjob`, `nzgovt` |

A board answers in its own vocabulary, and Sweepy adapts where the board's index is unusual. Jobs WA matches one word at a time: measured on 2026-12-01, `sales associate` returned five cards, all of them magistrates and assistants, and kept none, while `sales` returned twelve and kept two. That board now declares `head_word: true`. The sweep asks it for the word that leads each title and collapses duplicate heads into one request. It also names its own words for the role (`retail`, `shop`, `store`, `customer service`), so a `Shop Supervisor` counts as sales work. A profile that sets `sources.locale_boards.queries` overrides both and sends exactly what it wrote.

A board may also declare how long it needs. Bayt's search page is 237 KB and takes 22 seconds from this network, so the shared 20-second default expired before the first row arrived; Bayt now declares 45 seconds, and a Dubai sweep finds 27 postings where it previously found none. MyCareersFuture is the same shape of problem: one answer is 135 to 253 KB of JSON and takes 8 to 13 seconds, so the 20-second default sat one slow minute away from a read timeout, and two of those stopped the board for a whole Singapore sweep. It declares 45 seconds too. A board that answers with a bot check instead of a page raises a named error rather than reporting an empty market.

A board that covers part of a country declares its `regions`. `jobswa` declares `WA` and `qldjob` declares `QLD`, so a Sydney or Melbourne profile skips both and reads nothing from them; before the gate, a Sydney report carried three Perth postings. The national board, `ethical`, declares no region and answers every Australian profile.

Australia was the hardest market to cover, and the reason is supply rather than parsing. Measured on 2026-12-01 with the declared agent: SEEK, Indeed's web page, Adzuna's web page, CareerOne, I Work for NSW, and Jobs TAS answer 403. Jora, Workforce Australia, and Career VIC disallow their search paths in robots.txt. APS Jobs answers 404. Careerjet answers 200 with no posting in the page. What does answer: Indeed through JobSpy, Adzuna's official API under a free key, Jobs WA for the Western Australian public sector, SmartJobs Queensland for the Queensland public sector, and Ethical Jobs, the national nonprofit board.

Measured after both readers landed, one `sales associate` / `sales assistant` search per city:

| City | Postings from the boards | Inside the city | Before |
|---|---|---|---|
| Sydney | 13 from Ethical Jobs | 9 | 0 |
| Melbourne | 13 from Ethical Jobs | 3 | 0 |
| Brisbane | 13 from Ethical Jobs | 1 | 0 |
| Perth | 13 from Ethical Jobs, 3 from Jobs WA | 2 | 3 |

Ethical Jobs is where Australia's sales work actually sits on a readable board: charity retail. The Sydney rows are `Shop Assistant` postings from St Vincent de Paul across Brookvale, Surry Hills, Greystanes, Mosman, and North Parramatta, plus `Store Manager` at Caringbah and Glebe, `Inside Sales Representative` at Rydalmere, and a `Customer Service Sales Specialist` role in Parramatta. The site's index demands every word of a query: `sales associate` answered zero tiles while `sales` answered thirty. The board therefore declares `head_word: true`, and its alias list is what lets a `Shop Assistant` count as sales work.

That leaves two honest limits. Private retail hiring still happens on SEEK and Indeed, and Sweepy reads it only through Indeed, or through Adzuna once a free key is set. And SmartJobs Queensland is a public-sector board: its entire state supply of sales titles is one posting. A Queensland sales profile gains its rows from Ethical Jobs, not from the government board.

The log names the board a market has even while the block stays off: `Locale board MyCareersFuture serves SG; set sources.locale_boards.enabled: true to read it.` A country with no board yet says so once and moves on.

Sixty boards were measured on 2026-12-01, ten per continent. Most were left out, because a refusal is an answer:

| Board | Country | What answered |
|---|---|---|
| SEEK, CareerOne | Australia, New Zealand | `403` to a declared agent. A bot wall, not a robots rule |
| I Work for NSW, OCC Mundial, Catho, Pracuj.pl, CV-Library, TopCV, Monster, Snagajob, CareerBuilder | Australia, Mexico, Brazil, Poland, Britain, Vietnam, United States | `403` |
| JobStreet, JobsDB | Philippines, Malaysia, Thailand, Indonesia, Hong Kong | `403` or `404`. SEEK owns the platform |
| Dice, USAJOBS, HelloWork, GaijinPot | United States, France, Japan | `robots.txt` disallows the search path |
| Totaljobs, IrishJobs, Eluta | Britain, Ireland, Canada | A read timeout or a TLS reset |
| Jobindex | Denmark | The list renders in the browser; the HTML carries no posting |
| Bumeran, Zonajobs, Laborum, Aptitus, Vagas.com.br | Mexico, Argentina, Chile, Peru, Brazil | A shell with no posting in it |
| APS Jobs | Australia | `404`. Its sitemap lists site pages, not jobs |
| Careerjet | Australia | `200` with no posting in the page |
| Talent.com Canada, Tanqeeb, AllJobs | Canada, Egypt, Israel | Five cards or fewer, and the list is filtered client-side |
| hh.ru | Russia, Kazakhstan, Belarus, Uzbekistan | `403 forbidden` on `/vacancies` for every user agent, including a declared crawler. The site made an access decision, not a parsing error |
| JustJoin.it | Poland | `/api/offers` returns 404; the JSON API moved |
| UK Civil Service Jobs | Britain | `<title>Quick Check Needed</title>` bot challenge |
| NEOGOV / GovernmentJobs | United States, Canada | `robots.txt` disallows the whole site to unlisted crawlers |
| Wuzzuf, Emploi.ma | Egypt, Morocco | Cloudflare `<title>Just a moment...</title>` |
| Rekrute | Morocco | A bare `403 access denied` |
| PNet | South Africa | The connection is reset during the TLS handshake |
| BrighterMonday | Kenya, Uganda | A JavaScript list with no embedded payload |
| BrighterMonday TZ | Tanzania | The domain now redirects to a recruitment agency, not a board |

ReliefWeb runs one API that carries NGO and UN jobs across every African country, which would be the widest single addition. It decommissioned `v1` and `v2` refuses an unregistered `appname`: `You are not using an approved appname. Kindly request an appname from ReliefWeb`. The registration is free and documented, so this is a step to take rather than a block to work around.

Adzuna reaches nineteen countries under one free key, and the adapter now asks the index for the profile's own country instead of the American one. That covers Austria, Australia, Belgium, Brazil, Canada, Switzerland, Germany, Spain, France, Britain, India, Italy, Mexico, the Netherlands, New Zealand, Poland, Singapore, South Africa, and the United States. A country outside that list stands the provider down and records `no site for NG`, rather than reading the American index and calling it coverage.

### Reported postings

Sweepy records every posting it reports and skips the same posting on the next sweep. Sweepy stores the record in `~/.sweepy/history.db`, scoped per profile. Set `SWEEPY_HISTORY_PATH` to store it elsewhere. The wizard's **Sweep Settings** screen exposes the on/off switch and the retention window.

```yaml
history:
  enabled: true
  retention_days: 4   # 0 reports every posting on every run
  match: url+role     # url (strict) or url+role (default)
  path: null          # null uses ~/.sweepy/history.db
```

- **Retention is a re-report cadence.** Sweepy suppresses a posting until `retention_days` pass, then reports it again. A continuously live listing returns at most every four days.
- **Matching is forgiving by default.** Sweepy compares canonical URLs after it strips tracking parameters and fragments. It then falls back to normalized title, company, and location, so a repost on another board counts as the same role. Set `match: url` to require a canonical URL match.
- **Only live postings count.** A posting enters history after its URL passes validation. Expired links never become invisible.
- **MCP callers get the same default.** `run_sweep` reports `previously_seen_count` and `new_count`. Pass `include_seen=true` to review earlier postings, or call `clear_history` to forget them. `create_profile` accepts `history_config`.

### Shift, schedule, and credential filters

A search title returns every shift on the board. Four `search` settings narrow the list by what the posting itself says. Sweepy reads the title and the body, and keeps any posting that says nothing either way.

```yaml
search:
  shifts: [first, second]           # allowed shifts; others drop
  schedules: [full-time]            # commitment pattern; never trips the shift filter
  credentials_required: [forklift]  # keep only postings that name one of these
  credentials_excluded: [CDL-A]     # drop postings that name one of these
```

- **Shift names match the words postings use.** `first`, `1st`, `day`, `second`, `2nd`, `afternoon`, `swing`, `evening`, `third`, `3rd`, `night`, `overnight`, and `graveyard` each resolve to one shift. `rotating` and `on-call` count too, when the posting pairs the word with a shift (`rotating shifts`, `on-call rotation`).
- **Shifts and schedules answer different questions.** `shifts` decides the time of day. `schedules` decides the commitment: `full-time`, `part-time`, `weekend`, `seasonal`. A token lands on its own axis wherever you write it, so a posting that says `full-time` never trips a shift filter.
- **Silence keeps the posting.** A posting that names no shift stays in the report. Sweepy drops a posting only when it names a shift outside your list.
- **`credentials_required` is any-of.** A posting stays when it names at least one of the listed terms in its title or body.
- **A filter that would empty the sweep backs out.** You never receive an empty report from your own filter. Sweepy logs the guard and keeps every posting.
- **The counts stay visible.** Sweepy logs what each filter removed, writes the same line into the PDF, and records the entry in `skipped_sources` with `kind: filter`.

Measured 2026-12-01 on **522 live postings** from the six public feeds: `shifts: [first, second]` removed **9**. A single-axis version of the same filter removed **101**, because 82 postings said `full-time` and nothing else. `credentials_excluded: [CDL]` removed none of the 522, which is what a remote engineering feed should look like.

### Channels Sweepy leaves to you

Indeed, ZipRecruiter, GovernmentJobs, Snagajob, and Craigslist refuse automated reading. Sweepy doesn't fight them. It builds the search URL a person would land on, with your titles, location, and radius, then prints a **Search these yourself** block after the sweep and repeats it in the PDF as clickable links. `run_sweep` returns the same list under `handoff`.

```yaml
report:
  handoff: true        # false omits the block
  handoff_titles: 2    # links per channel, taken from the top of your title list
```

Indeed carries the radius. Craigslist gets a city subdomain, so Sweepy skips Craigslist when your location is a bare ZIP.

### Adding another engine

1. Create `engine/adapters/<name>_adapter.py` and subclass `ScraperAdapter`.
2. Set `name`, the three `supports_*` flags, `default_concurrency`, and `library`.
3. Write `preflight()` to check config and `scrape()` to return a DataFrame.
4. Register it in `engine/adapters/__init__.py`.
5. Describe it in `engine/engines.py` so the wizard can show and install it.
6. Add a config block to `engine/sweep_config.py` and a prompt to `_ENGINE_PROMPTS` in `engine/config.py`.
7. Add the package to `requirements-engines.txt` and the pyproject extras.
8. Test the adapter on its own, then enable it alone during a sweep.

The orchestrator handles the rest. It dispatches by name and enforces the timeout. Any frame that comes back gets normalized.

## Sectors

Not everyone searches by job title. A warehouse lead knows the field but not what the posting is called, and "warehouse manager" as a query misses `distribution center manager`, `fulfillment supervisor`, and `receiving manager`. A sector fills the title list for you.

```bash
sweepy --profile profiles/warehouse_ops.yaml         # ships with sector 53
sweepy --profile profiles/my_search.yaml --sector 53 # add a sector to your own profile
sweepy --profile profiles/my_search.yaml --sector 53,43   # stack two
sweepy --profile profiles/my_search.yaml --sector all     # the whole catalogue
```

Or in a profile:

```yaml
search:
  sectors: ["53"]
  max_queries: 12
```

The catalogue covers all 23 SOC major groups, one file each in `data/sectors/`. Each file carries the titles to search, aliases that widen what counts as a match, titles to exclude, and the credentials and shifts the field uses.

| Code | Sector | Coverage |
|---|---|---|
| 11 | Management | high |
| 13 | Business and Financial Operations | high |
| 15 | Computer and Mathematical | high |
| 17 | Architecture and Engineering | medium |
| 19 | Life, Physical, and Social Science | medium |
| 21 | Community and Social Service | medium |
| 23 | Legal | low |
| 25 | Educational Instruction and Library | medium |
| 27 | Arts, Design, Entertainment, Sports, and Media | high |
| 29 | Healthcare Practitioners and Technical | high |
| 31 | Healthcare Support | high |
| 33 | Protective Service | medium |
| 35 | Food Preparation and Serving Related | high |
| 37 | Building and Grounds Cleaning and Maintenance | medium |
| 39 | Personal Care and Service | medium |
| 41 | Sales and Related | high |
| 43 | Office and Administrative Support | high |
| 45 | Farming, Fishing, and Forestry | low |
| 47 | Construction and Extraction | low |
| 49 | Installation, Maintenance, and Repair | medium |
| 51 | Production | medium |
| 53 | Transportation and Material Moving | high |
| 55 | Military Specific | low |

**Two lists, one cost.** A sector carries a short list of titles that become searches and a long list that only recognizes postings. Sector 53 sends 7 queries and recognizes 37 role names. The whole catalogue sends 190 queries and recognizes 1,005. Only the query list costs a request per title per location, so `search.max_queries` caps it at 12 by default.

**Excludes keep the widened set honest.** "Manager" plus a wide alias list drags in every other kind of manager. Sector 53 therefore drops `product manager`, `project manager`, `account manager`, and seven more. When you stack sectors, an exclude is dropped if any selected sector wants that title: 53 excludes `case manager`, and 21 wants it, so a 53 + 21 stack keeps it.

**Coverage labels mean what they say.** `high` means the field publishes on boards Sweepy can read. `low` means most hiring happens where no public listing exists. A thin result describes the channel, not the market. The run log prints the label and names the thin sectors before the sweep starts.

### Build a field profile in minutes

Authoring a new vertical used to cost about an hour, and almost none of it was writing. Most of the hour went to two chores: finding out which employer boards still answer, and reading a page of results to confirm the titles land on the right postings. `tools/make_sector_profile.py` does both.

```bash
python tools/make_sector_profile.py --sector 29 --name "Healthcare" \
  --location "New York, NY" --zip 10029 --radius 20 \
  --companies "Mount Sinai" "Northwell Health" \
  --workday cigna.wd5/cignacareers \
  --out profiles/healthcare.yaml --verify
```

What it does, in order:

1. Reads the sector file for the search titles, the recognized aliases, the exclusions, the credentials, and the shifts.
2. Probes every `--companies` name against the public ATS endpoints in parallel and keeps only a board that answers with at least one posting. A company with no board is printed as a miss and left out, never written as a guess.
3. Accepts `--workday` boards you have already verified with `tools/probe_workday.py`, and refuses a line that isn't `tenant.wdN/Site`.
4. Writes a commented profile in the same shape as `profiles/warehouse_ops.yaml`: the sector search block, the credentials as `must_have_skills`, the verified boards, and every platform without a board turned off so the bundled tech seeds add no requests.
5. With `--verify`, reads one page through the verified boards and prints postings matched, employers, the per-platform split, and whether any excluded title reached the result. A leaked exclude exits `1`. No verified board means the profile runs JobSpy only, and the tool says so instead of reporting a false zero.


## Connect to Antigravity

Sweepy runs inside the Antigravity desktop app through two pieces. The MCP server supplies the search tools, and the `/sweepy` skill adds the chat shortcut.

**Ask the agent.** Open Antigravity, start a chat, and send this prompt:

> Set up Sweepy for me. Register its local MCP server running `python <PATH_TO_SWEEPY>/server.py`, and install the skill from `<PATH_TO_SWEEPY>/skills/sweepy`.

Antigravity writes the config and adds the skill files to your machine.

**Set it up by hand.** Follow these steps in order.

1. **Add the MCP server.** Open **Settings** (gear icon) > **MCP Servers** and add a server named `sweepy`. Set the command to `python` and the arguments to `["<PATH_TO_SWEEPY>/server.py"]`.
2. **Install the skill.** Open your skills folder: `%USERPROFILE%\.gemini\config\skills` on Windows, or `~/.gemini/config/skills` on macOS. Copy the `sweepy` folder from `skills/sweepy` into that directory, then restart Antigravity.
3. **Run a search.** Type `/sweepy` in the chat. To ask in plain words, send this request: *"Create a profile from my resume at `C:/path/to/resume.pdf` for remote technical writer roles, and run my first sweep."*

Antigravity calls the same MCP tools as any other host. The [MCP integration](https://pvega62.github.io/software/docs/sweepy/reference/mcp-integration) page covers Claude Desktop, VS Code, and the full tool list.

### Guided setup over MCP

The wizard's interview is available to an agent. `profile_interview_questions` returns the seventeen questions in the order the wizard asks them, each with its id, the profile field it writes, a required flag, and the default a saved profile already holds. Ask the user each question, then hand the answers to `create_profile_from_interview` keyed by id. The tool validates every answer, resolves the resume path, and writes the same YAML the wizard writes, so a profile built in chat opens in the wizard and the reverse. Pass `profile_path` to update a saved profile: omitted answers keep their saved values, and sections the interview never asks about survive.

`create_profile` reaches the rest of the wizard's screens. `boards` takes the per-engine board picks from the picker, including `locale_boards`, `free_api`, and `keyed_api`. `custom_platforms` writes aggregators, `export_formats` and `output_dir` set the exports, `timezone` names report files, `report_config` sets the style and card counts, and `debug` turns on the rotating log. `sources_config` still carries engine settings such as proxies, keyed providers, and Workday page budgets.

`engine_catalog` reports the evidence an agent needs to pick engines, and it makes no choice. It lists every engine with its install state, capabilities, preflight errors, and boards. It also lists every locale board with the countries and states it serves, plus the seed count each native reader keeps for the profile's country. A keyed provider names the countries its route reaches, plus `serves_country` for the profile's own, so an agent sees that Adzuna answers in 19 markets while USAJobs answers only in the United States. The same call reports what the profile already searches. Pass `profile_path` so the country and subdivision resolve from that profile, or pass `location` and `country` before a profile exists. `configure_engines` writes the agent's choice: `engines` replaces `sources.enabled`, `boards` takes a picker answer, and `locale_sites` turns on named national boards after checking that each one serves the profile's country. `dry_run` validates the plan without writing. `create_profile` takes the same `engines` and `locale_sites` arguments. An agent builds a profile from its own judgment in one call.

## Agent judgment

Sweepy scores postings by shared vocabulary, and that scoring doesn't call a model or use the network. The same inputs produce the same score, which measures wording, not fit. The MCP server treats an agent assessment as the expected path.

`run_sweep` doesn't call a model. It returns `assessment_mode: "agent"`, `assessment_required: true`, and `assessed_count: 0`. The workflow continues with `get_jobs`, an independent assessment of each role against the resume, `submit_judgments`, and `render_report`. Pass every judgment in one `judgments` list to keep a 24-role assessment to one call. Assessed cards show `NN% MATCH`. Unassessed cards keep `NN% KEYWORD OVERLAP`.

`get_jobs` returns `resume_documents` with the parsed text of every resume track. Judge that text, not the profile's `must_have_skills` and `synonyms`, which only feed the deterministic keyword pass. Read the document the way a recruiter reads it: transferable skills, the scope and seniority behind each bullet, domain, tools, and the outcomes it proves. Then score it the way the posting's applicant tracking system parses it. A term the parser finds in a standard Experience or Skills section counts as evidence. The same term inside a table, header, footer, image, or two-column sidebar may never reach a person, so it weighs less. Sweepy names the ATS family when the apply URL reveals it, and the judgement records what a parser would lose.

`match_pct` measures qualifications, so employment logistics stay out of it. Part-time hours, contract status, and location belong in `concerns`. A role the candidate can do loses points only when the skills or experience don't match the posting's stated requirements. The ranking then measures fit rather than availability.

Assess both sides of the case. `alignment` states the highlight, the strongest evidence that the candidate fits. `concerns` states what works against the candidate. Examples include a missing qualification, a tenure gap, part-time hours, a contract term, a required move, or pay below the floor. The report prints the pair on one line under the requirements row, and the CSV gains a `concerns` column. A keyword-only run fills `concerns` from the posting keywords the resume misses.

`submit_judgments` also takes `portfolio_highlight`. Pass the portfolio pieces for that posting, and the card prints them as **Highlight**. A card with no submitted highlight lists the pieces Sweepy found.

## Portfolio support

Sweepy reads a portfolio once per sweep and lists its pieces on every card. It collects the portfolio before it builds the profile. Give it an online URL or a local `.pdf`, `.docx`, `.md`, `.txt`, or `.html` file. Pass one entry per resume track when you target more than one role family.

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

Sweepy fetches an online portfolio to read its headings and links. When a page blocks the request, the card keeps the link and skips the piece list. The PDF card shows the portfolio and its pieces. The CSV and JSON exports add `portfolio_url`, `portfolio_pieces`, and `portfolio_highlight`.

To attach a portfolio to a saved profile, call `set_portfolio` from the MCP or answer the wizard's portfolio step. A headless setup accepts `--portfolio` and `--portfolio-track`.

`render_report` takes a `playbook` argument for the closing strategy box. Write plain prose. Sweepy escapes ampersands and turns newlines into line breaks. `**bold**` renders as bold text, and angle brackets become plain text. Sweepy stores the playbook with the session, and a later render reuses it instead of the generated one. Starting a new sweep clears it.

In `agent` mode, `render_report` refuses to build a mixed report. It returns an error listing the unassessed job ids. The assistant reads that list and submits judgments for the missing ids. Profiles that want keyword-only reports set `report.assessment: "keyword"`. A command-line run also reports keyword overlap, since no agent supplies judgments. Set `SWEEPY_REQUIRE_JUDGMENTS=1` when the gate must apply to every profile and to `export_report` as well.

A live sweep scrapes boards for a minute or longer. The MCP server runs it in the background. `run_sweep` waits at most 45 seconds and then returns `sweep_status: "running"` with a `job_id`. Poll `get_sweep_status` until it reports `completed`. The sweep keeps running if the client disconnects. Set `SWEEPY_MCP_WAIT_SECONDS` to lower the wait for hosts with tighter tool timeouts.

- MCP-created profiles use the built-in engines plus installed optional engines that pass their default configuration checks.
- Provide `sources_config` to pick engines explicitly.
- OpenRoles needs a slug for each company.

The assistant can verify results and fill gaps with its search tools. It should check skipped sources and postings against employer career pages. It should add verified omissions and label inaccessible listings as unverified. It must disclose when it can't confirm full coverage.

Read [MCP integration](https://pvega62.github.io/software/docs/sweepy/reference/mcp-integration) for the setup steps.

Every MCP tool publishes read-only, destructive, idempotent, and open-world hints. Compatible hosts read those hints before they call the tool.

## Before you upload your resume

Your layout decides how much text Sweepy can read. A two-column design, a table, or a scanned page scrambles the text the engine reads and lowers your scores. One clean column of real text extracts most reliably, and applicant tracking systems read it the same way.

Read [Resume formatting tips](https://pvega62.github.io/software/docs/sweepy/guides/resume-tips) before your first sweep.

## Documentation

### Getting started

- [Introduction](https://pvega62.github.io/software/docs/sweepy/intro)
- [Installation](https://pvega62.github.io/software/docs/sweepy/installation)
- [Configuration](https://pvega62.github.io/software/docs/sweepy/setup)
- [Running your first sweep](https://pvega62.github.io/software/docs/sweepy/first-sweep)
- [Understanding your results](https://pvega62.github.io/software/docs/sweepy/understanding-results)
- [Can you trust a Sweepy result outside the US?](https://pvega62.github.io/software/docs/sweepy/locale-caveats)

### Resumes and match scores

- [Resume formatting tips](https://pvega62.github.io/software/docs/sweepy/guides/resume-tips)
- [Scoring and limits](https://pvega62.github.io/software/docs/sweepy/guides/scoring-and-limits)

### Command and configuration reference

- [Commands and flags](https://pvega62.github.io/software/docs/sweepy/reference/cli-reference)
- [Configuration reference](https://pvega62.github.io/software/docs/sweepy/reference/configuration-reference)
- [Job sources and platforms](https://pvega62.github.io/software/docs/sweepy/reference/sources-and-platforms)
- [Sectors](https://pvega62.github.io/software/docs/sweepy/reference/sectors)
- [MCP integration](https://pvega62.github.io/software/docs/sweepy/reference/mcp-integration)
- [MCP tool reference](https://pvega62.github.io/software/docs/sweepy/reference/mcp-tool-reference)
- [Developer reference](https://pvega62.github.io/software/docs/sweepy/reference/developer-reference)

## Legal and responsible use

Sweepy scrapes public job boards and job-board APIs. Scraping may violate the terms of service of some platforms. Review those terms before you rely on the tool.

- Use it for **personal job searching**. Don't use it for bulk collection or redistribution.
- Respect rate limits. Sweepy sends a polite User-Agent and a short delay between requests. Raise the delay with the `SWEEPY_SOURCE_DELAY` environment variable.
- Sweepy doesn't offer legal advice.

Scraping runs through [`python-jobspy`](https://github.com/Bunsly/JobSpy) and, when you install them, [`hirehunt`](https://pypi.org/project/hirehunt/), [`openroles`](https://pypi.org/project/openroles/), and [`jobdrop`](https://pypi.org/project/jobdrop/). Each project publishes its own usage notes. Google Jobs, LinkedIn, Indeed, and Glassdoor scraping may violate those platforms' terms of service. Routing a request through a paid proxy or a managed actor moves who sends it, not whether the platform permits it.

## License

Sweepy releases under the [MIT License](LICENSE).
