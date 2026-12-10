<div align="center">
<pre>
████  █   █  ████  ████  ████  █   █
█     █   █  █     █     █  █  █   █
████  █ █ █  ███   ███   ████   █ █ 
   █  ██ ██  █     █     █       █  
████  █   █  ████  ████  █       █  
</pre>
</div>
<h1 align="center">Sweepy：多引擎职位搜索与评分</h1>

<p align="center">
  <strong>更智能、更优质、更快速、更强大的搜索。</strong><br>
  跨顶级平台并行抓取职位、自动简历评分与排名报告。
</p>

<p align="center">
  <a href="https://github.com/pvega62/sweepy/actions"><img src="https://github.com/pvega62/sweepy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white" alt="Python 3.10 或更高版本"></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT 许可证"></a>
  <a href="https://m8ven.ai/mcp/pvega62-sweepy-07ewva?s=readme"><img src="https://m8ven.ai/badge/mcp/pvega62-sweepy-07ewva?v=a2ea0bac35a4ed6e7512771f55ab2271" alt="M8ven Score"></a>
</p>

<p align="center">
  <a href="#quick-start"><strong>快速开始</strong></a> ·
  <a href="#features">功能</a> ·
  <a href="#job-engines">职位引擎</a> ·
  <a href="#portfolio-support">作品集支持</a> ·
  <a href="#documentation">文档</a> ·
  <a href="https://github.com/pvega62/sweepy/issues/new">报告问题</a>
</p>

<p align="center">
  <a href="../README.md">English</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ja.md">日本語</a> · <a href="README.ar.md">العربية</a> · <strong>简体中文</strong>
</p>

---

Sweepy 是一个免费工具，它可以搜索职位板，并根据你的简历对每个招聘信息进行评分。该工具会读取公司的职业网站和职位板，过滤掉重复或过期的招聘信息，然后生成一份排名报告。你可以在一次扫描操作中关闭重复信息的检查功能，而无需更改你的个人资料。设置向导提供了搜索入口、个人资料配置、搜索参数调整以及管理 Sweepy 的相关工具（如数据源管理和聚合器设置）的功能。

> 有关当前版本及发布历史，请参阅 **[CHANGELOG.md](../CHANGELOG.md)**。

## <a name="features"></a>功能

- **同时搜索多个平台。** 该工具会从 Greenhouse、Ashby、Lever、Workable、Workday、SmartRecruiters、Personio、Rippling、Built In NYC 等平台，以及新加坡、德国、瑞典、英国、加拿大、哥伦比亚、巴西、阿拉伯联合酋长国、尼日利亚、加纳、肯尼亚、南非、突尼斯、澳大利亚和新西兰的全国性招聘网站，还有 LinkedIn 等平台上收集职位信息。所有这些平台都无需注册账户、API 密钥或支付费用即可使用。
- **请指定搜索范围。** 可以输入一个城市名称、一个州名、一组地点名称，或者一个邮政编码加上相应的半径范围。Sweepy会自动过滤掉位于该范围之外的职位信息，并显示被过滤掉的职位数量。默认情况下，所有地点的设置都适用于全国范围内的搜索。
- **适用于美国以外的地区。** GeoNames地名录中列出的任何国家均适用（标记为`London, UK`、`Santo Domingo, Dominican Republic`、`Kowloon, Hong Kong`、`Timbuktu, Mali`）。查询范围以公里为单位；如果使用邮政编码（ZIP），则该查询将针对相应国家的Indeed网站进行。有关Indeed支持的国家列表，请参阅[美国以外的地区](#outside-the-united-states)；关于在海外填写个人资料时需要调整的内容，请阅读[地区设置说明](https://pvega62.github.io/software/zh/docs/sweepy/locale-caveats)。
- **填写该字段的标题列表。** `search.sectors` 包含了 23 个 SOC（Security Operations Center）主要组中的任意一个；Sweepy 会搜索该字段中的所有标题，并识别其中的角色名称。Sector 53 发送 7 条查询，能识别出 37 个角色；整个目录则发送 190 条查询，能识别出 1,005 个角色。
- **职位板失败时仍继续运行。** 每个引擎都有超时和熔断机制。单个端点失败不会拖慢整轮运行，也不会重复发送同一请求五次。
- **不用你点名就能找到 board。** `sweepy --discover-boards` 会从无需手动编辑的来源扩充 ATS 列表：Hacker News 的招聘帖、Ashby 自己的客户页面、上一次扫描找到的每一家雇主，以及一次 urlscan.io 租户扫描。没有哪个 ATS 会公开租户目录，所以这已经是最接近目录的东西了。返回 404 或 410 的 board 会被记录七天并跳过，而 403、429 或超时绝不会让某个 board 被淘汰。
- **通过你自己的搜索 API 搜索职位板托管的职位。** `Sweepy's Toolbox → Set up API search` 将 Brave、Tavily 或 SearXNG 密钥存入操作系统的密钥存储中——绝不写入配置，绝不写入文件。随后 Sweepy 向这些引擎查询职位板主机上的职位，按你选择的节奏控制查询频率，并缓存结果 24 小时。没有密钥时该层不执行任何操作，也不产生任何费用。
- **用你思考时使用的货币支付你。** 加拿大地区的扫描会从 Job Bank 读取加元、从 LinkedIn 读取美元；卡片会同时显示两者，换算后的数字会标明汇率日期。换算绝不会改变职位发布本身的数字，也绝不会丢弃任何职位：以其他货币标价的信息始终会被保留。
- **根据需求添加更多招聘引擎。** 无需离开终端，即可通过向导安装 HireHunt、openroles 或 jobdrop 等工具。它提供的所有招聘引擎都是免费的。
- **根据您的简历对每个职位信息进行评分。** 系统会读取您 PDF 或 Word 格式的简历内容，并评估其中与职位描述匹配的程度。
- **过滤过期的链接。** 遍历所有URL，移除那些已失效的职位信息。
- **检查多个职位板上的重复职位信息。** 通过标准化职位名称、公司名称和地点来进行匹配，即使这些职位板使用不同的URL。传递参数 `--no-dedupe` 可以确保在一次查询中保留所有职位板的列表信息。
- **跳过您已经看过的职位信息。** 每日的扫描报告会显示新的职位信息，而非昨日的列表。Sweepy 会在四天的时间内屏蔽已报告的职位信息；如果您希望再次查看这些职位，请传递参数 `--include-seen`。
- **将你路由到正确的简历。** 将每个职位发送到你为该角色编写的简历轨道，然后用彩色徽章标记卡片。
- **将您的作品集作为决策的重要参考。** 指定 Sweepy 使用在线作品集，或本地的 PDF、Word、Markdown 文件（格式为 HTML）。每张卡片都会列出该作品集中的内容。如果您申请多种类型的职位，请为每份简历分别维护一个独立的作品集。
- **生成可供使用的报告。** 会生成每页包含一张卡片格式信息的PDF文件（卡片上带有可点击链接），同时还会生成CSV文件和JSON文件，以便您自行进行数据跟踪。
- **将 CSV 文件转换为应用程序跟踪工具。** 该 CSV 文件以 `date_applied`、`status`、`interview_stage`、`offer_amount`、`offer_date`、`follow_up_date`、`contact` 和 `notes` 结尾；您可以通过 Excel、Google Sheets 或 Notion 来填写这些内容。Sweepy 会将您的信息复制到后续的相同配置文件中。生成的 PDF 文件会提供一个按排名排列的列表，每项职位都配有申请链接；电子表格则会保存超出 PDF 限制的职位信息，并记录您对每个职位的操作情况。若需隐藏某些列，可使用 `export.tracking: false` 来实现。

## <a name="quick-start"></a>快速入门

你需要使用 **Python 3.10 或更高版本**。在 Python 3.13 上，某些包需要从源代码进行编译（即需要先安装相应的构建工具）。你可以先参考 [如何安装 Sweepy](https://pvega62.github.io/software/zh/docs/sweepy/installation) 的文档。

```bash
git clone https://github.com/pvega62/sweepy.git
cd sweepy
pip install -e .
sweepy
```

`pip install -e .` 会安装所有必要的依赖项，并将 `sweepy` 命令添加到你的 Python 脚本文件夹中。请重新打开终端，以便 shell 能识别到该文件夹（该文件夹是由 PATH 创建的）。你可以运行 `sweepy` 来启动向导，或者选择其他命令选项（例如 `sweepy --run`）。当然，你也可以直接使用 `python swee.py` 来执行这个脚本。

### <a name="check-changes-before-pushing"></a>这个命令可以让你使用系统自带的四种引擎。当你需要额外的引擎时，向导会为你提供三种可选的引擎；你无需手动安装任何额外的需求文件（requirements file）。

如果希望预先加载所有兼容的引擎，只需在同一个命令中添加一个标志（flag）即可。

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
```

为此检出启用推送前钩子：

```bash
git config core.hooksPath .githooks
```

在 macOS 或 Linux 上，还需运行 `chmod +x .githooks/pre-push`。

每次推送前，钩子会：

- 运行 Ruff。
- 运行带覆盖率的完整测试套件。
- 任一检查失败则阻止推送。

钩子使用第一个实际可运行的解释器，依次尝试 `python`、`python3`，然后 `py -3`。该回退在 Windows 上很重要，因为 Microsoft Store 别名可能用一个在 Ruff 启动前就以 9009 退出的存根遮蔽 `python`。

GitHub Actions 还会在 Ubuntu 上检查 Python 3.10、3.11 和 3.12。

这一条命令即可获得四个内置引擎。向导会在你需要时提供三个可选引擎，你无需手动安装第二个 requirements 文件。

若要预先拉取所有兼容引擎，请在同一命令中添加一个标志：

```bash
pip install -e ".[all-engines]"
```

这个条目将 “HireHunt” 和 “openroles” 合并在了一起。不过 “`jobdrop`” 需保留原样，因为其元数据无法与 “JobSpy” 共存；只有当你需要使用 “HireHunt” 的 33 个职位平台功能时，才需要通过 “`sweepy --install-engines jobdrop --allow-engine-conflicts`” 来安装它。“[Job Engines](#job-engines)” 部分涵盖了这两种工具的相关信息。

对于美国境外的地区，半径范围用 `data/geo/cities.csv` 表示；结账（checkout）操作会包含这些地区（这些地区也标记为 `data/geo/countries.json`）。GeoNames 数据库列出了人口超过 15,000 人的城市，涵盖了大多数招聘市场，该数据库的大小为 3.2 MB。只有在需要更新数据时才需要重新构建这个数据库。

```bash
python tools/fetch_geo_data.py --all
```

`--all` 用于表示美国的邮政编码（ZIP代码）以及相关城市信息。这些数据不会被包含在最终的输出结果中；当需要获取美国地区的详细信息时，系统会回退到相应的国家/城市数据库进行查询。

运行 `sweepy` 会打开向导的磁贴式启动台。使用方向键在 **Start Sweep**、**Build Profile**、**Load Profile**、**Sweep Settings**、**Sweepy's Toolbox** 和 **Exit Sweepy** 之间移动，然后按 Enter。磁贴副标题用平实的语言说明操作，例如 **Run your job search now** 或 **Open a search you saved**。**Load Profile** 让你选择保存的配置用于下一次扫描。工具箱包含配置编辑、引擎管理、调试日志、帮助、最近日志、文档转换和更新。**Build Profile** 收集你的姓名、目标职位名称、地点和简历路径。向导会在你完成时保存配置。运行 `sweepy --setup --profile profiles/your_profile.yaml` 可直接编辑配置。

子菜单可以通过 **← 返回** 来关闭，这样会回到打开它们的主菜单；按 Esc 键也有相同的效果。在回答问题时，按 Esc 键会重新显示之前的回答。在子菜单内部，按 Esc 键可以返回上一级菜单；在启动页面（launchpad）上，按 Esc 键会退出当前界面。在任何地方按下 Ctrl+C 都可以退出程序。

要在版本发布时拉取新代码，请运行：

```bash
sweepy --update
```

Sweepy 会检查你的 Git 仓库远程地址，并快速执行“快进”（fast-forward）操作，将代码更新到最新版本。它会重新安装所有已安装的引擎（`requirements.txt`），但拒绝修改尚未提交更改的代码。如果你想查看新版本而不进行任何修改，建议使用`sweepy --check-update`选项。

然后运行你的第一次扫描（sweep）操作。

```bash
sweepy --run
```

使用 `--run` 来扫描您最近保存的配置文件（profile）。如果您想使用不同的配置文件，请使用 `sweepy --profile profiles/your_profile.yaml`。

在不编辑配置设置的情况下为单次运行关闭重复检查：

```bash
sweepy --run --no-dedupe
sweepy --profile profiles/your_profile.yaml --no-dedupe
```

默认情况下，当多个职位板列出相同的职位名称、公司名称和地点时，Sweepy 会仅显示其中一个职位信息。模型上下文协议（Model Context Protocol，简称 MCP）的 `run_sweep` 工具允许在每次运行时通过 `deduplicate=false` 来覆盖这一规则，从而显示所有相关职位信息。

“Sweepy”功能会隐藏之前扫描到的职位信息。如果您需要再次查看这些职位，可以重新运行该功能；或者直接从头开始扫描新的职位信息。

```bash
sweepy --run --include-seen      # report earlier postings too
sweepy --run --reset-history     # forget them, then sweep
sweepy --reset-history           # forget the last profile's history and exit
```

扩充职位板列表，或重新检查上一轮扫描已淘汰的职位板：

```bash
sweepy --discover-boards                     # names and indexes, no seed file
sweepy --discover-boards --deep              # add the paced Wayback CDX walk
sweepy --discover-boards --platforms lever --limit 40
sweepy --run --recheck-boards                # ignore the seven-day dead registry
```

扫描默认打印阶段标题和结束块，并将未返回任何结果的来源合并为一行而非每行一个。按需调整详细程度：

```bash
sweepy --run --verbose-sources   # one line per source, board, and URL
sweepy --run --quiet             # stage headers and the closing block only
```

在配置中将 `log.console` 设为 `verbose` 或 `quiet` 即可跳过该标志。使用 `sweepy --forget-search-key` 删除已存储的搜索凭据。

在脚本化运行 Sweepy 时无提示地构建或更新配置：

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

在写入文件之前，Sweepy会验证已启用的引擎。如果缺少任何必填字段，系统会立即报错并说明原因。在交互式向导中，若想跳过某个引擎的验证，可将“OpenRoles”公司的名称留空。对于不支持交互式的配置文件，仍需要使用占位符`--openroles-companies`来进行相关设置。这些非交互式配置选项对应的是`--sources`、`--jobspy-sites`、`--hirehunt-sources`、`--jobdrop-sites`、`--openroles-companies`、`--timeout`、`--cache-ttl`、`--no-cache`、`--history-days`、`--no-history`和`--job-tracking`/`--no-job-tracking`。

当您希望使用编辑器而非系统提示或工具自动完成填写时，请先创建一个配置文件（profile file）。

```bash
cp profiles/template_custom.yaml profiles/my_search.yaml
# replace the four REQUIRED values, then run the copy
sweepy --profile profiles/my_search.yaml
```

该模板详细记录了所有设置及其默认值。在开始扫描（discovery）之前，Sweepy会先打印出您的姓名、职位名称以及所在地区。不过，在第一行输出中出现了拼写错误。

如何在不使用任何向导的情况下，将简历或笔记文件转换为PDF格式？

```bash
sweepy --convert path/to/resume.docx
```

文件路径 `--convert` 接受文件 `.docx`、`.doc`、`.txt`、`.md` 和 `.pdf`。系统会将生成的 PDF 文件保存在原文件旁边，并打印出最终的文件路径。

扫描过程需要30到90秒。Sweepy会在执行过程中实时显示其进度。

1. 1. **加载你的配置。**
2. 2. **在你启用的平台上发现职位空缺。**
3. 3. **验证链接**并丢弃已过期的链接。
4. 4. **根据你的简历为每个角色评分。**
5. 5. **生成你的报告。**

## <a name="what-you-get"></a>您将获得的内容

每次运行都会将带有日期戳的文件写入 `results/` 文件夹中；之前的报告会保留在原位置。当通过 MCP 进行扫描时，文件名会添加 `mcp`（例如 `paralegal_nyc_mcp_2026-10-27-223115.pdf`）。文件中的时间戳会根据您机器的时钟显示。您可以将 `export.timezone` 设置为使用另一个时区的日期格式来命名文件。

- **PDF 报告。** 每个角色一张卡片，按匹配分数排序，包含薪资、福利和申请链接。
- **CSV 文件。** 包含所有卡片字段、完整职位正文，以及八个职位跟踪列，Sweepy 会将其复制到后续扫描中。可在 Excel、Google Sheets 或 Notion 中打开。若需要更小的文件，请将 `export.description_chars` 设为正数。被截断的正文末尾会附注省略的字符数。
- **一个 JSON 文件。** 相同数据，采用其他工具可读取的格式。

打开[示例PDF文件](../docs/sample_report.pdf)，或以图片形式查看[第1页](../docs/sample_report.png)。

## <a name="job-engines"></a>招聘引擎（Job Engines）

Sweepy 包含四个处理引擎（engine），并且还可以下载另外三个引擎。其中，`ats`引擎可以直接读取求职申请跟踪系统（ATS）的数据。所有引擎都运行在同一个适配器（adapter）的支持下；无论哪个引擎找到职位信息，显示的求职者资料（profile）内容都是一样的。

| 引擎 | 可用性 | 抓取的数据类型 | 代理服务器 | 用户代理（User-Agent） | 描述 |
|---|---|---|---|---|---|
| `jobspy` | 内置功能 | LinkedIn、Indeed、Glassdoor、ZipRecruiter、Google Jobs、Bayt、Naukri、BDJobs | 是 | 是 | 可切换 |
| `ats` | 内置功能 | Greenhouse、Ashby、Lever、Workable、Workday、SmartRecruiters、Recruitee、Personio、Rippling、BuiltInNYC、Computrabajo | 否 | 否 | 始终可用 |
| `free_api` | 内置功能 | Remotive、RemoteOK、Arbeitnow、Jobicy、Himalayas、Working Nomads | 否 | 否 | 始终可用 |
| `keyed_api` | 内置功能；免费使用 | Adzuna、Jooble、USAJobs、Findwork | 否 | 否 | 始终可用 |
| `hirehunt` | 下载 | LinkedIn、Indeed、Naukri、Internshala，以及六家公司的招聘平台（Google Careers、Amazon、Meta、Apple、Netflix、Microsoft） | 不允许 | 不允许 | 始终允许 |
| `openroles` | 下载 | 可选择使用的工具包括：Greenhouse、Lever、Ashby、Workday等； | 否 | 否 | 始终可以（即这些工具始终可用） |
| `jobdrop` | 下载 | 包括 Google、Wellfound、Workday、iCIMS、Dice、USAJobs 在内的 33 个职位板 | 是 | 是 | 切换显示/隐藏 |

这些行列出了各个招聘系统（引擎）所要求的信息。具体需要提供的答案取决于用户所使用的网络平台。LinkedIn会直接返回职位信息（无需登录账户）。Indeed和Glassdoor会在自动化请求前进行机器人验证；ZipRecruiter会对所有求职请求都返回`403`作为响应。典型的数据收集流程会同时从LinkedIn、Google Jobs以及ATS（自动招聘系统）平台获取数据；而LinkedIn、Google Jobs和ATS这三个平台本身不会返回任何信息。Sweepy会将那些无法获取数据的来源记录下来（而非将其计入总数），并且在PDF报告中会用特殊标记标明这些数据缺失的情况。以下部分将说明这些操作的成本，以及如何通过`ats`路径来处理这些缺失的数据。

标记为`jobdrop`的元数据与JobSpy存在冲突：它使用了`curl-cffi<0.8`，而JobSpy要求使用`curl_cffi>=0.16.2`。该元数据已经过时了。标记为`jobdrop`的代码在较新的库中可以正常运行，这个新库仍然保留了所有被使用的伪造（假冒）个人资料信息（`safari17_2_ios`、`chrome120`、`chrome124`）。

仅使用简单的配置（`pip install`）仍然无法解决问题；使用`--install-engines all`会导致`jobdrop`被忽略。需要添加`--allow-engine-conflicts`才能以正确的方式完成安装过程。Sweepy工具会同时安装`jobdrop`和`--no-deps`，并解决其他相关依赖问题；这样一来，`curl_cffi`仍会保持其原有的版本（即JobSpy的版本），从而使得两个引擎都能正常运行。

```bash
sweepy --install-engines all
sweepy --install-engines openroles
sweepy --install-engines jobdrop --allow-engine-conflicts
```

在安装之后，`pip check`仍然会显示`jobdrop`的过时上限值。该警告描述的是元数据信息，并非运行中的代码。

或者打开向导，选择 **Sweepy’s Toolbox**，然后选择 **Download job engines**。该界面会列出每个招聘引擎的可用职位板及其安装状态。在运行 `pip` 命令之前，系统会先进行提示。在创建个人资料时，如果发现某个招聘引擎尚未安装，向导会提供相应的下载选项。Sweepy 仅在获得用户确认后才会执行安装操作。

### <a name="free-public-feeds"></a>免费的公共数据源（或信息流）

`free_api` 会读取六个提供公开信息的终端（endpoint），这些终端分别是：Remotive、RemoteOK、Arbeitnow、Jobicy、Himalayas 和 Working Nomads。这些终端不需要任何账号或浏览器即可访问。每次扫描（sweep）操作只会向每个终端发送一个请求。Jobicy 会将用户的搜索关键词作为参数（`tag`）进行处理；其余五个终端则会直接显示最近更新的内容。

该引擎默认关闭。2026-12-01 实测，每个源一次全新扫描：**读取 542 个职位，零匹配**这些配置所搜索的十四个技术写作职位名称或七个仓库职位名称。同一次扫描为远程工程、设计和营销职位返回了 **170 个匹配**，每个都有完整正文。当你的职位名称属于这些类别时再启用它：

```yaml
sources:
  free_api:
    enabled: true
    providers: [jobicy, remoteok, working_nomads]
```

这两个限制是由发布者设定的，而非由 Sweepy 决定的。Remotive 共发布了 16 个职位信息，并且会忽略其使用的 `search` 参数；每个查询都会返回相同数量的职位信息。Arbeitnow 会分页返回职位信息（使用 `429` 参数），而 Sweepy 会一次性读取 300 个职位信息。

### <a name="keyed-aggregators"></a>关键数据聚合工具

`keyed_api` 指的是四个提供免费访问密钥的聚合服务：Adzuna、Jooble、USAJobs 和 Findwork。Adzuna 收录了来自十九个国家的职位信息，并提供了薪资范围；Jooble 联合发布了数千个招聘信息；USAJobs 拥有所有联邦政府的职位信息（这些信息在其他招聘平台上都找不到）；Findwork 则专门收录远程工作的职位信息。

这个密钥（key）存储在环境变量中，绝不能存储在配置文件（profile）中。配置文件用于命名服务（service）；扫描程序（sweep）会读取该环境变量中的值。请为当前会话（session）设置该环境变量一次即可。

```bash
export JOOBLE_API_KEY=your-key          # PowerShell: $env:JOOBLE_API_KEY = "your-key"
sweepy --check-keys
```

| 服务 | 环境变量 | 免费密钥 |
|---|---|---|
| Adzuna | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | https://developer.adzuna.com/ |
| Jooble | `JOOBLE_API_KEY` | https://jooble.org/api/about |
| USAJobs | `USAJOBS_API_KEY`, `USAJOBS_EMAIL` | https://developer.usajobs.gov/apirequest/ |
| Findwork | `FINDWORK_API_TOKEN` | https://findwork.dev/developers/ |

USAJobs 会通过电子邮件发送密钥；其 API 要求在请求中包含你指定的地址（作为 `USAJOBS_EMAIL`），并将其与 `USAJOBS_API_KEY` 一起提供。如果缺少或提供的地址不匹配，系统会返回错误信息（`401`）。

`sweepy --check-keys` 为每个服务打印一行信息：要么是该服务所需的密钥（`ready (ADZUNA_APP_ID, ADZUNA_APP_KEY)`），要么是用于注册的链接。它从不直接输出密钥值。

`sweepy --check-keys --live` 会进一步检查每个可用的服务，获取三条实际数据并打印结果（`USAJobs: key accepted, 3 rows for 'administrative'`、`USAJobs: key rejected` 或 `USAJobs: call limit reached (429)`）。如果某个密钥不存在于环境变量中，或者请求被拒绝，系统会将其标记为“覆盖缺口”（coverage gap）。

在配置文件中为这些服务命名，并设置相应的 `enabled` 值：

```yaml
sources:
  keyed_api:
    enabled: true
    providers: [adzuna, usajobs]
```

若配置中指定的服务其变量未设置，会在首次请求前停止，并打印该变量和注册页面。若某个密钥被服务拒绝，或达到每日调用上限，会记录覆盖缺口，扫描继续使用其他服务。该引擎默认关闭：未设置任何密钥时，默认扫描不会向其发送任何请求。

### <a name="ats-seed-lists"></a>ATS 种子列表

九个原生读取器在 `data/sources/` 下提供可选的雇主列表：Greenhouse、Ashby、Lever、Workable、SmartRecruiters、Workday、Personio、Recruitee 和 Rippling。新配置默认关闭这些列表。可直接指定雇主职位板，或设置 `sources.seed_lists.enabled: true` 以添加精选列表：

Built In NYC 使用类别路径而非雇主名称。设置 `sources.builtinnyc.categories` 可直接选择路径；空列表仅在启用种子列表时读取 `data/sources/builtin_categories.txt`。

```yaml
sources:
  seed_lists:
    enabled: true
  greenhouse:
    boards: [] # empty uses the curated list only when seed lists are enabled
```

即使种子列表保持关闭，指定的职位板 ID 仍然有效。选择启用的配置无需为这些读取器提供 API 密钥：

```text
monzo       # 61 postings, UK, GB
cultureamp  # 7 of 25 postings in Australia, AU
deliveroo   # 197 postings, UK/FR/IE, ALL
```

每行以所服务的国家结尾，或当雇主通过一个职位板在多个国家招聘时以 `ALL` 结尾。配置会读取标记为其本国以及 `ALL` 的行。悉尼的扫描不会在柏林职位板上浪费请求。未标记的行对 Workday 视为美国，对 Greenhouse、Ashby、Lever、Workable 和 SmartRecruiters 视为对所有配置开放。SmartRecruiters 行还可带有 `sect:` 标签，指明雇主招聘的行业，选择了行业的配置只读取服务这些行业的行。

种子列表从采集的候选中增长，每行保留证明其有效的职位数量。`engine_catalog` 报告每个读取器为配置所在国家保留的种子数量。

没有 ATS 发布其租户目录，因此职位板 slug 必须有来源。`sweepy --discover-boards` 无需询问用户谁在招聘即可发现职位板。它从三个无需手动编辑的地方收集雇主名称：

- **Ashby 自己的客户页面**——Ashby 在页面内嵌的 JSON 中列出其服务的公司。2026-12-08 实测：161 个名称，其中 89 个为活跃职位板。
- **Hacker News 的“Who is hiring”帖子**——每月数百个雇主。
- **最新的结果文件**——上一轮扫描已发现的、正在为你的职位名称做广告的每个雇主。

urlscan.io 扫描会添加这些名称从未提及的租户，`--discover-boards --deep` 会添加对 Internet Archive 索引的节奏化遍历，该索引直接列出租户。两者均为可选，因为各自会消耗数分钟的请求。[职位板发现](https://pvega62.github.io/software/zh/docs/sweepy/reference/cli-reference) 列出了所有标志。

它会探测每个 ATS，仅写入职位板以活跃职位响应的 slug：

```text
sweepy --discover-boards
  * Employer names: 30 from Hacker News, 60 from the Ashby customer page, 20 from the last sweep
  * Probing 110 employers against greenhouse, ashby, lever, workable
  * New boards: ashby +45
```

每当扫描结果稀少时运行它。它从不移除职位板，猜测的 slug 只有在端点返回职位数量后才会进入种子文件。

### <a name="workday-boards"></a>Workday 职位板

`ats` 引擎通过公共招聘页面获取的 JSON 读取 Workday：`POST /wday/cxs/{tenant}/{site}/jobs` 每页列出二十个职位，详情路径以 JSON 返回职位正文。无需密钥、无需浏览器、无需页面抓取。`data/sources/workday_boards.txt` 保存已验证的种子，每个雇主一行，仅在职位板以职位数量响应后写入：

```text
nvidia.wd5/NVIDIAExternalCareerSite   # 2000 postings, tech, NVIDIA
```

标记为`limit`的数值表示每页最多只能处理20个请求；因此，每个职位信息在页面上仅显示一次。标记为`total`的数据仅在首页有效，这也是为什么当数据量为空时分页会停止的原因。将`pages`设置为用于交换请求以获取完整数据集的参数，而`max_details`则用于限制随列表返回的职位信息数量。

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

如果某个招聘平台的招聘数量超过 `pages` 设定的上限（20 条），系统会仅获取最新的招聘信息（即本周新增的职位）。Sweepy 会对这些平台发送请求，请求的内容是职位名称（`searchText`）；实际上这是 Workday 服务器端的搜索结果。由于搜索结果可能不精确，因此职位名称仍会在内存中进行匹配。对于符合页面浏览预算的招聘平台，系统会像之前一样逐页读取数据。小型雇主不会额外增加请求次数。`search: false` 会恢复仅显示页面内容的模式，`max_searches` 会限制每个平台请求的职位名称数量。

```yaml
sources:
  workday:
    search: true
    max_searches: 6
```

若未列出 `boards`，Sweepy 仅在 `sources.seed_lists.enabled` 为 true 时读取种子文件。它先读取最大的职位板，并将列表上限设为 `max_boards`。

每个种子（seed）的名称末尾都会标注其服务的国家；如果雇主通过多个国家的招聘平台进行招聘，则名称后会加上 `ALL`。例如，伦敦的配置文件（profile）会包含英国地区的招聘信息以及全球范围内的招聘信息；柏林的配置文件则会包含德国地区的招聘信息以及全球范围内的招聘信息。目前共有五个全球性的招聘平台正在运行：Maersk、Salesforce、Cisco、Intel 和 PPG，这些平台的招聘信息都来自多个国家。另外还有两个加拿大的招聘平台（Aviva Canada 和 BMO），共同构成了完整的招聘平台列表。在此之前，当非美国的配置文件被查询时，系统会返回 “`load_workday_boards`” 作为提示，表示该平台没有相关招聘信息，因此这些平台在海外地区并未提供任何数据。

```text
maersk.wd3/maersk_Careers   # 1208 postings, logistics, Maersk, ALL
aviva.wd1/External   # 132 postings, insurance, Aviva Canada, CA
```

一些大型招聘平台会一次性显示两千条招聘信息。Sweepy 会在第一次请求时读取该平台的详细信息，并根据配置文件中指定的州来过滤结果，从而只显示该州内的职位。当配置文件覆盖多个州时，`states:` 会覆盖这一规则。

```yaml
sources:
  workday:
    states: ["New York", "New Jersey"]
```

Workday 并不总是会提供具体的城市信息；有些雇主会直接提供站点名称（如 `NYP/Queens Medical Group`）。在这种情况下，Sweepy 会将招聘地点标记为“未知”，并让配置文件中的 `unknown_location` 决定如何处理这些职位（是将其视为该州的职位，还是忽略它们）。

可以通过 `python tools/probe_workday.py "Employer Name"` 添加新的招聘平台；系统会访问该平台的公开接口，并仅在收到响应时才更新种子列表。

种子列表是自动更新的，无需人工维护。`data/sources/workday_candidates.txt` 中保存了 278 家美国雇主的信息，涵盖 17 个行业：其中 64 家属于公共部门（包括公立大学和公共卫生机构），还有 16 家律师事务所和 11 家人才中介公司。系统会对每家雇主进行验证。

```bash
python tools/probe_workday_seeds.py                 # hunt the candidates not yet seeded
python tools/probe_workday_seeds.py --merge         # write the boards that answered
python tools/probe_workday_seeds.py --refresh       # re-count the seeded boards
python tools/probe_workday_seeds.py --refresh --prune --merge   # drop boards that stopped answering
```

大约每十条请求中只有一条是准确的；这反映了获取这些信息的不确定性。因此，如果没有经过验证的招聘数量，相关数据就不会被添加到种子列表中。`--refresh` 会重新读取所有种子文件，因为雇主的招聘情况可能会发生变化，某些租户也可能停止响应。

### <a name="who-a-posting-is-for"></a>这个职位适合哪些人？

`include_remote: true`用于判断某个工作地点是否距离办公室较远，而不是判断该工作地点是否位于另一个大陆上。 任何提到与个人资料所属国家不同的其他国家的帖子，无论该帖子发布在何种工作场所，都不会被匹配到（即这些帖子不会影响到个人资料的评分）。因此，一个位于纽约的个人资料将不再收到评分“`Toronto, Canada (Remote)`”或“`Remote - EMEA`”。 这个国家的起始时间由用户设置的配置文件决定（即从 “`search.country`” 开始）。 作为一段代码（`US`）， 从状态 “`GB`” 开始，系统会通过执行某个操作（用 “`United Kingdom`” 表示）来达到状态 “`GB`”。 否则，这些名称应该来源于各个州；而“美国州”（US state）这个术语本身就意味着“属于美国的”。 如果某个帖子中仅提到了一个著名的外国城市（例如 `Remote, Hamburg, Berlin, München`），那么该城市所属的国家就被视为该帖子的“目标国家”；除非这个名称同时也是一个美国州的名称（在这种情况下，`Berlin, CT` 和 `Toronto, OH` 仍然属于美国）。 如果解析器无法将某个帖子归类到任何国家/地区中，那么这个帖子就会被标记为“无法分类”（即无法被处理）。因为直接删除这些无法分类的帖子会带来实际的工作负担（即需要花费时间和精力来处理这些问题）。

### <a name="disk-footprint"></a>磁盘占用空间

在 Windows 系统上使用 Python 3.13 进行测试/测量。

| 安装 | 磁盘上的包 | 备注 |
|---|---|---|
| 核心组件（`requirements.txt`） | 283 MB | 包含 53 个软件包，例如 pandas、pymupdf 以及 MCP SDK |
| `hirehunt` | +13 MB | 新增了丰富的功能以及 Markdown-it-py 插件。 |
| `openroles` | 文件大小：0.3 MB | 仅包含 Python 标准库内容。 |
| `jobdrop` | 文件大小：406 MB | 主要使用的软件包括：scipy（134 MB）、playwright（113 MB）、tls-client（93 MB）以及 selenium（34 MB） |

完整安装兼容的引擎需要大约 **310 MB** 的空间。如果同时下载浏览器插件 `jobdrop`，总大小将达到约 **716 MB**。

浏览器的二进制文件位于 Python 环境之外，用户首次使用时才会被加载并运行。

- Playwright的Chromium版本大约有**710 MB**（包括Chromium本身及其无头外壳）。
- 一套完整的 Playwright 开发工具包（包含 Firefox 和 WebKit）的体积约为 **1.2 GB**。
- Camoufox 使用 `jobdrop` 作为其隐蔽连接路径；在首次启动时会下载一个已打补丁的 Firefox 浏览器。

Sweepy 可以在无需浏览器的情况下运行所有内置的招聘引擎。核心安装版本占用非常少的空间（即几乎不占用任何存储空间）。

随时列出引擎及其安装状态：

```bash
sweepy --list-engines
```

`openroles` 可以读取您指定的职位板（job boards），并需要提供相关公司的名称。它支持 Workday 等原生招聘平台，且无需任何额外的参数或密钥。

Sweepy 不包含任何付费的招聘引擎；Apify 已被移除——它唯一支持的接口是 LinkedIn，而 JobSpy 本身就已经能够直接读取 LinkedIn 的数据（无需任何额外的密钥或账户信息）。

安装引擎后，它并不会自动启动。你需要通过以下三种方式之一将其添加到配置文件（profile）中：

1. 1. **向导。** 运行 `sweepy`，选择 **Sweepy's Toolbox**，然后选择 **Manage job engines**，再选择 **Choose engines and settings**。已安装的引擎显示 `[installed]` 标签。勾选一个后向导会提示其设置。
2. 2. **修改个人资料：** 先加载个人资料页面，然后在审核界面中选择 **“管理招聘引擎”**（Manage Job Engines）。
3. 3. **命令行。** 在 `--sources` 中输入引擎的名称，并提供其相关设置：

```bash
sweepy --setup --non-interactive --profile profiles/your_profile.yaml \
  --sources jobspy,ats,jobdrop --jobdrop-sites linkedin,indeed,wellfound
```

每条路由在写入文件之前都会验证引擎的设置。如果缺少某些值（例如 `openroles` 公司名称），系统会报错并终止操作，而不会保存有问题的配置文件。

### <a name="choosing-boards"></a>选择职位发布平台

配置向导的页面会列出 Sweepy 可以搜索的所有职位平台，这些平台按照对应的 引擎 进行分类；同时还会显示您输入的位置所对应的国家级职位平台。所有 79 个职位平台（以及该国家的国家级职位平台）都会被集中展示在一个页面上，而不仅仅是最初的 14 个。

| 分组 | 职位板 | 标签 |
|---|---|---|
| `jobspy` (8) | 链接领英（LinkedIn）、Indeed、Glassdoor、ZipRecruiter、Google Jobs、Bayt、Naukri、BDJobs | `built in` |
| `ats` (12) | Greenhouse、Ashby、Lever、Workable、Workday、SmartRecruiters、Personio、Recruitee、Rippling、Built-In-NYC、Computrabajo、各职位招聘平台 | `built in` |
| `free_api` (6) | Remotive、RemoteOK、Arbeitnow、Jobicy、Himalayas、Working Nomads | `built in`；这些服务目前处于关闭状态，直到相关配置完成（即配置文件中指定了数据源的名称）。 |
| `keyed_api` (4) | Adzuna、Jooble、USAJobs、Findwork | `built in`；这些服务在环境变量中设置相应的键值对之前处于关闭状态（即不可用）。 |
| `hirehunt` (12) | 链接领英（LinkedIn）、Indeed、Naukri、Shine、Internshala、Unstop、Google Careers、亚马逊（Amazon）、Meta、苹果（Apple）、Netflix、微软（Microsoft） | `needs download` （安装完成前） |
| `openroles` (4) | Greenhouse、Lever、Ashby、Workday | `needs download`；这些名称需要保留原英文形式（即不进行翻译）。 |
| `jobdrop` (33) | 谷歌（Google）、Wellfound、Workday、iCIMS、Dice、USAJobs、Handshake 等平台 | `needs download`；这些平台与 JobSpy 存在数据冲突。 |

每行显示其引擎和安装状态，例如 `Indeed  [jobspy · built in]` 或 `Wellfound  [jobdrop · needs download]`。全国性职位板出现在其所在国家的 `locale_boards` 分组中（例如伦敦的 `Reed  [national · GB]` 或新加坡的 `MyCareersFuture  [national · SG]`）；新配置会选择其搜索国家可用的职位板。你在做出选择前就能看到标签。勾选来自未本地安装引擎的职位板时，向导会打印安装它的命令。已安装的引擎则显示 `installed`。重新打开已保存的配置时，其当前职位板已处于勾选状态。Sweepy 会在配置中保留来自未安装引擎的职位板，扫描会跳过该引擎并给出警告，直到安装完成。

在 **Sweepy 的工具箱 > 管理招聘引擎 > 选择引擎和设置** 中，选择 `ats` 可打开 ATS（申请跟踪系统）的详细列表以及全国性招聘平台的选项；选择 `free_api` 则会打开公开职位信息的列表。

### <a name="engine-settings"></a>引擎设置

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

旧配置仍可正常工作。`sources.jobspy` 下的职位板布尔值仍可单独开启和关闭各个 JobSpy 职位板。当配置省略 `sources.enabled` 时，Sweepy 运行 JobSpy 并启用服务搜索国家的全国性职位板。雇主 ATS 读取器需要指定的职位板 ID 或显式的 `sources.seed_lists.enabled: true` 选项。

- **描述信息默认会显示在结果中。**评分系统会将招聘信息与您的简历进行匹配。只有在您希望加快扫描速度、接受较低匹配度的结果时，才需要关闭 `fetch_descriptions`（即停止显示描述信息）。
- **LinkedIn在处理每个职位标题时会延迟一秒钟。** JobSpy针对每个职位标题发送一次请求；连续发送请求会触发LinkedIn的限制机制。如果请求被拒绝，该职位将不会被计入扫描结果中。默认情况下，`sources.jobspy.request_delay_seconds`表示不进行重试；`429`表示在大约八秒后尝试再次发送请求。将`rate_limit_retries: 0`设置为“关闭重试”功能，将`rate_limit_backoff_seconds`设置为调整等待时间。
- **Greenhouse会根据请求读取更全面的职位板列表。** 请在`sources.greenhouse.boards`中输入您想要查询的职位板名称；同时将`sources.greenhouse.discovery: broad`设置为“sweep”，以便读取`data/sources/greenhouse_slugs_broad.txt`中包含的619个职位板的完整列表。Sweepy应用程序还会自动添加您个人资料中已指定的职位板。`sources.greenhouse.concurrency`用于设置Sweepy一次读取的职位板数量：在“广域模式”下为20个，其他情况下为1个。由于设计原因，“广域模式”会收到大量404错误响应（共404个）。Sweepy会将错误数量以及前10个职位板的名称汇总在一个警告信息中显示，而不会为每个职位板单独生成一条错误消息。
- **代理设置需根据具体引擎手动启用。**向导会从文件中读取代理配置信息，或允许用户直接输入；在用户输入密码时，系统会隐藏密码内容，并且绝不会显示代理设置的详细内容。由于 `hirehunt` 不支持代理设置，因此当用户通过 Sweepy 配置代理时，系统会发出警告提示。
- **缓存生效时间。** 当使用相同的引擎和设置再次发起查询时，系统会返回一小时前的结果。若需清除缓存，请使用 `cache.enabled: false`；若希望缩短缓存有效期，请使用 `ttl_seconds`。
- **超时会在边界处停止。** Python 无法停止那些已经在库函数调用中阻塞的线程。Sweepy 会停止等待并继续执行后续操作；每个库会自行设置其超时时间（使用 HTTP 标记）。
- **断路器会跳过出现故障的引擎。** 当某个引擎连续出现五次故障后，Sweepy会停止与该引擎的通信（暂停30秒），并在`skipped_sources`中记录这一故障。

### <a name="runtime-at-national-scale"></a>全国范围内的运行时环境

对于招聘网站（Board）的搜索功能，无论用户搜索什么内容，每个雇主都需要支付一次请求费用；因此这种搜索方式能够覆盖更广泛的信息范围。而对于查询引擎（Query Engines）来说，每个职位名称和每个地理位置都需要单独发起一次请求，因此它们只能提供针对特定地区/职位的详细信息。

```yaml
search:
  locations: ["New York, NY", "Newark, NJ", "Elizabeth, NJ"]
  primary_location: "New York, NY"   # optional; defaults to `location`, then the first city
  max_queries: 12
  max_query_pairs: 12                # titles x locations; 0 disables the cap
report:
  max_postings: 300                  # PDF ceiling; 0 = no ceiling
```

- **一个都市会发送到 Indeed、LinkedIn 等。** `primary_location` 选择它，然后 `search.location`，然后 `search.locations` 中的第一个条目，最后是 ZIP。区域筛选仍覆盖你指定的每个城市。
- **邮政编码和半径会覆盖单个城市。** 带有 `radius_miles` 的 `zip` 会扩展到圆圈内的每个城市，旁边的 `location` 也会加入列表。此前，指定 `New York, NY` 和 `11101` 周围 25 英里的配置文件仅按城市筛选，从而漏掉了布鲁克林、皇后区和泽西市；现在它能从 325 个职位中保留 147 个，而不是 77 个。
- **`max_query_pairs`** 用于限制乘法运算的结果范围。每个职位的发布数量（Titles）与所在地区（locations）的乘积必须控制在规定的上限之内。如果一个配置文件中列出了三个大都市，那么每个大都市对应的职位发布数量为 4 个，而不是每个大都市 12 个。
- **PDF 打印顶部卡片，CSV 保留每一行。** `report.max_postings`（默认 300）限定 PDF 绘制所用的集合，`report.max_cards`（默认 24）设定打印的卡片数量。CSV 和 JSON 包含每一行。
- **缓存会自动进行清理。** 每次运行时，系统会删除所有位于 `cache.ttl_seconds` 之后的数据行，并且最多只保留 2,000 条记录。因此，某个用户的全国性配置信息（national profile）无法无限增长文件大小。

### <a name="paid-in-the-currency-you-think-in"></a>用你思考时使用的货币支付

卡片上显示帖子本身的数字，旁边是同一数字换算成你所用货币的金额：

```yaml
report:
  currency_conversion:
    enabled: true      # default
    target: ""         # blank follows the profile's country; or write "USD", "CAD", "EUR"
```

- **转换仅用于展示。** `min_amount`、`max_amount` 和 `currency` 保持职位发布时的原样。转换后的数字写入 `converted_currency`、`converted_min_amount`、`converted_max_amount`、`fx_rate`、`fx_as_of` 和 `converted_comp`，卡片以 `≈ 70K - 81K USD @ 2026-12-08` 打印。
- **它从不丢弃职位。** `min_salary` 仍只比较配置自身货币中的数字，因为过时的汇率会隐藏真实职位。
- **汇率来自 ECB 参考源**，通过 `api.frankfurter.app`：无需密钥、无需账户。结果缓存一天，`data/fx/rates.json` 是已提交的快照，因此离线运行仍可渲染。没有汇率的货币对保留其原始数字，而非显示虚构的数字。

### <a name="searching-board-hosts-with-your-own-api-key"></a>使用你自己的 API 密钥搜索职位板主机

有些职位发布在没有任何 ATS 目录收录的职位板主机上。Sweepy 可以向搜索引擎查询它们：

```yaml
site_search:
  enabled: true        # default; with no stored key the layer does nothing
  provider: brave      # brave, tavily, or searxng
  cadence: weekly      # every_sweep, weekly, or custom
  rotate_days: 7       # used only when cadence is custom
  queries_per_sweep: 0 # 0 means one full pass for the chosen cadence
  cache_hours: 24
```

运行 `Sweepy's Toolbox → Set up API search` 选择提供商，将密钥粘贴到隐藏提示中，让 Sweepy 花费一次实时查询来验证它，然后再存储任何内容。密钥会存入操作系统的密钥存储——Windows 上是 DPAPI，macOS 上是 Keychain，Linux 上是 Secret Service——没有明文回退。配置只记录提供商和频率。`sweepy --forget-search-key` 会删除它，而环境中的 `SWEEPY_BRAVE_KEY`、`SWEEPY_TAVILY_KEY` 或 `SWEEPY_SEARXNG_URL` 优先于存储。

SearXNG 实例不需要密钥，因此其基础 URL 是唯一的凭据，并以 `site_search.base_url` 的形式保留在配置中。Sweepy 调用配置指定的任何提供商，一次扫描、MCP `site_search` 工具和 `engine_catalog` 都读取相同的答案。

成本是设置频率的原因。Brave 每月提供 20 美元额度，Tavily 无需信用卡提供 1,000 个额度，而你自托管的 SearXNG 实例免费应答。`weekly` 每次扫描轮换一个职位板主机，因此每日配置只需为完整一轮查询成本的一小部分付费。


### <a name="outside-the-united-states"></a>美国以外

Sweepy 从内置的地名库读取地名，该库涵盖 244 个国家的 34,255 个城市，另有一张包含 252 个条目及其行政区划的国家表，因此在伦敦编写的配置与在纽约编写的配置行为一致：

```yaml
name: "London Sales"
search:
  titles: ["Account Executive", "Sales Manager"]
  location: "London, UK"       # or "London, ENG, GB"
  radius_km: 40                # kilometres; a US profile uses radius_miles
  country: GB                  # optional: derived from the place otherwise
```

- **无需邮政编码即可使用半径。** 围绕指定城市的 `radius_km` 会扩展到圆圈内的每个城市。`radius_unit` 会覆盖默认单位（美国配置文件默认为英里，其他国家默认为公里）。该扩展会读取 `data/geo/cities.csv`，在代码库中占用 3.2 MB。运行 `python tools/fetch_geo_data.py --all` 可刷新该文件。
- **歧义名称依靠证据，而非猜测。** `Berlin, CT`、`Hamburg, PA` 和 `Toronto, OH` 保持美国。`Berlin, Germany` 和 `Toronto, Canada` 解析到国外。一个可能属于两个国家且没有其他证据的名称会关闭国家门控。职位会保留而不是消失。该空白还会使 Indeed 路由未设置，这意味着扫描会查询美国站点。写入 `London, UK` 或设置 `country: GB` 来路由它，日志会在适用时打印该修复。
- **`min_salary`** 表示配置文件中指定的货币单位。Sweepy 不提供货币兑换功能；如果职位信息的薪资以其他货币显示，也不会因为金额低于最低标准而被忽略（因为过时的汇率可能会掩盖真实的招聘信息）。
- **每个查询都发往该国的 Indeed 站点。** `country: GB` 查询 indeed.co.uk；不会查询美国站点。Indeed 为 252 个国家中的 71 个发布了站点。其余国家，包括多米尼加共和国、老挝、马里和俄罗斯，使用 LinkedIn 和公开远程信息源，报告会指出这一缺口，而不是打印一次空扫描。
- **交接会省略当地不存在的渠道。** 伦敦扫描会链接 `uk.indeed.com` 并丢弃 ZipRecruiter、GovernmentJobs、Snagajob 和 Craigslist，因为 `www.indeed.com` 和 `london.craigslist.org` 都指向北美。在 Indeed 不提供服务的国家，交接块为空，报告会说明原因。
- **Workday的“种子”数据（seed data）可能属于某个特定国家，也可能同时属于多个国家。** 当某个国家的“种子”数据缺失时，系统会读取该国家对应的“种子”数据以及全球通用的“种子”数据（即不针对特定国家的数据）。目前，在46个经过验证的“种子”数据源中，有13个位于美国以外的地区：Maersk、Salesforce、Cisco、Intel、PPG、Mastercard、ASML、Sony、Blackstone和Bain Capital属于多国职位发布平台；Aviva Canada、BMO和CIBC则属于加拿大的职位发布平台。
- **职位名称跟随语言。** 一个行业在其英文规范名称旁带有本地职位名称：英国是 `sales assistant` 和 `staff nurse`，西班牙和拉丁美洲是 `ejecutivo de ventas` 和 `enfermero`，销售还有法语、德语、葡萄牙语和意大利语对应词。提供九种区域设置：`en-GB`、`en-CA`、`es`、`fr`、`de`、`pt`、`it`、`sv` 和 `nl`。`location` 中的国家会选择它们。伦敦配置会请求 `staff nurse`，圣多明各配置会请求 `ejecutivo de ventas`，无需额外设置。本地职位名称会消耗一次请求，因此它有单独的配额：`max_locale_queries`（默认 4）限制发送数量，其余仍能识别职位。设置 `locale` 可覆盖国家，或写入 `title_aliases` 添加行业遗漏的对应词。Sweepy 也会搜索这些。
- **17 个行业使用英式英语，3 个使用加式英语。** 伦敦仓库配置文件现在会搜索 `warehouse operative`、`transport manager` 和 `distribution centre manager`。英国医院会搜索 `healthcare assistant` 和 `carer`。多伦多诊所会搜索 `registered practical nurse`。加式英语有自己的 `en-CA` 块，因为它与美式英语列表共享大多数职位名称。没有 `en-GB` 块的行业会保留标准名称。美国扫描发送的查询与之前完全相同。瑞典语和荷兰语则位于跨越这些市场的四个行业中：计算机与数学、销售、办公与行政支持以及交通运输。

#### <a name="national-boards"></a>全国性的招聘平台

Computrabajo 主要覆盖拉丁美洲地区，因为该平台是该地区用户使用的主要招聘网站。此外，还有一些其他招聘平台也面向全国范围提供服务（这些平台由 Sweepy 负责收录）。每个招聘平台仅服务于一个特定的国家；具体由哪个平台负责处理某个国家的招聘信息，由相应的“国家门控系统”（country gate）来决定。

```yaml
sources:
  locale_boards:
    enabled: true          # off by default; turning it on reads only your country's board
    sites: ["ba"]          # optional; empty means every board that serves your country
    max_searches: 6        # titles asked of the board per sweep
    max_details: 8         # posting pages read per sweep, across every title
```

| 职位板 | 国家 | 访问方式 | 返回内容 |
|---|---|---|---|
| `mcf` MyCareersFuture | 新加坡 | 开放，无需密钥 | 法律强制要求薪资。薪资范围以结构化形式返回，包含地区和发布日期 |
| `ba` Arbeitsagentur Jobsuche | 德国 | 该机构自有 Web 应用发送的客户端密钥 | 德国雇主向该机构报告的职位空缺，职位正文来自详情端点 |
| `mjm:ng` MyJobMag | 尼日利亚 | 开放，无需密钥 | 每页二十张卡片，每个职位页面都会发布一个 schema.org `JobPosting`，包含城市、州和日期 |
| `mjm:ke` MyJobMag | 肯尼亚 | 开放，无需密钥 | 相同的读取器。肯尼亚页面不发布 schema 块。城市来自页面自身的关键信息行 |
| `mjm:za` MyJobMag | 南非 | 开放，无需密钥 | 再次使用相同的读取器，以兰特计价 |
| `cj` CareerJunction | 南非 | 开放，无需密钥 | 每页二十五张卡片，每张都打印兰特范围、城市和发布日期 |
| `tnj` Tanitjobs | 突尼斯 | 开放，无需密钥 | 法语卡片，标明雇主和城市 |
| `jobtech` Arbetsformedlingen | 瑞典 | 开放，无需密钥 | 该机构的公开搜索 API：城镇、职业、薪资类型以及作为结构化字段的职位正文 |
| `reed` Reed | 英国 | 开放，无需密钥 | 每页二十七张卡片，每张都打印薪资范围、城镇和发布者 |
| `jobbank` Job Bank Canada | 加拿大 | 开放，无需密钥 | 联邦职位板，每页二十五张卡片，包含薪资和城镇 |
| `talentca` Talent.com Canada | 加拿大 | 开放，无需密钥 | 每页二十张卡片；薪资范围位于卡片自身的图标标签中 |
| `eluta` Eluta | 加拿大 | 开放，无需密钥 | 每页二十张卡片，每张都打印雇主、城镇和薪资范围。职位板用 `/hr` 打印时薪，用无后缀打印年薪，因此读取器将数量级读作单位 |
| `alberta` Alberta Job Postings | 阿尔伯塔 | 开放，无需密钥 | 省政府职位板，每页五十行。仅限阿尔伯塔：多伦多配置不会读取它。职位板不打印雇主，因为省就是雇主 |
| `bandana` Bandana | 美国 | 开放，无需密钥 | 本地优先的索引。其搜索需要城市中心和边界框，且其行不包含标题，因此读取器每次查询最多读取十二个职位页面。无法定位的城市会返回空结果，而不是来自任何地方的美国结果 |
| `elempleo` Elempleo | 哥伦比亚 | 开放，无需密钥 | 每页二十张卡片，包含雇主和相对发布日期 |
| `empregos` Empregos.com.br | 巴西 | 开放，无需密钥 | 每页二十张卡片，每张都包含雇主 |
| `bayt` Bayt | 阿拉伯联合酋长国 | 开放，无需密钥 | 每页三十张卡片，每张都打印城市、国家和薪资范围 |
| `jbm:gh` Jobberman | 加纳 | 开放，无需密钥 | 每页二十张卡片；徽章行包含城镇、雇佣类型和薪资 |
| `jbm:ng` Jobberman | 尼日利亚 | 开放，无需密钥 | 相同的读取器在尼日利亚主机上运行，以奈拉计价 |
| `jwk` Jobweb Kenya | 肯尼亚 | 开放，无需密钥 | 每页二十四张卡片，包含城镇和日期 |
| `jobswa` Jobs WA | 西澳大利亚 | 开放，无需密钥 | 州政府职位板，仅限西澳。两次请求：页面包含五个隐藏字段，结果以 Turbo Stream 形式返回 |
| `ethical` Ethical Jobs | 澳大利亚 | 开放，无需密钥 | 每页三十张卡片，每张都打印地区、郊区和雇主。全国性非营利职位板，也是唯一覆盖悉尼和墨尔本的可读职位板 |
| `qldjob` SmartJobs Queensland | 昆士兰 | 开放，无需密钥 | 州政府职位板，通过 `in_position` 搜索。仅限公共部门职位：全州只有一个销售职位 |
| `nzgovt` NZ Government Jobs | 新西兰 | 开放，无需密钥 | 公共部门表格，包含雇主、城镇、发布日期、截止日期，以及职位打印时的 NZD 薪资区间。`robots.txt` 允许搜索路径 |

非洲需要在该表中拥有自己的一行，因为该大陆在五十八个国家中只有四个 Indeed 站点。在 2026-12-01 测量，拉各斯扫描在拉各斯找到 28 个职位，而国家职位板返回空；内罗毕扫描在内罗毕找到 13 个职位，而该国根本没有职位板。两个 CSV 的每一行都带有 `MyJobMag`。

二十四个职位板覆盖六大洲。其中二十三个在 2026-12-01 和 2026-12-02 返回了职位；`eluta`、`alberta` 和 `bandana` 在 2026-12-08 返回：

| 大洲 | 职位板 |
|---|---|
| 北美洲 | `jobbank`, `talentca`, `eluta`, `alberta`, `bandana` |
| 南美洲 | `elempleo`、`empregos`，以及 Computrabajo 所覆盖的十八个国家 |
| 欧洲 | `ba`, `jobtech`, `reed` |
| 亚洲地区 | `mcf`, `bayt` |
| 非洲 | `mjm`（三个主办国），`cj`，`tnj`，`jbm:gh`，`jbm:ng`，`jwk` |
| 大洋洲 | `jobswa`, `ethical`, `qldjob`, `nzgovt` |

这个职位板使用自己特有的术语进行信息展示；当职位板的索引格式不常见时，Sweepy会对其进行调整。例如，“Jobs WA”这个职位板会一次匹配一个关键词：在2026年12月1日的查询中，`sales associate`返回了5条职位信息（均为“magistrates”和“assistants”类别），但没有保留任何结果；而`sales`则返回了12条职位信息，并保留了其中2条。现在该职位板正在显示`head_word: true`的内容。Sweepy会请求获取每个职位标题前的关键词，并将重复的职位名称合并为同一个查询结果。此外，Sweepy还会为这些职位类型创建自己的名称（如`retail`、`shop`、`store`、`customer service`），因此`Shop Supervisor`被归类为“sales work”类别。如果某个配置文件（profile）设置了`sources.locale_boards.queries`的值，那么Sweepy会忽略之前的设置，直接显示该配置文件中定义的内容。

某个招聘平台可能会明确说明数据获取所需的时间。例如，Bayt的搜索页面大小为237 KB，从当前网络环境下载需要22秒；因此，之前设置的20秒超时时间在数据返回前就已经到期了。现在Bayt将数据获取时间设置为45秒。在迪拜地区进行的搜索中，原本找不到任何职位信息，但这次找到了27个职位。MyCareersFuture也存在类似的问题：单个搜索结果的大小在135到253 KB之间，下载时间需要8到13秒；20秒的超时设置导致两次搜索都未能完成数据获取。同样，MyCareersFuture也将数据获取时间设置为45秒。如果某个招聘平台使用机器人来处理搜索请求（而非直接返回页面内容），它会显示一个具体的错误信息，而不会简单地报告“市场暂无职位信息”。

一块覆盖了某国部分地区的板块，宣布了自己的状态为 “`regions`”。 `jobswa` 宣布了 `WA` 的存在；`qldjob` 则宣布了 `QLD` 的存在。 因此，对于悉尼或墨尔本的资料来说，这些内容都会被忽略（即不会被读取）；相关资料中根本不会包含关于这些城市的任何信息。 在大门之前…… 一份来自悉尼的报道中包含了三篇来自珀斯的文章。 国家委员会（编号：`ethical`）未指定任何特定地区作为处理对象，而是会回复所有澳大利亚用户的咨询/请求。

澳大利亚是覆盖难度最大的市场，原因在于该市场的招聘信息供应量非常有限（而非信息解析技术本身的问题）。数据统计截至2026年12月1日：使用代理SEEK进行查询时，Indeed、Adzuna、CareerOne、I Work for NSW和Jobs TAS均返回403错误代码；Jora、Workforce Australia和Career VIC在robots.txt文件中禁止了搜索引擎的访问；APS Jobs返回404错误代码；Careerjet虽然显示页面存在，但实际上并未提供任何招聘信息。能够成功获取招聘信息的平台包括：通过JobSpy查询的Indeed数据、Adzuna提供的免费API接口、Jobs WA（用于西澳大利亚公共部门招聘信息）、SmartJobs Queensland（用于昆士兰公共部门招聘信息），以及非营利组织Ethical Jobs。

在每位读者完成搜索后，每个城市的`sales associate`/`sales assistant`次搜索次数均被计入统计结果中。

| 城市 | 来自职位板的职位 | 城市内 | 之前 |
|---|---|---|---|
| 悉尼 | 来自 Ethical Jobs 的职位编号为 13 的招聘信息 | 已查看 9 次 | 0 次互动（如评论或点赞） |
| Melbourne | 来自“Ethical Jobs”网站的 13 条内容（或信息）。 | 3 | 0 |
| 布里斯班 | 来自 Ethical Jobs 的职位 | 1 | 0 |
| 珀斯 | 来自 Ethical Jobs 的 13 个职位，来自 Jobs WA 的 3 个职位 | 2 | 3 |

“Ethical Jobs”这个平台清楚地展示了澳大利亚销售行业的相关信息——具体来说，就是慈善零售领域的工作机会。 这些来自悉尼的帖子（标记为 “`Shop Assistant`”）实际上是由位于布鲁克维尔地区的圣文森特·德保罗组织发布的。 萨里希尔斯（Surry Hills） 格雷斯坦斯（Greystanes）…… 莫斯曼（Mosman）…… 以及北帕拉马塔（North Parramatta）。 此外，在卡林巴（Caringbah）和格莱布（Glebe）地区，还有价格优惠的房源（价格标记为 `Store Manager`）。 位于瑞德尔梅尔的`Inside Sales Representative`…… 以及在帕拉马塔（Parramatta）中扮演的“`Customer Service Sales Specialist`”角色。 该网站的索引系统要求用户查询中包含的所有单词都必须被匹配到相应的结果中：当查询内容为 `sales associate` 时，系统没有找到任何匹配的结果（即返回了 0 个结果）；而当查询内容为 `sales` 时，系统找到了 30 个匹配的结果。 因此，董事会宣布结果为 `head_word: true`；正是通过该“别名列表”（alias list），才能将 `Shop Assistant` 认定为销售工作。

还有两个需要注意的情况：私营零售行业的招聘信息仍可在Indeed网站上找到；Sweepy工具仅通过Indeed获取此类信息（或在使用免费账户后通过Adzuna获取）。此外，SmartJobs Queensland平台仅提供公共部门的销售岗位信息，其数据来源于Ethical Jobs而非政府官方列表。

即使该功能块处于关闭状态，日志也会列出市场对应的职位板：`Locale board MyCareersFuture serves SG; set sources.locale_boards.enabled: true to read it.` 尚未配置职位板的国家/地区会提示一次并继续执行。

在 2026-12-01 测量了六十个职位板，每个大洲十个。大多数被排除，因为拒绝也是一种答案：

| 职位板 | 国家 | 返回内容 |
|---|---|---|
| SEEK, CareerOne | 澳大利亚、新西兰 | 需通过指定的代理机构进行申请（`403`）。实际上，这是一种“机器人防护机制”（即用于阻止未经授权的访问或请求），而非真正的“机器人规则”。 |
| 我在以下公司工作：新南威尔士州政府（New South Wales Government）、OCC Mundial、Catho、Pracuj.pl、CV-Library、TopCV、Monster、Snagajob 以及 CareerBuilder。 | 澳大利亚、墨西哥、巴西、波兰、英国、越南、美国 | `403` |
| JobStreet、JobsDB | 菲律宾、马来西亚、泰国、印度尼西亚、香港 | 根据实际情况选择使用 `403` 或 `404` 来表示所属国家/地区。SEEK 表示该平台的所有者。 |
| Dice、USAJOBS、HelloWork、GaijinPot | 美国、法国、日本 | `robots.txt`：禁止使用该搜索路径。 |
| Totaljobs, IrishJobs, Eluta | 英国、爱尔兰、加拿大 | 可能因读取超时或TLS连接问题导致数据无法获取。 |
| Jobindex | 丹麦 | 该平台在浏览器中显示为空列表；无任何职位信息。 |
| Bumeran, Zonajobs, Laborum, Aptitus, Vagas.com.br | 墨西哥、阿根廷、智利、秘鲁、巴西 | 该平台为空壳网站，无职位信息。 |
| APS Jobs | 澳大利亚 | `404`。该网站的站点地图列出了所有页面的链接，而非具体的职位信息。 |
| Careerjet | 澳大利亚 | `200` | 该页面上没有任何招聘信息。
| Talent.com Canada, Tanqeeb, AllJobs | 加拿大、埃及、以色列 | 显示的职位数量少于5个，且列表经过客户端过滤。 |
| hh.ru | Russia, Kazakhstan, Belarus, Uzbekistan | `403 forbidden` on `/vacancies` for every user agent, including a declared crawler. The site made an access decision, not a parsing error |
| JustJoin.it | 波兰 | 当选择 “`/api/offers`” 时，系统返回 404 错误；当选择 “JSON” 时，对应的 API 已被迁移（即位置发生了变化）。 |
| 英国公务员招聘信息 | 英国 | `<title>Quick Check Needed</title>` 机器人挑战赛 |
| NEOGOV / GovernmentJobs | 美国、加拿大 | `robots.txt` 禁止所有未授权的爬虫访问整个网站。 |
| Wuzzuf, Emploi.ma | 埃及, 摩洛哥 | Cloudflare `<title>Just a moment...</title>` |
| 招聘 | 摩洛哥 | （仅包含占位符 `403 access denied`） |
| PNet | 南非 | 在TLS握手过程中，连接被重置了。 |
| BrighterMonday | 肯尼亚、乌干达 | 一个不包含任何嵌入式数据的JavaScript列表 |
| BrighterMonday TZ | 坦桑尼亚 | 该域名现已重定向至一家招聘机构，而非职位发布平台。 |

ReliefWeb运营着一个API，该API负责将非政府组织（NGO）和联合国提供的援助信息传递到非洲所有国家。这可以说是ReliefWeb迄今为止所做的最具有影响力的扩展（即：此次API的推出使得其服务覆盖范围达到了前所未有的广度）。 它关闭了编号为`v1`的设备；编号为`v2`的设备拒绝了未经注册的请求（即来自编号为`appname`的设备的请求）；而编号为`You are not using an approved appname. Kindly request an appname from ReliefWeb`的设备则正常运行。 注册是免费的，并且所有注册信息都会被记录在案；因此，这应该被视为一个需要完成的步骤，而不是需要绕过的障碍。

Adzuna现已覆盖19个国家，用户只需使用一个免费密钥即可访问这些国家的服务。适配器现在会直接从相应国家的数据库中获取配置信息（profile data），而非美国的数据库。这些国家包括：奥地利、澳大利亚、比利时、巴西、加拿大、瑞士、德国、西班牙、法国、英国、印度、意大利、墨西哥、荷兰、新西兰、波兰、新加坡、南非和美国。如果某个国家不在这个列表中，系统将无法提供该国的服务，并会显示提示信息`no site for NG`，而不会尝试从美国数据库中获取数据。

### <a name="reported-postings"></a>已发布的职位信息

Sweepy 记录它报告的每个职位，并在下次扫描时跳过同一职位。Sweepy 将记录存储在 `~/.sweepy/history.db` 中，按配置限定范围。设置 `SWEEPY_HISTORY_PATH` 可将其存储到别处。向导的 **Sweep Settings** 屏幕提供开关和保留窗口。

```yaml
history:
  enabled: true
  retention_days: 4   # 0 reports every posting on every run
  match: url+role     # url (strict) or url+role (default)
  path: null          # null uses ~/.sweepy/history.db
```

- **保留策略（Retention）是一种重新发布的机制。** Sweepy 会暂时隐藏某条招聘信息，直到满足特定条件（由 `retention_days` 标记），之后才会再次将其显示出来。处于“持续活跃”状态的招聘信息最多每四天更新一次。
- **匹配规则较为宽松（默认情况下）：** Sweepy 在去除跟踪参数和路径片段后，会对比URL的规范形式。如果无法通过URL匹配，则会依据职位的标题、公司名称和地点来进行判断；因此，如果在其他职位板上重新发布相同的信息，仍会被视为同一个职位。若希望强制要求URL必须完全匹配，请将`match: url`的值设置为“true”。
- **仅统计有效的职位发布。** 一个职位发布只有在其URL通过验证后才会被记录在历史数据中。过期的链接永远不会从系统中消失。
- **使用 MCP（Media Control Protocol）进行呼叫的用户会获得相同的默认设置。** 根据`run_sweep`、`previously_seen_count`和`new_count`的报告可知这一点。 点击 `include_seen=true` 可查看之前的帖子；点击 `clear_history` 可将它们从记忆中删除。 `create_profile` 接受`history_config`。

### <a name="shift-schedule-and-credential-filters"></a>移动（Shift）、调度（Schedule）以及凭证（Credential）过滤器

搜索标题会显示职位板上的所有职位信息。通过四个`search`设置，可以根据职位描述的内容来筛选结果。Sweepy会读取职位的标题和正文内容；如果职位描述中没有任何相关信息，该职位也会被保留在搜索结果中。

```yaml
search:
  shifts: [first, second]           # allowed shifts; others drop
  schedules: [full-time]            # commitment pattern; never trips the shift filter
  credentials_required: [forklift]  # keep only postings that name one of these
  credentials_excluded: [CDL-A]     # drop postings that name one of these
```

- **班次名称匹配职位使用的词语。** `first`、`1st`、`day`、`second`、`2nd`、`afternoon`、`swing`、`evening`、`third`、`3rd`、`night`、`overnight` 和 `graveyard` 各自解析为一个班次。当职位将该词与班次配对时（`rotating shifts`、`on-call rotation`），`rotating` 和 `on-call` 也计入。
- **班次和日程回答不同的问题。** `shifts` 决定一天中的时间。`schedules` 决定投入程度：`full-time`、`part-time`、`weekend`、`seasonal`。无论你在哪里写入，标记都会落在自己的轴上，因此写着 `full-time` 的职位永远不会触发班次筛选。
- **沉默会保留职位。** 未指明班次的职位会保留在报告中。只有当职位指明你列表之外的班次时，Sweepy 才会丢弃它。
- **`credentials_required`** 表示“包含任意一个”。当职位发布（posting）的标题或内容中至少包含列表中的一个关键词时，该职位发布就会被保留。
- **一个会清除无效数据的过滤器**：你永远不会从自己的过滤器中收到空报告。Sweepy 会记录所有职位信息，并保留所有有效的职位发布内容。
- **计数保持可见。** Sweepy 记录每个筛选器移除了什么，将同一行写入 PDF，并用 `kind: filter` 将条目记录到 `skipped_sources` 中。

2026-12-01 在来自六个公开信息源的 **522 个实时职位**上测量：`shifts: [first, second]` 移除了 **9** 个。同一筛选器的单轴版本移除了 **101** 个，因为 82 个职位只写了 `full-time`，没有其他内容。`credentials_excluded: [CDL]` 没有移除 522 个中的任何一个，这正是远程工程信息源应有的样子。

### <a name="channels-sweepy-leaves-to-you"></a>Sweepy 将这些渠道留给你处理

Indeed、ZipRecruiter、GovernmentJobs、Snagajob 和 Craigslist 拒绝自动读取。Sweepy 不与它们对抗。它会构建一个人会落到的搜索 URL，包含你的职位名称、位置和半径，然后在扫描后打印一个 **Search these yourself** 块，并在 PDF 中将其作为可点击链接重复。`run_sweep` 在 `handoff` 下返回相同的列表。

```yaml
report:
  handoff: true        # false omits the block
  handoff_titles: 2    # links per channel, taken from the top of your title list
```

Indeed 会根据用户的位置信息显示相应的招聘范围（即半径范围）；Craigslist 则会使用城市名称作为子域名来标识招聘信息。因此，当用户的地理位置仅提供邮政编码时，Sweepy 会自动跳过 Craigslist 的招聘信息。

### <a name="adding-another-engine"></a>添加另一个引擎

1. 创建 `engine/adapters/<name>_adapter.py` 并将其作为 `ScraperAdapter` 的子类。
2. 设置 `name`，以及三个 `supports_*` 标志、`default_concurrency` 和 `library`。
3. 输入 “3. Write `preflight()`” 用于检查配置；输入 “`scrape()`” 用于返回一个 DataFrame。
4. 将第4条内容注册到`engine/adapters/__init__.py`中。
5. 5. 在 `engine/engines.py` 中对该工具进行详细描述，以便向导能够展示并安装它。
6. 在`engine/sweep_config.py`中添加一个配置块（config block），并在`engine/config.py`中为`_ENGINE_PROMPTS`添加一个提示（prompt）。
7. 将该软件包添加到 `requirements-engines.txt` 中，并将其作为 pyproject 的附加组件（extras）进行管理。
8. 首先单独测试适配器（adapter）的功能，然后在执行扫描（sweep）操作时单独启用该适配器。

编排器处理其余部分。它按名称分派并强制执行超时。任何返回的帧都会被规范化。

## <a name="sectors"></a>行业/领域

并非所有人都会根据职位名称来搜索招聘信息。仓库主管可能了解该职位的具体工作内容，但不知道该职位的正式名称；使用“warehouse manager”作为搜索关键词会遗漏相关的职位信息（即`distribution center manager`、`fulfillment supervisor`和`receiving manager`）。通常，招聘平台会自动填充职位名称列表。

```bash
sweepy --profile profiles/warehouse_ops.yaml         # ships with sector 53
sweepy --profile profiles/my_search.yaml --sector 53 # add a sector to your own profile
sweepy --profile profiles/my_search.yaml --sector 53,43   # stack two
sweepy --profile profiles/my_search.yaml --sector all     # the whole catalogue
```

或在配置中：

```yaml
search:
  sectors: ["53"]
  max_queries: 12
```

该目录涵盖了所有23个SOC（Security Operations Center）主要分类，每个分类对应一个文件（文件名以`data/sectors/`开头）。每个文件包含以下内容：可供搜索的标题、用于扩大匹配范围的别名、需要排除的标题，以及该分类所使用的凭证（credentials）和轮班（shifts）信息。

| 代码 | 行业 | 覆盖率 |
|---|---|---|
| 11 | 管理 | 高 |
| 13 | 商业和金融运营 | 高 |
| 15 | 计算机和数学 | 高 |
| 17 | 建筑和工程 | 中 |
| 19 | 生命、物理和社会科学 | 中 |
| 21 | 社区和社会服务 | 中 |
| 23 | 法律 | 低 |
| 25 | 教育指导和图书馆 | 中 |
| 27 | 艺术、设计、娱乐、体育和媒体 | 高 |
| 29 | 医疗从业者与技术 | 高 |
| 31 | 医疗支持 | 高 |
| 33 | 保护性服务 | 中 |
| 35 | 食品准备与服务相关 | 高 |
| 37 | 建筑与场地清洁维护 | 中 |
| 39 | 个人护理与服务 | 中 |
| 41 | 销售及相关 | 高 |
| 43 | 办公室与行政支持 | 高 |
| 45 | 农业、渔业与林业 | 低 |
| 47 | 建筑与采掘 | 低 |
| 49 | 安装、维护与维修 | 中 |
| 51 | 生产 | 中 |
| 53 | 运输与物料搬运 | 高 |
| 55 | 军事专属 | 低 |

**两个列表，一个费用。** 每个行业（sector）包含两个列表：一个是用于搜索的简短职位列表，另一个仅用于识别职位信息的详细列表。例如，行业53会发送7个查询请求，并能识别37个职位名称；整个职位目录则会发送190个查询请求，能识别1,005个职位名称。只有用于搜索的职位列表才会按每个职位名称和每个地点计费，因此`search.max_queries`默认将每个位置的搜索请求数量限制为12个。

**排除项可确保扩展后的集合准确。** “Manager”加上宽泛的别名列表会拖入其他各种类型的经理。因此，行业 53 排除了 `product manager`、`project manager`、`account manager` 以及其他七个职位。当您叠加多个行业时，如果任何选定的行业需要某个职位名称，该排除项将被取消：53 排除了 `case manager`，而 21 需要它，因此 53 + 21 的组合会保留该职位。

**覆盖标签名副其实。** `high` 表示该领域在 Sweepy 可读取的职位板上发布职位。`low` 表示大部分招聘发生在没有公开职位列表的地方。结果稀少描述的是渠道，而非市场。运行日志会在扫描开始前打印标签并列出稀少的行业。

### <a name="build-a-field-profile-in-minutes"></a>在几分钟内创建一个字段配置文件

过去，创建一个新的招聘平台通常需要大约一小时的时间，但其中几乎没有任何时间用于实际编写代码。大部分时间都花在了两项任务上：一是确认哪些招聘网站仍在接收新职位信息；二是浏览搜索结果页面，以确保职位标题的显示是正确的。`tools/make_sector_profile.py`这个工具可以同时完成这两项任务。

```bash
python tools/make_sector_profile.py --sector 29 --name "Healthcare" \
  --location "New York, NY" --zip 10029 --radius 20 \
  --companies "Mount Sinai" "Northwell Health" \
  --workday cigna.wd5/cignacareers \
  --out profiles/healthcare.yaml --verify
```

它的工作流程，按顺序如下：

1. 1. 读取行业文件中的搜索标题、已识别的别名、排除项、资质要求和班次。
2. 2. 并行地将每个 `--companies` 名称与公开的职位发布系统（ATS）的接口进行匹配；仅保留那些返回至少一条职位信息的职位板。没有职位板的公司会被标记为“未找到”，并直接被排除在结果之外，绝不会被错误地列为候选选项。
3. 3. 接受那些已经被你验证为有效的（标记为 `--workday`）的电路板，并拒绝那些不符合要求的（标记为 `tools/probe_workday.py`）电路板；同时，也会拒绝任何不属于类型 `tenant.wdN/Site` 的电路板。
4. 4. 编写一个带有注释的个人资料页面，其格式与 `profiles/warehouse_ops.yaml`（即行业搜索模块）相同：个人资料中的认证信息显示为 `must_have_skills`；所有已验证的任职经历也会被列出；同时，所有尚未添加任何任职经历的平台也会被显示出来（这些平台不会产生任何请求）。
5. 使用 `--verify` 时，系统会遍历所有经过验证的职位板（boarding platforms），并打印出匹配的职位信息、相关雇主的信息，以及这些职位在各个平台上的分布情况；同时还会显示是否有任何被排除的职位标题出现在结果中。如果某个职位板未被验证，程序将仅使用 JobSpy 进行搜索，并会在输出中明确说明这一点（即显示 `1`）。


## <a name="connect-to-antigravity"></a>连接到 Antigravity

Sweepy 是在 Antigravity 桌面应用程序中运行的功能，它由两部分组成：MCP 服务器提供搜索工具，而 `/sweepy` 这个快捷键则用于启动聊天功能。

**咨询客服人员。** 打开 Antigravity 应用程序，开始聊天，并发送以下提示：

> 请为我设置 Sweepy。注册其本地的 MCP 服务器（使用路径 `python <PATH_TO_SWEEPY>/server.py`），并安装来自 `<PATH_TO_SWEEPY>/skills/sweepy` 的相关技能/组件。

Antigravity会生成配置文件，并将这些技能文件上传到您的设备上。

**手动设置。** 按顺序执行以下步骤。

1. **添加 MCP 服务器。** 打开 **设置**（齿轮图标）> **MCP 服务器**，然后添加一个名为 `sweepy` 的服务器。将命令设置为 `python`，参数设置为 `["<PATH_TO_SWEEPY>/server.py"]`。
2. **安装该技能。** 在 Windows 上，打开您的 “skills” 文件夹（路径为 `%USERPROFILE%\.gemini\config\skills`）；在 macOS 上，打开该文件夹（路径为 `~/.gemini/config/skills`）。将文件夹 `sweepy` 从文件夹 `skills/sweepy` 复制到该文件夹中，然后重启 Antigravity。
3. 3. **执行搜索。** 在聊天框中输入 `/sweepy`。若需用更清晰的语言表达请求，可发送如下内容：*“根据我位于 `C:/path/to/resume.pdf` 的简历创建一个个人资料，并执行我的首次职位搜索（针对远程技术写作岗位）。”*

Antigravity 使用与其它主机相同的 MCP（MyCareerPlatform）工具。关于 MCP 的集成信息，请参阅 [MCP 集成](https://pvega62.github.io/software/zh/docs/sweepy/reference/mcp-integration) 页面，该页面涵盖了 Claude Desktop、VS Code 以及所有 MCP 工具的详细列表。

### <a name="guided-setup-over-mcp"></a>通过 MCP 进行引导式设置

管理员的面试流程可以通过该工具实现。`profile_interview_questions`会返回面试中提出的全部17个问题，每个问题都包含其编号、对应的配置字段、是否为必填项以及该字段在用户已保存的配置文件中的默认值。需要逐个向用户展示这些问题，并将用户的回答按照问题编号传递给`create_profile_from_interview`。该工具会验证所有答案，解析用户的简历文件路径，并将处理后的信息写入到配置文件中（即YAML所指定的位置），这样在管理员的界面中就能看到基于聊天记录生成的完整配置文件了。若需要更新已保存的配置文件，请使用`profile_path`：未填写的答案会保留原有的值；而面试中未涉及的部分则保持不变。

`create_profile` 会跳转到向导的其余界面。`boards` 从选择器中获取每个引擎对应的职位信息（包括 `locale_boards`、`free_api` 和 `keyed_api`）。`custom_platforms` 负责编写数据聚合脚本；`export_formats` 和 `output_dir` 设置数据导出格式；`timezone` 为报告文件命名；`report_config` 设置报告的显示样式及卡片数量；`debug` 启用日志记录功能。`sources_config` 仍然保留与引擎相关的设置，例如代理设置、数据来源提供商以及 Workday 系统的相关参数。

`engine_catalog` 提供了特工选择发动机所需的全部信息，但并不会替特工做出任何决定（即不会替特工选择具体的发动机）。 该列表详细列出了每一台发动机的安装状态、性能参数、飞行前的检测结果（即是否存在任何问题），以及它们被安装在哪些飞机上。 该列表还列出了所有负责特定地区（国家或州）的本地化管理委员会，以及每位母语读者为所对应国家/地区保存的“种子值”（seed value）。 该服务提供商会明确说明其服务覆盖的国家范围；同时，还会在相应国家名称后标注 “`serves_country`”（表示该服务不适用于该国家）。因此，代理人员可以清楚地了解到：Adzuna 的服务覆盖 19 个市场，而 USAJobs 仅在美国提供相关服务。 该电话报告的内容，其实与个人资料（profile）中已记录的信息相同（即个人资料中已经包含的相关信息）。 传递值 `profile_path`，从而根据该配置文件确定国家（country）和行政区划（subdivision）的相关信息。 或者，在任何配置文件（profile）被创建之前，系统会先处理输入值 `location` 和 `country`。 `configure_engines` 表示代理的选择；`engines` 用于替换 `sources.enabled`；`boards` 用于接收用户的输入（即用户的“选择”）；`locale_sites` 在确认每个国家对应的国家信息板（national board）符合用户的需求后，会激活这些信息板。 `dry_run` 表示该计划无需任何书面记录即可被验证为有效（即：该计划的可行性无需通过书面文件来证明）。 `create_profile` 接收相同的参数 `engines` 和 `locale_sites`。 一名代理人仅通过一次通话，就根据自己的判断来创建一个客户档案（即客户的详细信息）。

## <a name="agent-judgment"></a>代理的判断

Sweepy 根据职位描述中使用的词汇量来对职位进行评分，这个评分过程不涉及任何模型或网络技术的使用。相同的输入会得到相同的评分结果，该评分主要考察职位描述的用词是否恰当、是否清晰易懂。MCP 服务器将代理（agent）的评估结果视为预期的处理方式（即按照既定的规则进行处理）。

`run_sweep` 并不直接调用某个模型；它返回 `assessment_mode: "agent"`、`assessment_required: true` 和 `assessed_count: 0`。工作流程随后继续进行：`get_jobs`（针对每个职位独立评估候选人的简历），`submit_judgments` 和 `render_report`。所有评估结果都记录在同一个 `judgments` 列表中，以便一次性完成对 24 个职位的评估。已评估的职位会显示在 `NN% MATCH` 中，未评估的职位则保留在 `NN% KEYWORD OVERLAP` 中。

当输入 `get_jobs` 时，系统会返回 `resume_documents`，并同时提供每份简历中所有工作经历（即 “resume track”）的详细解析内容。 请对这段文本进行评估，而不是对个人资料中的 “`must_have_skills`” 和 “`synonyms`” 这些字段进行评估；因为这些字段只是用于完成关键词匹配的简单处理过程（即“确定性关键词匹配”）。 请像招聘人员一样阅读这份文档：注意那些可以迁移（即在其他工作中也能使用的）技能；每个项目/任务所涉及的范围、完成这些项目所需的经验水平；所使用的工具，以及这些项目/任务所带来的实际成果。 那么，就按照该职位申请跟踪系统（applicant tracking system）所规定的方式来给这个申请者打分吧。 解析器在标准的“经验”（Experience）或“技能”（Skills）部分中找到的任何内容，都可以被视为证据。 表格、页眉、页脚、图片或双列侧边栏中的相同文本内容很可能根本不会被用户看到（即用户根本无法接触到这些内容），因此这些文本在“信息传递”方面的重要性相对较低（或者说，这些文本对用户来说“没有实际价值”）。 当申请页面的 URL 显示出 ATS（Application Tracking System）的相关信息时，Sweepy 会自动将该系统命名为 “ATS”；同时，这些判断记录也反映了解析器在处理这些数据时会丢失哪些信息（即解析器无法正确解析或理解的数据）。

`match_pct` 衡量资质，因此就业安排因素不纳入其中。兼职时长、合同状态和地点属于 `concerns`。候选人能胜任的职位只有在技能或经验与职位所述要求不符时才会失分。这样排名衡量的是匹配度而非可用性。

需要全面评估该招聘案例的各个方面。`alignment`部分列出了候选人最符合职位要求的方面（即最有力的证据）；`concerns`部分则指出了对候选人不利的情况，例如缺乏某些资格条件、工作经历存在空白期、工作时间不固定、合同期限不符合要求、需要搬迁，或者薪资低于最低标准等。这些信息会以一对的形式在同一行中列出（位于“要求”部分下方）。在CSV文件中，这些信息会被存储在`concerns`列中。此外，系统还会根据职位发布的关键词（从`concerns`部分获取），补充简历中缺失的信息。

`submit_judgments` 也可以接受 `portfolio_highlight` 的输入。请将作品集中的相关文件传递给该职位申请流程；系统会以 **高亮显示** 的方式展示这些文件。如果未提交任何高亮文件，系统会列出 Sweepy 找到的所有作品集文件。

## <a name="portfolio-support"></a>作品集支持

Sweepy 会在每次扫描时读取用户的作品集（portfolio），并将其中的各个项目显示在相应的卡片上。在生成用户配置文件（profile）之前，Sweepy 会先收集这些作品集信息。用户可以提供一个在线 URL，或者提供本地的文件（文件路径格式为 `.pdf`、`.docx`、`.md`、`.txt` 或 `.html`）。当用户申请多个职位系列时，需要为每个简历（resume）分别提供相应的信息。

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

Sweepy 会抓取在线作品集以读取其标题和链接。当页面阻止请求时，卡片保留链接并跳过作品列表。PDF 卡片显示作品集及其作品。CSV 和 JSON 导出会添加 `portfolio_url`、`portfolio_pieces` 和 `portfolio_highlight`。

要将作品集附加到已保存的配置，请从 MCP 调用 `set_portfolio` 或回答向导的作品集步骤。无头设置接受 `--portfolio` 和 `--portfolio-track`。

`render_report` 接受一个 `playbook` 参数用于收尾策略框。请写纯文本。Sweepy 会转义 & 符号并将换行符转换为换行。`**bold**` 渲染为粗体文本，尖括号变为纯文本。Sweepy 将策略手册与会话一起存储，后续渲染会复用它而非生成的版本。开始新的扫描会清除它。

在 `agent` 模式下，`render_report` 拒绝构建混合报告。它会返回一个错误，列出未评估的职位 ID。助手读取该列表并为缺失的 ID 提交判断。希望仅基于关键词报告的配置设置 `report.assessment: "keyword"`。命令行运行也会报告关键词重叠，因为没有代理提供判断。当门控必须应用于每个配置以及 `export_report` 时，设置 `SWEEPY_REQUIRE_JUDGMENTS=1`。

实时扫描会抓取职位板一分钟或更长时间。MCP 服务器在后台运行它。`run_sweep` 最多等待 45 秒，然后返回带有 `job_id` 的 `sweep_status: "running"`。轮询 `get_sweep_status` 直到它报告 `completed`。如果客户端断开连接，扫描会继续运行。对于工具超时更严格的宿主，设置 `SWEEPY_MCP_WAIT_SECONDS` 以缩短等待时间。

- 通过 MCP 创建的配置使用内置引擎以及通过默认配置检查的已安装可选引擎。
- 提供 `sources_config` 以显式选择引擎。
- OpenRoles 需要每家公司的 slug。

助手可以使用其搜索工具验证结果并填补空白。它应对照雇主招聘页面检查跳过的来源和职位。它应添加已验证的遗漏项，并将无法访问的职位列表标记为未验证。当无法确认完整覆盖时，它必须予以披露。

阅读 [MCP 集成](https://pvega62.github.io/software/zh/docs/sweepy/reference/mcp-integration) 了解设置步骤。

每个 MCP 工具都会发布只读、破坏性、幂等和开放世界提示。兼容的宿主在调用工具前会读取这些提示。

## <a name="before-you-upload-your-resume"></a>上传简历之前

你的布局决定了 Sweepy 能读取多少文本。双栏设计、表格或扫描页面会打乱引擎读取的文本并降低你的分数。一栏干净的真实文本提取最可靠，申请人跟踪系统也以同样的方式读取它。

在首次扫描前阅读 [简历格式提示](https://pvega62.github.io/software/zh/docs/sweepy/guides/resume-tips)。

## <a name="documentation"></a>文档

### <a name="getting-started"></a>入门

- [简介](https://pvega62.github.io/software/zh/docs/sweepy/intro)
- [安装](https://pvega62.github.io/software/zh/docs/sweepy/installation)
- [配置](https://pvega62.github.io/software/zh/docs/sweepy/setup)
- [运行首次扫描](https://pvega62.github.io/software/zh/docs/sweepy/first-sweep)
- [理解你的结果](https://pvega62.github.io/software/zh/docs/sweepy/understanding-results)
- [区域设置注意事项](https://pvega62.github.io/software/zh/docs/sweepy/locale-caveats)

### <a name="resumes-and-match-scores"></a>简历与匹配分数

- [简历格式提示](https://pvega62.github.io/software/zh/docs/sweepy/guides/resume-tips)
- [评分与限制](https://pvega62.github.io/software/zh/docs/sweepy/guides/scoring-and-limits)

### <a name="command-and-configuration-reference"></a>命令与配置参考

- [命令与标志](https://pvega62.github.io/software/zh/docs/sweepy/reference/cli-reference)
- [配置参考](https://pvega62.github.io/software/zh/docs/sweepy/reference/configuration-reference)
- [职位来源与平台](https://pvega62.github.io/software/zh/docs/sweepy/reference/sources-and-platforms)
- [行业](https://pvega62.github.io/software/zh/docs/sweepy/reference/sectors)
- [MCP 集成](https://pvega62.github.io/software/zh/docs/sweepy/reference/mcp-integration)
- [MCP 工具参考](https://pvega62.github.io/software/zh/docs/sweepy/reference/mcp-tool-reference)
- [开发者参考](https://pvega62.github.io/software/zh/docs/sweepy/reference/developer-reference)

## <a name="legal-and-responsible-use"></a>法律与负责任使用

Sweepy 抓取公开职位板和职位板 API。抓取可能违反某些平台的服务条款。在依赖该工具之前，请审阅这些条款。

- 将其用于**个人求职**。不要用于批量收集或再分发。
- 遵守速率限制。Sweepy 发送礼貌的 User-Agent 并在请求之间设置短暂延迟。使用 `SWEEPY_SOURCE_DELAY` 环境变量提高延迟。
- Sweepy 不提供法律建议。

抓取通过 [`python-jobspy`](https://github.com/Bunsly/JobSpy) 运行，当你安装它们时，还通过 [`hirehunt`](https://pypi.org/project/hirehunt/)、[`openroles`](https://pypi.org/project/openroles/) 和 [`jobdrop`](https://pypi.org/project/jobdrop/) 运行。每个项目发布自己的使用说明。抓取 Google Jobs、LinkedIn、Indeed 和 Glassdoor 可能违反这些平台的服务条款。通过付费代理或托管执行器路由请求改变的是谁发送请求，而非平台是否允许。

## <a name="license"></a>许可证

Sweepy 在 [MIT 许可证](../LICENSE) 下发布。
