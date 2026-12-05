                                  ████  █   █  ████  ████  ████  █   █
                                  █     █   █  █     █     █  █  █   █
                                  ████  █ █ █  ███   ███   ████   █ █ 
                                    █  ██ ██  █     █     █       █  
                                  ████  █   █  ████  ████  █       █  
<h1 align="center">Sweepy: 一款支持多引擎搜索和评分的求职工具。</h1>

<p align="center">
  <strong>Search smarter, better, faster, stronger: 提供更智能、更高效、更快捷的搜索体验。</strong><br>
同时在多个招聘平台上进行数据抓取；自动对求职者的简历进行评分，并生成排名报告。
</p>

<p align="center">
  <a href="https://github.com/pvega62/sweepy/actions"><img src="https://github.com/pvega62/sweepy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white" alt="Python 3.10 或更高版本"></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT 许可证"></a>
  <a href="https://m8ven.ai/mcp/pvega62-sweepy-07ewva?s=readme"><img src="https://m8ven.ai/badge/mcp/pvega62-sweepy-07ewva?v=a2ea0bac35a4ed6e7512771f55ab2271" alt="M8ven Score"></a>
</p>

<p align="center">
  <a href="#quick-start"><strong>Quick start: 简单快速的上手流程。</strong></a> ·
  <a href="#features">Features: 丰富的功能模块。</a> ·
  <a href="#job-engines">招聘引擎（Job engines）</a> ·
  <a href="#portfolio-support">作品集支持（Portfolio support）</a> ·
  <a href="#documentation">文档编制（Documentation）</a> ·
  <a href="https://github.com/pvega62/sweepy/issues/new">报告问题（Report an issue）</a>
</p>

<p align="center">
  <a href="../README.md">English</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ja.md">日本語</a> · <a href="README.ar.md">العربية</a> · <strong>简体中文</strong>
</p>

---

Sweepy 是一款免费工具，它能搜索招聘网站，并根据求职者的简历对每个职位信息进行评分。该工具会读取企业的官网和招聘平台的信息，过滤掉重复或过期的职位信息，最后生成一份排名报告。用户可以在不修改个人资料的情况下关闭重复检查功能。设置向导提供了搜索入口、个人资料配置、搜索参数调整等功能，以及用于管理数据采集工具（如引擎和数据聚合器）的界面。

> > 请参阅 **[CHANGELOG.md](../CHANGELOG.md)** 以获取当前版本及发布历史信息。

## <a name="features"></a>主要功能

- **同时搜索多个平台。** 该工具会从 Greenhouse、Ashby、Lever、Workable、Workday、SmartRecruiters、Personio、Rippling、Built In NYC 等平台收集职位信息，以及新加坡、德国、瑞典、英国、加拿大、哥伦比亚、巴西、阿拉伯联合酋长国、尼日利亚、加纳、肯尼亚、南非、突尼斯、澳大利亚和新西兰等国家的职位板。使用该工具无需注册账户、API 密钥或支付费用。
- **根据指定区域进行搜索。** 您可以输入城市名称、州名、地点列表或邮政编码及半径范围；系统会自动排除位于该范围之外的职位信息，并显示被排除的职位数量。默认情况下，搜索范围覆盖全国。
- **适用于美国以外的地区。** GeoNames地名录中列出的任何国家均适用（标记为`London, UK`、`Santo Domingo, Dominican Republic`、`Kowloon, Hong Kong`、`Timbuktu, Mali`）。查询范围以公里为单位；如果使用邮政编码（ZIP），则该查询将针对相应国家的Indeed网站进行。有关Indeed支持的国家列表，请参阅[美国以外的地区](#outside-the-united-states)；如需了解在海外填写个人资料时需要调整的内容，请阅读[地区设置说明](https://pvega62.github.io/software/zh/docs/sweepy/locale-caveats)。
- **填写该字段的标题列表。** `search.sectors` 包含了 23 个 SOC（Security Operations Center）主要组中的任意一个；Sweepy 会搜索该字段中的所有标题，并识别其中的角色名称。Sector 53 发送 7 条查询，能识别出 37 个角色；整个目录则发送 190 条查询，能识别出 1,005 个角色。
- 当某个职位发布平台（board）出现故障时，系统仍会继续运行。每个处理请求的引擎（engine）都有相应的超时机制和故障保护机制；即使某个引擎出现故障，也不会导致整个流程停滞或重复发送相同的请求。
- 可根据需要动态添加更多的处理引擎。只需通过 wizards（向导）即可安装 HireHunt、openroles 或 jobdrop 等工具，无需离开终端操作。所有这些工具都是免费的。
- 该系统会根据用户的简历内容对每个职位发布进行评分，分析简历中的信息与职位要求的匹配程度。
- 该系统会自动过滤掉失效的链接（即已经不存在的职位信息），并移除这些无效的职位发布内容。
- **检查多个职位板上的重复招聘信息。** 该工具会比对标准化后的职位名称、公司和地点；即使不同职位板的URL不同，也能进行匹配。传递参数 `--no-dedupe` 可以在单次运行中保留所有职位板的招聘信息。
- **跳过已查看过的招聘信息。** 每日扫描只会显示新的职位信息，而不会重复昨日的列表。Sweepy 会在四天内屏蔽已报告的招聘信息；若需再次显示这些信息，请传递参数 `--include-seen`。
- **将招聘信息导向正确的简历文件。** 该工具会将每个职位信息发送到您为该职位准备的简历文件中，并用颜色标记来区分不同的简历文件。
- **让您的作品集成为决策的重要参考。** 指定一个在线作品集或本地的 PDF、Word、Markdown、文本文件（格式为 HTML）作为简历的来源；每张招聘卡片都会列出该作品集中的相关内容。当您申请多个职位时，每个简历文件应对应一个独立的作品集。
- **生成可使用的报告。** 会生成每页包含一张卡片（card）的 PDF 文件，卡片上带有可点击的链接；同时还会生成 CSV 文件和 JSON 文件供您自行跟踪使用。
- **将 CSV 文件转换为应用程序跟踪工具。** CSV 文件的末尾会包含 `date_applied`、`status`、`interview_stage`、`offer_amount`、`offer_date`、`follow_up_date`、`contact`、`notes` 等标记。您可以通过 Excel、Google Sheets 或 Notion 来填写这些信息。Sweepy 会将您填写的内容自动应用到后续对该个人资料的扫描操作中。PDF 文件会提供一个按排名排列的列表，每张卡片上都带有申请链接；电子表格则会保存超出 PDF 限制的职位信息，并记录您对每个职位的处理情况。您可以使用 `export.tracking: false` 来关闭相关列的显示。

## <a name="quick-start"></a>快速入门

您需要 **Python 3.10 或更高版本**。在 Python 3.13 上，部分包需要从源代码进行编译安装。您可能还需要先安装 Microsoft C++ Build Tools。详情请参阅 [安装 Sweepy](https://pvega62.github.io/software/zh/docs/sweepy/installation)。

```bash
git clone https://github.com/pvega62/sweepy.git
cd sweepy
pip install -e .
sweepy
```

`pip install -e .` 会安装所有必要的依赖项，并将 `sweepy` 命令添加到你的 Python 脚本文件夹中。请重新打开终端，以便 shell 能识别到该文件夹（该文件夹是由 PATH 创建的）。你可以运行 `sweepy` 来启动向导，或者选择其他命令选项（例如 `sweepy --run`）。当然，你也可以直接使用 `python swee.py` 来执行这个脚本。

这个命令会为你提供四个内置的招聘引擎。当你需要额外的引擎时，向导会提供三个可选的引擎；你无需手动安装任何额外的需求文件。

如果你想预先加载所有兼容的招聘引擎，只需在同一个命令中添加相应的标志即可。

```bash
pip install -e ".[all-engines]"
```

这个条目将 “HireHunt” 和 “openroles” 合并在了一起。不过 “`jobdrop`” 需保留原样，因为其元数据无法与 “JobSpy” 共存；只有当你需要使用 “HireHunt” 的 33 个职位平台功能时，才需要通过 “`sweepy --install-engines jobdrop --allow-engine-conflicts`” 来安装它。关于 “[招聘引擎](#job-engines)” 的部分涵盖了这两种招聘平台的介绍。

对于美国境外的地区，半径范围用 `data/geo/cities.csv` 表示；结账（checkout）操作会包含这些地区（这些地区也标记为 `data/geo/countries.json`）。GeoNames 数据库列出了人口超过 15,000 人的城市，涵盖了大多数招聘市场，该数据库的大小为 3.2 MB。只有在需要更新数据时才需要重新构建这个数据库。

```bash
python tools/fetch_geo_data.py --all
```

`--all` 还负责处理与美国相关的 ZIP 文件和城市文件；这些文件不会被包含在查询结果中。如果相关的数据表尚未创建，系统会回退到使用国家/城市级别的数据。

运行 `sweepy` 会打开一个基于图块的启动界面（launchpad）。可以使用箭头键在 “开始扫描”（**Start Sweep**）、“创建个人资料”（**Build Profile**）、“加载个人资料”（**Load Profile**）、“扫描设置”（**Sweep Settings**）、“Sweepy 工具箱”（**Sweepy’s Toolbox**） 和 “退出 Sweepy”（**Exit Sweepy**） 之间切换，然后按 Enter 键执行相应操作。图块上的文字会清晰地提示当前的操作内容（例如 “立即开始搜索” 或 “打开你保存的搜索记录”）。通过 “加载个人资料” 功能，可以选择之前保存的个人资料用于下一次扫描；工具箱提供了个人资料编辑、引擎管理、调试日志查看、帮助文档、最近日志查看以及文档转换等功能。“创建个人资料” 功能用于收集用户的姓名、目标职位名称、地理位置和简历文件路径；完成设置后，系统会自动保存个人资料。运行 `sweepy --setup --profile profiles/your_profile.yaml` 可以直接编辑已保存的个人资料。

子菜单可以通过 “← 返回”（**← Back**）按钮返回到相应的父菜单；按下 Esc 键也有相同的效果。在遇到问题时，Esc 键可以重新显示上一步的输入内容；在子菜单内部，Esc 键可用于向上导航一级；在启动界面中，Esc 键用于退出程序。在任何位置按下 Ctrl+C 都可以立即退出程序。

当新版本发布时，要拉取新代码，请运行：

```bash
sweepy --update
```

Sweepy 会检查你的 Git 仓库远程地址，并快速执行“快进”（fast-forward）操作，将代码更新到最新版本。它会重新安装所有已安装的引擎（`requirements.txt`），但拒绝修改尚未提交更改的代码。如果你想查看新版本而不进行任何修改，建议使用`sweepy --check-update`选项。

然后运行你的第一次扫描（sweep）操作。

```bash
sweepy --run
```

使用 `--run` 来扫描您最近保存的配置文件。如果您想使用不同的配置文件，请使用 `sweepy --profile profiles/your_profile.yaml`。

在不修改任何配置设置的情况下，只需运行一次程序即可关闭重复检查功能。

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

在通过脚本运行 Sweepy 时，无需任何提示即可创建或更新用户资料（profile）。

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

在写入文件之前，Sweepy会验证已启用的引擎。如果缺少任何必填字段，系统会立即报错并说明原因。在交互式向导中，若想跳过某个引擎的验证，可将“OpenRoles”公司的名称留空。对于不支持交互式的配置文件，仍需要使用占位符`--openroles-companies`来进行相关设置。这些非交互式配置选项对应于`--sources`、`--jobspy-sites`、`--hirehunt-sources`、`--jobdrop-sites`、`--openroles-companies`、`--timeout`、`--cache-ttl`、`--no-cache`、`--history-days`、`--no-history`和`--job-tracking`/`--no-job-tracking`。

当您更倾向于使用编辑器而非系统提示/工具自动处理时，可以手动填写配置文件内容。

```bash
cp profiles/template_custom.yaml profiles/my_search.yaml
# replace the four REQUIRED values, then run the copy
sweepy --profile profiles/my_search.yaml
```

该模板详细记录了所有设置及其默认值。在开始扫描（discovery）之前，Sweepy 会先显示你的姓名、职位名称以及所在地区。不过，在第一行输出中出现了拼写错误。

可以在不打开向导的情况下，将简历或备注文件直接转换为 PDF 格式。

```bash
sweepy --convert path/to/resume.docx
```

`--convert` 可以接受 `.docx`、`.doc`、`.txt`、`.md` 和 `.pdf` 格式的文件。它会将这些文件转换为 PDF 格式，并将生成的 PDF 文件保存在原文件的旁边；同时会输出最终的文件路径。

扫描（sweep）操作需要 30 到 90 秒的时间。Sweepy 在执行过程中会实时显示其进度：

1. 1. **加载您的个人资料（profile）。**
2. 2. **在您启用的所有平台上查找职位空缺（openings）。**
3. 3. 验证链接的有效性，并删除过期的链接。
4. 4. 根据你的简历对每个职位进行评分。
5. 5. 生成你的求职报告。

## <a name="what-you-get"></a>你将获得以下内容：

每次运行都会将带有日期戳的文件写入 `results/` 文件夹中；之前的报告会保留在原位置。通过 MCP 进行的扫描操作会在文件名后添加 `mcp`（例如 `paralegal_nyc_mcp_2026-10-27-223115.pdf`）。文件中的时间戳会根据您机器的时钟显示。您可以将 `export.timezone` 设置为指定其他区域的时区作为文件命名规则。

- **PDF 报告：** 每个职位对应一张卡片，按匹配分数排序，包含薪资、福利信息以及申请链接。
- **CSV 文件：** 包含每个职位的详细信息、整个职位描述内容，以及 Sweepy 会在后续扫描中使用的八列职位跟踪数据。该文件可在 Excel、Google Sheets 或 Notion 中打开。如果您希望文件体积更小，可以将 `export.description_chars` 设置为一个正数；文件末尾会附有一条注释，说明省略了哪些字符。
- **JSON 文件：** 包含与上述文件相同的数据，但采用其他工具可读取的格式。

打开[示例PDF文件](../docs/sample_report.pdf)，或以图片形式查看[第1页](../docs/sample_report.png)。

## <a name="job-engines"></a>招聘引擎（Job Engines）

Sweepy内置了四种招聘引擎，还可以下载另外三种。其中`ats`引擎可以直接读取申请跟踪系统（ATS）的数据。所有引擎都通过相同的适配器进行数据抓取；无论使用哪种引擎找到职位信息，显示的职位详情都是一样的。

| 招聘引擎 | 是否可用 | 抓取的数据类型 | 是否需要代理服务器 | 用户代理（User-Agent） | 描述 |
|---|---|---|---|---|---|
| `jobspy` | 内置功能 | LinkedIn、Indeed、Glassdoor、ZipRecruiter、Google Jobs、Bayt、Naukri、BDJobs | 是 | 是 | 可切换 |
| `ats` | 内置功能 | Greenhouse、Ashby、Lever、Workable、Workday、SmartRecruiters、Personio、Rippling、BuiltInNYC、Computrabajo、Locale Boards | 否 | 否 | 始终启用 |
| `free_api` | 内置功能 | Remotive、RemoteOK、Arbeitnow、Jobicy、Himalayas、Working Nomads | 否 | 否 | 始终启用 |
| `keyed_api` | 免费使用的功能 | Adzuna、Jooble、USAJobs、Findwork | 否 | 否 | 始终启用 |
| `hirehunt` | 下载 | LinkedIn、Indeed、Naukri、Internshala，以及六家公司的招聘平台（Google Careers、Amazon、Meta、Apple、Netflix、Microsoft） | 不允许 | 不允许 | 始终允许 |
| `openroles` | 下载 | 可选择使用的工具包括：Greenhouse、Lever、Ashby、Workday等； | 否 | 否 | 始终可以（即这些工具始终可用） |
| `jobdrop` | 下载 | 包括 Google、Wellfound、Workday、iCIMS、Dice、USAJobs 在内的 33 个职位板 | 是 | 是 | 切换显示/隐藏 |

这些行列出了每个招聘平台的具体要求；具体能获取哪些信息取决于使用的招聘网络。LinkedIn在未登录的情况下也会返回职位信息；Indeed和Glassdoor会对自动化请求进行机器人验证；ZipRecruiter会对所有求职请求都返回“`403`”作为响应。典型的数据收集流程会从LinkedIn、Google Jobs和ATS平台获取数据；如果某些平台没有返回任何信息，Sweepy会记录该平台的名称，并在报告中标明；PDF文件会在统计结果旁边显示这些缺失的数据。以下部分会说明这些操作的花费情况以及如何通过“`ats`”路径来处理这些缺失的数据。

标记为`jobdrop`的代码段报告了与JobSpy的元数据冲突：它尝试使用`curl-cffi<0.8`版本，但JobSpy要求使用`curl_cffi>=0.16.2`版本；此外，该版本的元数据已经过时（即“stale”）。标记为`jobdrop`的代码段可以在更新的库上正常运行，这个新库仍然包含`safari17_2_ios`、`chrome120`、`chrome124`中使用的所有模拟用户资料（impersonation profiles）。

仅使用简单的配置（`pip install`）仍然无法解决问题；使用`--install-engines all`会导致`jobdrop`被忽略。需要添加`--allow-engine-conflicts`才能以正确的方式完成安装过程。Sweepy工具会同时安装`jobdrop`和`--no-deps`，并解决其他相关依赖问题；这样一来，`curl_cffi`仍会保持其原有的版本（即JobSpy的版本），从而使得两个引擎都能正常运行。

```bash
sweepy --install-engines all
sweepy --install-engines openroles
sweepy --install-engines jobdrop --allow-engine-conflicts
```

即便完成了上述安装步骤，`pip check`代码段仍会提示`jobdrop`版本的元数据过时。这里的警告仅描述了元数据的问题，并不影响程序的实际运行。

或者可以打开向导，选择“Sweepy的Toolbox”选项，然后点击“Download job engines”。该界面会列出所有可用的招聘引擎及其安装状态。在运行`pip`之前系统会进行确认。在创建用户资料时如果发现缺少某个引擎，向导会提供相应的下载链接。Sweepy只有在获得用户确认后才会执行安装操作。

### <a name="free-public-feeds"></a>免费的公共数据源

`free_api` 会读取六个提供公开信息的终端（endpoint），这些终端分别是：Remotive、RemoteOK、Arbeitnow、Jobicy、Himalayas 和 Working Nomads。这些终端不要求用户输入任何密钥或账号信息，也不需要使用特定的浏览器。每次扫描（sweep）操作只会向每个终端发送一个请求。Jobicy 会将用户的搜索关键词作为参数（`tag`）进行处理；其余五个终端则会直接显示最近更新的内容。

系统开始运行（测量时间：2026年12月1日）。每次扫描每个数据源时，共读取了542条职位信息，但没有一条符合用户搜索的技术写作或仓库管理相关职位的标题。不过，在远程工程、设计和市场营销相关的职位类别中，找到了170条匹配结果（每条职位信息都包含完整内容）。当你的职位描述符合这些类别的要求时，可以启用该功能。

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

| 服务 | 环境变量 | 免费使用的密钥 |
|---|---|---|
| Adzuna | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | https://developer.adzuna.com/ |
| Jooble | `JOOBLE_API_KEY` | https://jooble.org/api/about |
| USAJobs | `USAJOBS_API_KEY`, `USAJOBS_EMAIL` | https://developer.usajobs.gov/apirequest/ |
| Findwork | `FINDWORK_API_TOKEN` | https://findwork.dev/developers/ |

USAJobs 会通过电子邮件发送相关数据；其接口要求在地址信息前添加占位符 `USAJOBS_EMAIL`，并将其与另一占位符 `USAJOBS_API_KEY` 一起传递。如果缺少或匹配错误的占位符对，系统会返回错误代码 `401`。

占位符 `sweepy --check-keys` 会为每项服务输出一行信息：要么是该服务所需的变量 `ready (ADZUNA_APP_ID, ADZUNA_APP_KEY)`，要么是包含注册链接的完整信息。它从不直接输出键值对的形式。

占位符 `sweepy --check-keys --live` 会进一步处理这些数据：它会向每个可用的服务请求三行实际数据，并将返回的结果分别输出为 `USAJobs: key accepted, 3 rows for 'administrative'`、`USAJobs: key rejected` 或 `USAJobs: call limit reached (429)`。如果某个环境中的键不符合服务的格式要求，系统会在扫描过程中识别出这一错误（即所谓的“覆盖缺口”）。

请在配置文件中为这些服务指定名称，并相应地设置占位符 `enabled` 的内容。

```yaml
sources:
  keyed_api:
    enabled: true
    providers: [adzuna, usajobs]
```

如果某个服务的配置信息（即“profile”）中未设置相关变量，那么在首次请求之前，该服务会停止运行，并显示该变量的名称以及注册页面。如果该服务拒绝了某个特定的请求键（key），或者达到了每日请求次数限制，系统会记录下这一情况，并继续使用其他服务进行扫描。系统启动时，所有请求键均未设置；在这种情况下，系统不会发送任何请求。

### <a name="ats-seed-lists"></a>自动化招聘系统（ATS）的种子列表

有九个阅读工具会在 `data/sources/` 下保存一个种子文件：Greenhouse、Ashby、Lever、Workable、SmartRecruiters、Workday、Personio 和 Rippling。每个文件中每行记录一个雇主的信息，这些文件都不需要任何键（即不需要使用特殊的标识符或字段来区分数据）。

```text
monzo       # 61 postings, UK, GB
cultureamp  # 7 of 25 postings in Australia, AU
deliveroo   # 197 postings, UK/FR/IE, ALL
```

每行的末尾会标注该服务覆盖的国家；如果雇主通过多个国家的招聘平台进行招聘，则该行会以 `ALL` 结尾。针对特定国家的配置信息（profile）会包含该国家对应的行以及标有 `ALL` 的其他相关行。例如，针对悉尼地区的扫描任务（sweep）不会在柏林的招聘平台上发起请求。对于 Workday 来说，未加标签的行表示适用于美国地区的招聘；而对于 Greenhouse、Ashby、Lever、Workable 和 SmartRecruiters 等平台而言，这些未加标签的行则表示招聘范围为全球所有地区。

这些种子列表是从收集到的候选人信息中生成的，每条记录都包含了相应的职位发布数量。`engine_catalog`会显示每个读者为某个国家/地区的配置文件（profile）所保存的种子列表数量。

### <a name="workday-boards"></a>Workday 职位板（Workday Job Boards）

`ats`引擎会读取Workday的数据；JSON会通过公开的职业页面获取信息：`POST /wday/cxs/{tenant}/{site}/jobs`每个页面会列出20个职位发布信息，详细信息路径会返回这些职位发布的完整内容（JSON）。整个过程不涉及任何关键词提取、浏览器操作或页面抓取。`data/sources/workday_boards.txt`用于存储经过验证的职位信息，每个雇主的信息仅会在该雇主提供了职位发布数量后才会被添加到列表中。

```text
nvidia.wd5/NVIDIAExternalCareerSite   # 2000 postings, tech, NVIDIA
```

`limit`的限制是每个页面最多只能请求20条职位信息，因此每个职位板每次请求只会返回一条数据。`total`中显示的信息仅在首页有效；如果页面为空，则表示请求失败（即没有找到职位信息），此时系统会停止分页。需要设置`pages`来控制请求的频率，并通过`max_details`来限制每次返回的职位发布数量。

```yaml
sources:
  workday:
    boards: ["nvidia.wd5/NVIDIAExternalCareerSite"]
    pages: 3
    max_details: 15
    max_boards: 40   # seed mode reads the biggest boards first, capped here
```

这个职位列表的规模超过了 `pages` × 20 条记录；其中显示的是本周新发布的职位信息（即这些职位是当前可申请的职位），而非某人能够胜任的职位类型。Sweepy 会针对每个职位名称请求这样的列表数据：`searchText` 是 Workday 自带的服务器端搜索功能，每次请求会获取列表中数百条记录的数据。由于搜索结果存在一定的模糊性，职位名称仍会在内存中进行匹配处理。如果列表内容在页面显示范围内，系统会像以前一样逐页加载显示；对于小型雇主来说，这种查询方式不会产生额外的费用。`search: false` 功能允许用户仅查看页面内容；`max_searches` 则限制了每个职位列表中可显示的职位名称数量。

```yaml
sources:
  workday:
    search: true
    max_searches: 6
```

由于没有指定使用哪个占位符（`boards`），Sweepy会直接读取种子文件。它按照职位板的优先级顺序进行处理，每个职位板最多只会被请求一次（上限为`max_boards`次）。因此，即使种子文件中包含大量职位信息，也不会导致一次扫描操作生成数百个请求。

每个种子（seed）的名称末尾都会标注其服务的国家；如果雇主通过多个国家的招聘平台进行招聘，则名称后会加上 `ALL`。例如，伦敦的配置文件（profile）会包含英国地区的招聘信息以及全球范围内的招聘信息；柏林的配置文件则会包含德国地区的招聘信息以及全球范围内的招聘信息。目前共有五个全球性的招聘平台正在运行：Maersk、Salesforce、Cisco、Intel 和 PPG，这些平台的招聘信息都来自多个国家。另外还有两个加拿大的招聘平台（Aviva Canada 和 BMO），共同构成了完整的招聘平台列表。在此之前，当非美国的配置文件被查询时，系统会返回 “`load_workday_boards`” 作为提示，表示该平台没有相关招聘信息，因此这些平台在海外地区并未提供任何数据。

```text
maersk.wd3/maersk_Careers   # 1208 postings, logistics, Maersk, ALL
aviva.wd1/External   # 132 postings, insurance, Aviva Canada, CA
```

有一个大型职位列表，一次显示两千个职位信息；用户可以同时查看这二十个职位的详细信息。当用户首次请求时，Sweepy会读取该职位列表的当前状态信息，并根据用户的个人资料所覆盖的州来筛选显示的职位（即仅显示用户可申请的职位，而非总部或其他地区的职位）。如果用户的个人资料覆盖多个州，`states:`指令会覆盖这一默认筛选规则。

```yaml
sources:
  workday:
    states: ["New York", "New Jersey"]
```

Workday并不总是会明确标注职位的发布城市；有些雇主会直接提供网站的名称（例如 `NYP/Queens Medical Group`）。在这种情况下，Sweepy会将该职位的发布位置标记为“未知”，并让配置文件中的相关规则（`unknown_location`）来决定职位的具体位置，而不是将网站名称误认为是另一个州的名称并因此忽略该职位信息。

添加一个名为 `python tools/probe_workday.py "Employer Name"` 的职位板，它会定期查询该网站的公开接口，并仅在收到响应时才会记录相关信息。

这个初始职位列表是自动更新的，无需人工维护。`data/sources/workday_candidates.txt` 中收录了来自美国17个行业的278家雇主的信息，其中包含64家公共部门的雇主（因为公共大学和公共卫生系统属于政府机构），以及16家律师事务所和11家人才中介公司。系统会逐一验证这些雇主的信息。

```bash
python tools/probe_workday_seeds.py                 # hunt the candidates not yet seeded
python tools/probe_workday_seeds.py --merge         # write the boards that answered
python tools/probe_workday_seeds.py --refresh       # re-count the seeded boards
python tools/probe_workday_seeds.py --refresh --prune --merge   # drop boards that stopped answering
```

大约每十条回复中只有一条可能是正确的信息；这种不确定性导致了某些职位信息无法被添加到初始列表中。因此，`--refresh` 会定期重新读取这些雇主的信息——因为雇主的招聘情况可能会发生变化，或者某些网站会停止响应请求。

### <a name="who-a-posting-is-for"></a>这个职位适合哪些人？

`include_remote: true`用于判断某个工作地点是否距离办公室较远，而不是判断该工作地点是否位于另一个大陆上。 任何提到与个人资料所属国家不同的其他国家的帖子，无论该帖子发布在何种工作场所，都不会被匹配到（即这些帖子不会影响到个人资料的评分）。因此，一个位于纽约的个人资料将不再收到评分“`Toronto, Canada (Remote)`”或“`Remote - EMEA`”。 这个国家的起始时间由用户设置的配置文件决定（即从 “`search.country`” 开始）。 作为一段代码（`US`）， 从状态 “`GB`” 开始，系统会通过执行某个操作（用 “`United Kingdom`” 表示）来达到状态 “`GB`”。 否则，这些名称应该来源于各个州；而“美国州”（US state）这个术语本身就意味着“属于美国的”。 如果某个帖子中仅提到了一个著名的外国城市（例如 `Remote, Hamburg, Berlin, München`），那么该城市所属的国家就被视为该帖子的“目标国家”；除非这个名称同时也是一个美国州的名称（在这种情况下，`Berlin, CT` 和 `Toronto, OH` 仍然属于美国）。 如果解析器无法将某个帖子归类到任何国家/地区中，那么这个帖子就会被标记为“无法分类”（即无法被处理）。因为直接删除这些无法分类的帖子会带来实际的工作负担（即需要花费时间和精力来处理这些问题）。

### <a name="disk-footprint"></a>系统资源占用情况

在Windows系统上使用Python 3.13进行测试和测量。

| 安装 | 磁盘上的软件包 | 备注 |
|---|---|---|
| 核心组件（`requirements.txt`） | 283 MB | 包含 53 个软件包，例如 pandas、pymupdf 以及 MCP SDK |
| `hirehunt` | +13 MB | 新增了丰富的功能以及 Markdown-it-py 插件。 |
| `openroles` | 文件大小：0.3 MB | 仅包含 Python 标准库内容。 |
| 文件大小为 | `jobdrop` |，总计约 406 MB，主要由以下组件构成：scipy（134 MB）、playwright（113 MB）和 selenium（34 MB）。 |

全部兼容引擎的安装文件大小约为 **310 MB**。如果再添加 `jobdrop`，总大小将达到约 **716 MB**，之后才会开始下载浏览器相关文件。

浏览器二进制文件独立于 Python 环境存在，会在首次使用时被加载到系统中。

- playwright 的 Chromium 构建版本大小约为 **710 MB**（包括 Chromium 本身及其无头 shell）。
- 一套完整的 Playwright 工具包（包含 Firefox 和 WebKit）的体积约为 **1.2 GB**。
- Camoufox 使用 `jobdrop` 作为其隐蔽连接路径；在首次启动时会下载一个已打补丁的 Firefox 浏览器。

Sweepy 可以在无需浏览器的情况下运行所有内置的引擎；核心安装文件本身并不占用太多空间。

可随时查看各个引擎的名称及其安装状态。

```bash
sweepy --list-engines
```

`openroles` 可以读取用户指定的职位平台（包括 Workday 等原生平台），且无需输入任何密钥即可使用。

Sweepy 不包含任何付费的招聘引擎；Apify 已被移除——它原本仅支持 LinkedIn 平台，而 JobSpy 本身就已经可以无需密钥或账号直接访问 LinkedIn 数据了。

安装新的招聘引擎后，系统并不会自动启用该引擎；需要通过以下三种方式之一将其添加到用户的配置文件中：

1. 1. **向导方式**：运行 `sweepy`，选择 “Sweepy 的工具箱”（Sweepy’s Toolbox），然后进入 “管理招聘引擎”（Manage Job Engines）选项，最后选择所需的引擎并设置相关参数。已安装的引擎会显示一个 `[installed]` 标记；选中该引擎后，向导会提示用户输入相应的设置信息。
2. 2. **编辑个人资料。** 加载个人资料后，在审核页面中选择 **管理招聘引擎**（Manage job engines）。
3. 3. **命令行。** 在 `--sources` 中为招聘引擎命名，并提供其相关设置：

```bash
sweepy --setup --non-interactive --profile profiles/your_profile.yaml \
  --sources jobspy,ats,jobdrop --jobdrop-sites linkedin,indeed,wellfound
```

每个处理流程在写入文件之前都会验证招聘引擎的设置；如果缺少某些信息（例如 `openroles` 中的公司名称），系统会报错并停止操作，而不会保存有问题的个人资料。

### <a name="choosing-boards"></a>选择职位发布平台

配置向导的页面会列出 Sweepy 可以搜索的所有职位平台，这些平台按照对应的 引擎 进行分类；同时还会显示您输入的位置所对应的国家级职位平台。所有 79 个职位平台（以及该国家的国家级职位平台）都会被集中展示在一个页面上，而不仅仅是最初的 14 个。

| 组别 | 职位板 | 标签 |
|---|---|---|
| `jobspy` (8) | 链接领英（LinkedIn）、Indeed、Glassdoor、ZipRecruiter、Google Jobs、Bayt、Naukri、BDJobs | `built in` |
| `ats` (12) | Greenhouse、Ashby、Lever、Workable、Workday、SmartRecruiters、Personio、Recruitee、Rippling、Built-In-NYC、Computrabajo、各职位招聘平台 | `built in` |
| `free_api` (6) | Remotive、RemoteOK、Arbeitnow、Jobicy、Himalayas、Working Nomads | `built in`；这些服务在配置文件（profile）中指定数据源之前处于关闭状态。 |
| `keyed_api` (4) | Adzuna、Jooble、USAJobs、Findwork | `built in`；这些服务在环境变量（environment）中设置相关键值对之前处于关闭状态。 |
| `hirehunt` (12) | LinkedIn、Indeed、Naukri、Shine、Internshala、Unstop、Google Careers、Amazon、Meta、Apple、Netflix、Microsoft | `needs download`；这些服务在安装完成之前处于关闭状态。 |
| `openroles` (4) | Greenhouse、Lever、Ashby、Workday | `needs download`；这些服务需要公司的特定名称或标识符才能正常使用。 |
| `jobdrop`（33个）| Google、Wellfound、Workday、iCIMS、Dice、USAJobs、Handshake等 | `needs download`；这些工具与JobSpy存在冲突。 |

每一行都显示了相应的引擎及其安装状态（例如 “`Indeed  [jobspy · built in]`” 或 “`Wellfound  [jobdrop · needs download]`”）。那些属于特定国家的引擎会被归类到对应的组中（标记为 “`locale_boards`”）；例如，伦敦的引擎会被标记为 “`Reed  [national · GB]`”，新加坡的引擎会被标记为 “`MyCareersFuture  [national · SG]`”。选中某个组后，该组中的所有引擎都会被自动选中（状态变为 “`locale_boards`”）。在选择某个引擎之前，系统会先显示该引擎的相关信息。如果某个引擎尚未在本地安装，系统会提示用户是否需要安装它；如果用户选择安装，系统会自动生成相应的命令并执行安装操作。已安装的引擎的状态会显示为 “`installed`”。重新打开已保存的配置文件时，系统中已选中的引擎会保持被选中的状态。此外，Sweepy功能会自动将那些尚未安装的引擎从配置文件中排除，并在安装完成前对这些引擎发出警告。

在 **Sweepy 的工具箱 > 管理招聘引擎 > 选择引擎和设置** 中，选择 `ats` 可打开 ATS（申请跟踪系统）的详细列表以及全国性招聘平台的选项；选择 `free_api` 则会打开公开职位信息的列表。

### <a name="engine-settings"></a>工具设置

```yaml
sources:
  enabled: [jobspy, ats, openroles]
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

旧版本的配置文件仍然可以正常使用。位于 `sources.jobspy` 下的布尔值用于控制各个 JobSpy 平台的开关状态；如果没有设置 `sources.enabled`，系统会默认同时使用 JobSpy 以及内置的 ATS（申请跟踪系统）来处理求职信息。

- **职位描述默认会显示在搜索结果中。** 系统会将职位描述与求职者的简历进行匹配。只有当你希望快速完成扫描时，才需要关闭 `fetch_descriptions` 选项。
- **在搜索 LinkedIn 职位时，每个职位标题会被发送两次请求。** JobSpy 会对每个职位标题发送一次请求，连续发送请求可能会导致 LinkedIn 的请求限制机制触发。被拒绝的职位标题不会影响搜索结果。`sources.jobspy.request_delay_seconds` 的默认值为 1，表示允许重试；将 `429` 设置为 1 可以在请求失败后尝试再次发送请求（大约每八秒一次）。将 `rate_limit_retries: 0` 设置为 1 可以关闭重试功能；将 `rate_limit_backoff_seconds` 设置为其他数值可以调整等待时间。
- **根据需求，Greenhouse 平台可以读取更广泛的职位列表。** 使用 `sources.greenhouse.boards` 可以指定要搜索的职位平台；将 `sources.greenhouse.discovery: broad` 设置为 1 可以同时搜索 `data/sources/greenhouse_slugs_broad.txt` 中列出的所有 619 个平台；`sources.greenhouse.concurrency` 可以设置 Sweepy 一次读取的平台数量：设置为 1 时每次只读取 20 个平台；设置为其他数值时每次会读取更多平台（例如 40 个平台）。由于某些平台可能会返回 404 错误，Sweepy 会在一个警告信息中汇总所有失败平台的名称。
- **代理设置需由用户自行选择（opt-in）：** Sweepy会从文件中读取代理设置，或允许用户在输入时直接指定代理信息；在用户输入密码的过程中，系统会隐藏密码内容，并且绝不会显示代理配置的详细内容。由于`hirehunt`不提供代理设置选项，当用户尝试配置代理时，Sweepy会发出警告。
- **缓存机制：** 对于使用相同引擎和设置的重复查询，系统会返回之前的查询结果（缓存有效期为1小时）。用户可以通过`cache.enabled: false`清除缓存，或通过`ttl_seconds`缩短缓存时间。
- **超时处理：** 如果某个库调用导致程序阻塞，Python无法强制停止该线程；此时Sweepy会停止等待并继续执行后续操作。每个库都有自己的超时设置（由HTTP控制），如果某个库发生故障，Sweepy会暂停调用该库30秒，并在HTTP中记录这一情况。
- **故障处理机制：** 如果某个引擎连续5次请求失败，Sweepy会停止调用该引擎30秒，并在`skipped_sources`中报告该故障。

### <a name="runtime-at-national-scale"></a>全国范围内的运行时（Runtime）

每个招聘信息页面的展示需要向招聘方发送一次请求，因此这些页面能够覆盖广泛的招聘信息。查询引擎则针对每个职位名称和地点各发送一次请求，从而获取相关数据。

```yaml
search:
  locations: ["New York, NY", "Newark, NJ", "Elizabeth, NJ"]
  primary_location: "New York, NY"   # optional; defaults to `location`, then the first city
  max_queries: 12
  max_query_pairs: 12                # titles x locations; 0 disables the cap
report:
  max_postings: 300                  # PDF ceiling; 0 = no ceiling
```

- **数据来源包括Indeed、LinkedIn等平台。** 首先由`primary_location`选择数据源，接着是`search.location`，然后是`search.locations`中的第一条职位信息，最后是职位所在的邮政编码（ZIP代码）。即使设置了地区过滤条件，系统仍会显示你指定的所有城市的相关职位。
- **ZIP代码和半径值可以覆盖单个城市的筛选结果。** 当使用 `zip` 与 `radius_miles` 参数时，系统会筛选出该圆形区域内的所有城市，并将这些城市的名称添加到列表中。例如，如果某个地点的名称为 “New York, NY” 且其半径值为 25 英里（对应邮政编码 `11101`），那么原本只会显示该城市本身的相关数据（从而排除布鲁克林、皇后区和泽西城等周边地区的数据）；现在系统会显示该区域内全部 325 条相关记录中的 147 条。
- **`max_query_pairs` 用于限制乘法运算的结果范围。** 标题（Titles）与地点（locations）的总数必须控制在规定的上限之内；如果一个配置文件中包含了三个大都市地区，那么每个大都市地区只能显示四个职位信息，而不是十二个。
- **PDF文件会打印出最顶部的职位信息，而CSV文件则会保留所有职位记录。** 参数 `report.max_postings`（默认值为300）决定了PDF文件中显示的职位数量，`report.max_cards`（默认值为24）决定了打印的卡片数量；CSV文件和JSON参数则确保所有职位记录都被保存下来。
- **缓存系统会自动清理数据。** 每次运行程序时，系统会删除超出`cache.ttl_seconds`限制的职位记录，并且缓存文件的最大容量为2000条记录；因此，如果配置文件中包含太多职位信息，文件大小将无法无限增长。

### <a name="outside-the-united-states"></a>美国以外的地区……

Sweepy 会从包含 244 个国家中 34,255 座城市信息的地名数据库中读取城市名称；此外，该数据库还包含一个包含 252 个国家及其行政区划的表格。因此，在伦敦撰写的职位信息与在纽约撰写的职位信息在处理方式上完全相同。

```yaml
name: "London Sales"
search:
  titles: ["Account Executive", "Sales Manager"]
  location: "London, UK"       # or "London, ENG, GB"
  radius_km: 40                # kilometres; a US profile uses radius_miles
  country: GB                  # optional: derived from the place otherwise
```

- **半径值的使用无需依赖任何特定的文件或格式（如 ZIP 文件）**。当使用 `radius_km` 指定一个城市的范围时，该范围会自动扩展到该圆圈内的所有城市。参数 `radius_unit` 可以覆盖默认设置：对于美国地区的配置，默认单位是“英里”（mile），而对于其他国家和地区，则默认单位是“公里”（kilometre）。系统会从文件 `data/geo/cities.csv` 中读取城市信息；该文件的体积为 3.2 MB。若需要更新这些数据，可以运行命令 `python tools/fetch_geo_data.py --all`。
- 对于存在歧义的城市名称，系统会依据实际数据进行处理，而非进行猜测。`Berlin, CT`、`Hamburg, PA` 和 `Toronto, OH` 命令仅适用于美国境内的城市；`Berlin, Germany` 和 `Toronto, Canada` 命令用于处理海外城市。如果某个城市名称可能属于多个国家且没有其他明确信息，系统会忽略该城市，相应的职位信息也不会被显示。这种情况下，系统会继续在本地（美国）的招聘平台上搜索相关职位。可以通过执行 `London, UK` 或 `country: GB` 命令来指定查询路径；系统会在每次更新时记录这些更改。
- **`min_salary`** 表示配置文件中指定的货币单位。Sweepy 不提供货币兑换功能；如果职位信息的薪资以其他货币显示，也不会因为金额低于最低标准而被忽略（因为过时的汇率可能会掩盖真实的招聘信息）。
- 每个查询都会发送到相应国家的 Indeed 网站。`country: GB` 会查询 indeed.co.uk；美国的 Indeed 网站不会被访问。Indeed 为 252 个国家中的 71 个国家提供了招聘信息服务。其余国家（包括多米尼加共和国、老挝、马里和俄罗斯）则会使用 LinkedIn 或其他公开的远程招聘平台，报告会指出这些地区的招聘信息缺失情况，而不会显示空结果。
- 在处理数据时，系统会忽略那些在该地区不存在的招聘渠道。例如，针对伦敦的查询会同时包含 `uk.indeed.com` 和 ZipRecruiter、GovernmentJobs、Snagajob、Craigslist 等渠道的信息，因为 `www.indeed.com` 和 `london.craigslist.org` 都指向北美地区。在 Indeed 无法覆盖的国家，相关数据块会保持为空，并且报告中会说明原因。
- 某个特定公司的招聘信息可能仅适用于某个国家，也可能同时适用于多个国家。系统会读取带有该国标签的招聘信息，以及全球范围内的招聘信息。如果某个国家没有相关的招聘信息，系统会直接使用默认设置（例如 Ohio 地区的招聘信息）。在今天被验证的 36 家公司中，有 7 家公司的招聘信息来自美国以外的地区：Maersk、Salesforce、Cisco、Intel 和 PPG 是全球性的招聘平台；Aviva Canada 和 BMO 则是加拿大的招聘平台。
- 标题的显示顺序取决于所使用的语言。每个内容领域都会同时提供其英文名称以及对应的本地化标题：例如，英国的内容对应`sales assistant`和`staff nurse`；西班牙及拉丁美洲的内容对应`ejecutivo de ventas`和`enfermero`；此外，这些内容还提供了法语、德语、葡萄牙语和意大利语版本的标题，用于销售宣传等目的。 共有九个可选的位置：`en-GB`、`en-CA`、`es`、`fr`、`de`、`pt`、`it`、`sv` 和 `nl`。 在 `location` 中指定的那个国家会选中他们。 伦敦的资料填写页面要求输入 “`staff nurse`”，而圣多明各的资料填写页面则要求输入 “`ejecutivo de ventas`”；除此之外，没有其他额外的设置或要求。 在当地获得相关权利（或称号）只需要提交一份申请即可。 因此，它会有属于自己的零花钱（或津贴）。 `max_locale_queries`（默认值为 4）用于指定要发送的消息数量。 其余的人仍然能够识别那些被发布的帖子。 将值设置为 `locale` 可以覆盖原有的国家设置；将值设置为 `title_aliases` 可以添加那些被相关行业/部门遗漏的对应信息（即补充缺失的数据）。 那些地方也需要进行彻底的搜查。
- **共有十七个行业使用英式英语，三个行业使用加拿大英语。** 伦敦的一个仓库管理系统的配置信息现在会通过 `warehouse operative`、`transport manager` 和 `distribution centre manager` 进行搜索；一家英国医院会通过 `healthcare assistant` 和 `carer` 进行搜索；多伦多的一家诊所会通过 `registered practical nurse` 进行搜索。加拿大英语相关的信息被单独列在 `en-CA` 区块中，因为这些职位的名称与美国英语版本的职位名称大部分相同。那些没有专属搜索区块的行业会继续使用原有的搜索方式（即不使用 `en-GB`）。美国的搜索系统会发送与之前完全相同的查询请求。瑞典语和荷兰语相关的职位信息则分布在四个跨多个市场的行业中：计算机与数学领域、销售岗位、办公及行政支持岗位，以及运输行业。

#### <a name="national-boards"></a>全国性招聘平台

Computrabajo 覆盖拉丁美洲地区，因为该地区的招聘信息都发布在这个平台上；其他一些市场也有自己的全国性招聘网站，Sweepy 也会读取这些网站的信息。每个招聘平台只服务于一个国家，具体由相应的国家标识来决定哪个平台能够处理相关搜索请求。

```yaml
sources:
  locale_boards:
    enabled: true          # off by default; turning it on reads only your country's board
    sites: ["ba"]          # optional; empty means every board that serves your country
    max_searches: 6        # titles asked of the board per sweep
    max_details: 8         # posting pages read per sweep, across every title
```

| 招聘平台 | 国家 | 访问方式 | 返回内容 |
|---|---|---|---|
| `mcf` MyCareersFuture | Singapore | “打开，无需使用钥匙。” | 根据法律规定，工资是必须支付的。薪资范围会以结构化的方式被明确列出，并同时注明所属地区（district）以及招聘的起始日期（posting date）。 |
| `ba` 求职服务（通过职业介绍机构寻找工作） | Germany | 这是代理机构自己的网页应用程序发送给客户的密钥。 | 德国雇主向该机构报告职位空缺信息，这些信息来自相关的详细数据端点（detail endpoint）。 |
| `mjm:ng` MyJobMag | Nigeria | Open, no key | Twenty cards a page, and each posting page publishes a schema.org `JobPosting` with the city, the state, and the date |
| `mjm:ke` MyJobMag | 肯尼亚 | 公开访问（无需密码） | 使用相同的阅读器软件；肯尼亚地区的页面不包含任何用于描述数据结构的“schema”信息。城市名称是从页面中的关键信息（key-info）字段中获取的。 |
| `mjm:za` MyJobMag | 南非 | 公开招聘；无需密码 | 同一位求职者再次浏览该网站，薪资信息以兰特（rand）显示。 |
| `cj` CareerJunction | 南非 | 公开招聘；无需密码 | 每页显示25条招聘信息，包含薪资范围、城市名称和发布日期。 |
| `tnj` Tanitjobs | 突尼斯 | 公开招聘；无需密码 | 招聘信息以法语显示，包含雇主名称和城市名称。 |
| `jobtech` Arbetsformedlingen | 瑞典 | 公开招聘；无需密码 | 该机构的公开搜索API允许按城市、职业和薪资类型筛选招聘信息；招聘详情以结构化字段的形式呈现。 |
| `reed` Reed | 英国 | 公开招聘；无需填写任何关键信息 | 每页展示27张卡片，每张卡片上会显示薪资范围、所在城镇以及招聘信息发布者。 |
| `jobbank` 加拿大就业银行（Job Bank Canada） | 加拿大 | 公开招聘信息；无需特殊资格即可申请 | 由联邦政府管理；每页包含25条招聘信息，其中会注明薪资及工作地点。 |
| `talentca` Talent.com Canada | 加拿大 | 招聘信息公开；无需特殊登录凭证 | 每页显示20条招聘信息；薪资范围标注在招聘信息的图标标签中 |
| `elempleo` 示例 | 哥伦比亚 | 公开招聘（无需密码即可查看） | 每页包含20张卡片，卡片上会标注雇主信息、招聘日期以及相关人员的亲属关系。 |
| `empregos` Empregos.com.br | 巴西 | 招聘信息公开；无需密码即可查看 | 每页显示20条招聘信息，每条信息包含雇主详情 |
| `bayt` 卡片 | 阿联酋 | 免费领取（无需支付费用） | 每页包含30张卡片；每张卡片上印有城市名称、所属国家以及薪资范围信息。 |
| `jbm:gh` Jobberman | 加纳 | 免费使用（无需支付任何费用） | 每页包含20张卡片；卡片上标明了工作所在的城镇、职位类型以及薪资信息。 |
| `jbm:ng` Jobberman | 尼日利亚 | 招聘职位开放中；无需特殊资格要求 | 通过尼日利亚境内的服务器进行阅读，薪资以奈拉计价。 |
| `jwk` Jobweb 肯尼亚 | 肯尼亚 | 招聘信息公开；无需登录即可查看 | 每页显示24条招聘信息，包含工作地点和发布日期 |
| `jobswa` 西澳大利亚州的工作机会 | 西澳大利亚州 | 正在招聘中（无需特殊资格要求） | 招聘工作由州政府负责管理，仅针对西澳大利亚州居民开放。该招聘页面包含五个隐藏字段；招聘结果会以“Turbo Stream”格式发送给申请人。 |
| `ethical` 道德高尚的工作 | Australia | “打开，无需使用钥匙。” | 每页包含 30 张卡片，每张卡片上都印有相应的地区、郊区以及雇主的名称。该卡片由一个全国性的非营利组织制作，是目前唯一一张能够同时覆盖悉尼和墨尔本地区的、信息清晰可读的地图/卡片。 |
| `qldjob` 智能招聘（SmartJobs）·昆士兰 | 昆士兰 | 现在招人中 | 无需特殊资格 | 由昆士兰州政府运营的招聘平台；已搜索`in_position`个职位信息。仅提供公共部门的职位信息：全州范围内仅有一则销售类职位的招聘信息。
| `nzgovt` 新西兰政府职位 | 新西兰 | “打开，无需使用钥匙。” | 该表格属于公共部门，列出了雇主名称、招聘信息发布的日期、截止申请日期以及招聘信息的薪资范围（以新西兰元 NZD 为单位）。当该表格被打印出来时，会显示一个编号 “`robots.txt`”，该编号可用于后续的搜索操作。 |

非洲需要单独列在表格中，因为该大陆有58个国家，但每个国家都对应着多个Indeed招聘网站。根据2026年12月1日的统计数据，在拉各斯进行的扫描显示有28个招聘信息（尽管该国的职位板并未提供任何相关数据）；在内罗毕进行的扫描则发现了13个招聘信息（但该地区根本没有职位板）。这两份CSV文件中的每一行都包含占位符`MyJobMag`。

共有二十一个职位招聘平台，覆盖六大洲。其中二十个平台在2026年12月1日发布了职位信息（使用`Sweepy/2.4`表示），而另一个平台则在2026年12月2日发布了职位信息（使用`nzgovt`表示）。

| 大陆 | 职位板 |
|---|---|
| 北美洲 | `jobbank`, `talentca` |
| 南美洲 | `elempleo`, `empregos`，外加 Computrabajo 所覆盖的十八个国家 |
| 欧洲 | `ba`, `jobtech`, `reed` |
| 亚洲 | `mcf`, `bayt` |
| 非洲 | `mjm`（三个主办国），`cj`，`tnj`，`jbm:gh`，`jbm:ng`，`jwk` |
| 大洋洲 | `jobswa`, `ethical`, `qldjob`, `nzgovt` |

该“系统”会用自己的“语言”来回答问题；当系统的某些规则或参数显得不寻常时，Sweepy会对其进行相应的调整。例如：在 2026 年 12 月 1 日的测试中，选项 `sales associate` 返回了五张卡片（全部都是“地方法官”或“助理”的相关内容），但系统并未保留任何一张卡片；而选项 `sales` 返回了十二张卡片，其中系统保留了两张。现在，该系统要求输入与选项 `head_word: true` 相关的词语。此外，Sweepy 还为这些职位制定了自己的名称（如 `retail`、`shop`、`store`、`customer service` 等）；选项 `Shop Supervisor` 被定义为“销售工作”。如果用户设置了选项 `sources.locale_boards.queries`，那么该设置将覆盖之前的所有规则，并直接输出用户自己输入的内容。

有些招聘平台还会指定所需的响应时间。例如，Bayt的搜索页面大小为237 KB，从当前网络环境下载需要22秒，因此默认的20秒响应时间在数据加载完成前就已过期；现在该平台将响应时间设置为45秒。另一个名为Dubai的招聘平台在之前未找到任何职位信息，但在调整响应时间后找到了27个职位。MyCareersFuture也存在类似问题：单个职位信息的大小在135至253 KB之间，加载时间在8至13秒之间；因此，默认的20秒响应时间可能导致读取超时。某些平台使用机器人进行响应时会出现错误提示，而非显示“市场暂无职位”的信息。

一块覆盖了某国部分地区的板块，宣布了自己的状态为 “`regions`”。 `jobswa` 宣布了 `WA` 的存在；`qldjob` 则宣布了 `QLD` 的存在。 因此，对于悉尼或墨尔本的资料来说，这些内容都会被忽略（即不会被读取）；相关资料中根本不会包含关于这些城市的任何信息。 在大门之前…… 一份来自悉尼的报道中包含了三篇来自珀斯的文章。 国家委员会（编号：`ethical`）未指定任何特定地区作为处理对象，而是会回复所有澳大利亚用户的咨询/请求。

澳大利亚是覆盖难度最大的市场，原因在于该市场的招聘信息供应量非常有限（而非信息解析技术本身的问题）。数据统计截至2026年12月1日：使用代理SEEK进行查询时，Indeed、Adzuna、CareerOne、I Work for NSW和Jobs TAS均返回403错误代码；Jora、Workforce Australia和Career VIC在robots.txt文件中禁止了搜索引擎的访问；APS Jobs返回404错误代码；Careerjet虽然显示页面存在，但实际上并未提供任何招聘信息。能够成功获取招聘信息的平台包括：通过JobSpy查询的Indeed数据、Adzuna提供的免费API接口、Jobs WA（用于西澳大利亚公共部门招聘信息）、SmartJobs Queensland（用于昆士兰公共部门招聘信息），以及非营利组织Ethical Jobs。

在每位读者完成搜索后，每个城市的`sales associate`/`sales assistant`次搜索次数均被计入统计结果中。

| 城市 | 来自各职位板的招聘信息 | 该城市范围内 | 发布时间： |
|---|---|---|---|
| 悉尼 | 来自 Ethical Jobs 的职位编号为 13 的招聘信息 | 已查看 9 次 | 0 次互动（如评论或点赞） |
| Melbourne | 来自“Ethical Jobs”网站的13条内容（或信息）。 | 3 | 0 |
| 布里斯班 | 来自 Ethical Jobs 的职位 | 1 | 0 |
| 珀斯 | 来自 Ethical Jobs 的 13 个职位，来自 Jobs WA 的 3 个职位 | 2 | 3 |

“Ethical Jobs”这个平台清楚地展示了澳大利亚销售行业的相关信息——具体来说，就是慈善零售领域的工作机会。 这些来自悉尼的帖子（标记为 “`Shop Assistant`”）实际上是由位于布鲁克维尔地区的圣文森特·德保罗组织发布的。 萨里希尔斯（Surry Hills） 格雷斯坦斯（Greystanes）…… 莫斯曼（Mosman）…… 以及北帕拉马塔（North Parramatta）。 此外，在卡林巴（Caringbah）和格莱布（Glebe）地区，还有价格优惠的房源（价格标记为 `Store Manager`）。 位于瑞德尔梅尔的`Inside Sales Representative`…… 以及在帕拉马塔（Parramatta）中扮演的“`Customer Service Sales Specialist`”角色。 该网站的索引系统要求用户查询中包含的所有单词都必须被匹配到相应的结果中：当查询内容为 `sales associate` 时，系统没有找到任何匹配的结果（即返回了 0 个结果）；而当查询内容为 `sales` 时，系统找到了 30 个匹配的结果。 因此，董事会宣布结果为 `head_word: true`；正是通过该“别名列表”（alias list），才能将 `Shop Assistant` 认定为销售工作。

还有两个需要注意的限制：私营零售行业的招聘信息仍然可以在其他平台上找到（如SEEK和Indeed）；Sweepy平台仅通过Indeed获取这些信息（或者在用户免费使用Adzuna服务后也能查看）。另外，SmartJobs Queensland 是一个专门针对昆士兰州公共部门的招聘平台，其所有销售岗位的信息都来自Ethical Jobs，而非政府的官方招聘网站。

日志中提到，某些地区尚未建立专门的招聘平台，但系统仍会将其纳入统计范围（`Locale board MyCareersFuture serves SG; set sources.locale_boards.enabled: true to read it.`）。例如，某个国家虽然还没有自己的招聘平台，但在统计时仍会被记录在内。

在2026年12月1日，共统计了60个招聘平台的数据，每个大洲大约有10个平台被纳入分析。不过许多平台的数据被排除在外了，因为有些平台直接回复“无法提供相关信息”（即被视为拒绝回应）。

| 职位板 | 国家 | 回应情况 |
|---|---|---|
| SEEK, CareerOne | 澳大利亚、新西兰 | 使用代理进行申请（`403`）；该平台由机器人管理，而非人工客服 |
| 我在NSW、OCC Mundial、Catho、Pracuj.pl、CV-Library、TopCV、Monster、Snagajob、CareerBuilder工作 | 澳大利亚、墨西哥、巴西、波兰、英国、越南、美国 | 未收到任何回复（`403`） |
| JobStreet、JobsDB | 菲律宾、马来西亚、泰国、印度尼西亚、香港 | 根据实际情况选择使用 `403` 或 `404` 来表示所属国家/地区。SEEK 表示该平台的所有者。 |
| Dice、USAJOBS、HelloWork、GaijinPot | 美国、法国、日本 | `robots.txt`：禁止使用该搜索路径。 |
| Totaljobs、IrishJobs、Eluta | 英国、爱尔兰、加拿大 | 可能出现读取超时或TLS连接重置的问题。 |
| Jobindex | 丹麦 | 该网站的信息会在浏览器中直接显示；其中没有职位信息（HTML表示无职位信息）。 |
| Bumeran、Zonajobs、Laborum、Aptitus、Vagas.com.br | 墨西哥、阿根廷、智利、秘鲁、巴西 | 这些网站只是外壳框架，实际上并不提供职位信息。 |
| APS Jobs | 澳大利亚 | `404`。该网站的站点地图仅列出了页面信息，而非招聘信息。 |
| Careerjet | 澳大利亚 | `200`；该页面上没有发布任何职位信息。 |
| Talent.com Canada、Tanqeeb、AllJobs | 加拿大、埃及、以色列 | 每个页面最多显示五条招聘信息，且列表内容是通过客户端进行过滤的。 |
| hh.ru | Russia, Kazakhstan, Belarus, Uzbekistan | `403 forbidden` on `/vacancies` for every user agent, including a declared crawler. The site made an access decision, not a parsing error |
| JustJoin.it | 波兰 | `/api/offers` 返回 404 错误；对应的 JSON API 已被迁移。 |
| 英国公务员招聘信息 | 英国 | `<title>Quick Check Needed</title>` 该网站存在机器人检测机制（bot detection）。 |
| NEOGOV /GovernmentJobs | 美国、加拿大 | `robots.txt` 该网站禁止所有爬虫访问其内容。 |
| Wuzzuf, Emploi.ma | 埃及、摩洛哥 | 使用 Cloudflare 进行防护（`<title>Just a moment...</title>`）。 |
| Rekrute | 摩洛哥 | 这是一个简单的占位符（`403 access denied`）。 |
| PNet | 南非 | 在TLS握手过程中，连接会被重置。 |
| BrighterMonday | 肯尼亚、乌干达 | 这是一个仅包含JavaScript代码的列表，不包含任何数据内容。 |
| BrighterMonday TZ | 坦桑尼亚 | 该域名现在被重定向到一个招聘机构网站，而非职位发布平台。 |

ReliefWeb运营着一个API，该API负责将非政府组织（NGO）和联合国提供的援助信息传递到非洲所有国家。这可以说是ReliefWeb迄今为止所做的最具有影响力的扩展（即：此次API的推出使得其服务覆盖范围达到了前所未有的广度）。 它关闭了编号为`v1`的设备；编号为`v2`的设备拒绝了未经注册的请求（即来自编号为`appname`的设备的请求）；而编号为`You are not using an approved appname. Kindly request an appname from ReliefWeb`的设备则正常运行。 注册是免费的，并且所有注册信息都会被记录在案；因此，这应该被视为一个需要完成的步骤（而非需要绕过的障碍）。

Adzuna现已覆盖19个国家，用户只需使用一个免费账户即可访问这些国家的服务。适配器现在会直接从相应国家的数据库中获取配置信息（profile data），而非美国的数据库。这些国家包括：奥地利、澳大利亚、比利时、巴西、加拿大、瑞士、德国、西班牙、法国、英国、印度、意大利、墨西哥、荷兰、新西兰、波兰、新加坡、南非和美国。如果某个国家不在上述列表中，系统将无法提供该国的服务，并会显示提示信息`no site for NG`，而不会尝试从美国数据库中获取数据。

### <a name="reported-postings"></a>已发布的职位信息

**Sweepy** 会记录它所检测到的所有职位信息，并在下次扫描时跳过已记录过的职位。**Sweepy** 会将这些记录存储在 `~/.sweepy/history.db` 中，且每条记录都与特定的 **配置文件（profile）** 相关联。如果需要将记录存储在其他位置，可以将 `SWEEPY_HISTORY_PATH` 设置为相应的路径或存储方式。在 **Sweepy** 的 **设置（Sweep Settings）** 界面中，可以切换记录的开启/关闭状态以及设置数据的保留期限。

```yaml
history:
  enabled: true
  retention_days: 4   # 0 reports every posting on every run
  match: url+role     # url (strict) or url+role (default)
  path: null          # null uses ~/.sweepy/history.db
```

- **保留策略（Retention）是一种重新发布的机制。** Sweepy 会暂时隐藏某条招聘信息，直到满足特定条件（由 `retention_days` 标记），之后才会再次将其显示出来。处于“持续活跃”状态的招聘信息最多每四天更新一次。
- **匹配规则较为宽松（默认情况下）：** Sweepy 在去除跟踪参数和路径片段后，会对比URL的规范形式。如果无法通过URL匹配，则会依据职位的标题、公司名称和地点进行判断；因此，如果在其他职位板上重新发布相同的信息，仍会被视为同一个职位。若希望强制要求URL必须完全匹配，请将`match: url`的值设置为“true”。
- **仅统计有效的职位发布。** 一个职位发布只有在其URL通过验证后才会被记录在历史数据中。过期的链接永远不会从系统中消失。
- **使用 MCP（Media Control Protocol）进行呼叫的用户会获得相同的默认设置。** 根据`run_sweep`、`previously_seen_count`和`new_count`的报告可知这一点。 点击 `include_seen=true` 可查看之前的帖子；点击 `clear_history` 可将它们从记忆中删除。 `create_profile` 接受`history_config`。

### <a name="shift-schedule-and-credential-filters"></a>轮班、时间安排及资格筛选条件

搜索标题会显示职位板上的所有轮班信息。四个`search`设置可根据职位描述来进一步筛选结果：Sweepy会同时读取职位的标题和内容，仅保留那些在标题或内容中均未提及相关信息的职位。

```yaml
search:
  shifts: [first, second]           # allowed shifts; others drop
  schedules: [full-time]            # commitment pattern; never trips the shift filter
  credentials_required: [forklift]  # keep only postings that name one of these
  credentials_excluded: [CDL-A]     # drop postings that name one of these
```

- **轮班名称需与职位描述中使用的词汇一致。**`first`、`1st`、`day`、`second`、`2nd`、`afternoon`、`swing`、`evening`、`third`、`3rd`、`night`、`overnight`、`graveyard`分别对应一个具体的轮班；当职位描述中同时出现某个轮班名称和其他关键词时（`rotating shifts`、`on-call rotation`），`rotating`和`on-call`也会被识别为有效的筛选条件。
- **“轮班”和“时间安排”用于回答不同类型的问题。”`shifts`用于指定轮班的具体时间；`schedules`、`full-time`、`part-time`、`weekend`、`seasonal`则用于说明工作所需的投入时间或频率。无论将某个选项放在哪个位置，它都会被正确识别；因此，如果职位描述中仅写了“`full-time`”，也不会触发任何轮班筛选规则。
- **“沉默”意味着该职位信息不会被显示在报告中。** 如果某职位信息未指定任何班次安排，它将不会被记录在报告中；只有当职位信息中包含列表之外的班次安排时，Sweepy才会将其记录下来。
- **`credentials_required` 表示“包含任意一项”。** 如果职位信息的标题或正文中包含列表中的任意一个关键词，该职位信息就会被保留。
- **任何会导致报告为空的过滤规则都会被忽略。** 你永远不会收到由自己设置的过滤规则导致的空白报告；Sweepy会记录所有通过的职位信息。
- **所有过滤规则的执行结果都会被显示出来。** Sweepy会记录每个过滤规则删除了哪些职位信息，并将这些信息以特定的格式（`skipped_sources` 和 `kind: filter`）写入PDF文件中。

数据测量时间为 2026 年 12 月 1 日，基于来自六个公开信息源的 **522 条实时发布内容** 进行统计： `shifts: [first, second]` 删除了 **9**。 该过滤器的单轴版本共移除了 101 条数据；其中 82 条数据的评论内容仅为 “`full-time`”，没有其他任何信息。 `credentials_excluded: [CDL]` 没有删除任何数据（总共 522 条），这正是远程工程数据流应有的样子。

### <a name="channels-sweepy-leaves-to-you"></a>Sweepy 将这些渠道留给你处理

Indeed、ZipRecruiter、GovernmentJobs 和 Craigslist 都不支持自动化的信息提取功能。Sweepy 不会尝试绕过这些限制；它会根据用户提供的职位名称、位置和搜索范围生成相应的搜索链接，然后在扫描完成后在页面上显示“请自行搜索”这样的提示信息，并将这些链接以可点击的形式包含在生成的 PDF 文件中。`run_sweep` 会返回与 `handoff` 相同的职位列表。

```yaml
report:
  handoff: true        # false omits the block
  handoff_titles: 2    # links per channel, taken from the top of your title list
```

Indeed会自动处理地理位置参数（如城市名称），因此当用户输入的地址仅为邮政编码时，Sweepy会跳过Craigslist的搜索结果。

### <a name="adding-another-engine"></a>添加另一个引擎

1. 1. 创建一个名为`engine/adapters/<name>_adapter.py`的类，并将其继承自`ScraperAdapter`。
2. 2. 为`name`设置三个`supports_*`标志（flags），以及`default_concurrency`和`library`。
3. 3. 编写代码，使`preflight()`能够检查配置信息，并让`scrape()`返回一个DataFrame数据结构。
4. 将该功能注册到 `engine/adapters/__init__.py` 中。
5. 在 `engine/engines.py` 中对该功能进行详细描述，以便向导能够显示并安装它。
6. 在`engine/sweep_config.py`中添加一个配置块（config block），并在`engine/config.py`中为`_ENGINE_PROMPTS`添加一个提示（prompt）。
7. 将该软件包添加到 `requirements-engines.txt` 中，并将其作为 pyproject 的附加组件（extras）进行管理。
8. 首先单独测试适配器，然后在扫描过程中单独启用它。

调度器负责其余的工作：它根据名称来分配任务并设置超时时间；返回的任何数据都会被规范化处理。

## <a name="sectors"></a>行业/领域（Sectors）

并非所有人都会通过职位名称来搜索信息：仓库主管可能知道相关领域的名称，但不知道具体职位的名称；使用“warehouse manager”作为查询条件会遗漏`distribution center manager`、`fulfillment supervisor`和`receiving manager`这些关键信息。行业/领域会自动填充职位名称列表。

```bash
sweepy --profile profiles/warehouse_ops.yaml         # ships with sector 53
sweepy --profile profiles/my_search.yaml --sector 53 # add a sector to your own profile
sweepy --profile profiles/my_search.yaml --sector 53,43   # stack two
sweepy --profile profiles/my_search.yaml --sector all     # the whole catalogue
```

或者在配置文件中：

```yaml
search:
  sectors: ["53"]
  max_queries: 12
```

该目录涵盖了所有23个SOC（Security Operations Center）主要分类，每个分类对应一个文件（文件名以`data/sectors/`开头）。每个文件包含以下内容：

| 代码 | 行业 | 覆盖范围 |
|---|---|---|
| 11 | 管理层 | 高级职位 |
| 13 | 商业与财务运营 | 高难度 |
| 15 | 计算机与数学 | 高难度 |
| 17 | 建筑与工程 | 中等难度 |
| 19 | 生命科学、物理科学与社会科学 | 中等难度 |
| 21 | 社区与社会服务 | 中等难度 |
| 23 | 法律领域 | 低难度 |
| 25 | 教育与图书馆服务 | 中等难度 |
| 27 | 艺术、设计、娱乐、体育及媒体行业 | 高难度 |
| 29 | 医疗保健从业者及技术人员 | 高需求 |
| 31 | 医疗保健支持人员 | 高需求 |
| 33 | 保护服务人员 | 中等需求 |
| 35 | 与食品准备和供应相关的人员 | 高需求 |
| 37 | 建筑物及场地清洁与维护 | 中等难度 |
| 39 | 个人护理与服务 | 中等难度 |
| 41 | 销售及相关岗位 | 高难度 |
| 43 | 办公室及行政支持 | 高难度 |
| 45 | 农业、渔业和林业 | 低需求 |
| 47 | 建筑与采掘业 | 低需求 |
| 49 | 安装、维护与修理 | 中等需求 |
| 51 | 生产行业 | 中等需求 |
| 53 | 交通运输与物资运输 | 高需求 |
| 55 | 军事相关职位 | 低需求 |

**两个列表，一个价格。** 某个行业包含一个简短的职位列表（用于搜索），以及一个包含所有职位信息的列表。行业53会发送7次查询并识别37个职位名称；整个目录会发送190次查询并识别1,005个职位名称。只有用于搜索的职位列表才会按每个职位名称和每个地点计费，因此`search.max_queries`默认将其上限设置为12个职位名称。

**排除项需保持清晰明确。** “经理”这一职位名称会包含其他类型的经理职位；因此行业53会排除`product manager`、`project manager`、`account manager`等标签。当多个行业被组合时，如果其中某个行业包含该职位名称，则该排除项会被自动移除：例如，行业53排除`case manager`，而另有21个行业需要该职位名称，那么组合后的行业列表中仍会保留该职位名称。

**“覆盖范围标签”的含义正如其名。”`high`表示该领域的数据会被Sweepy平台所收录的职位板（job boards）显示；`low`则表示大部分招聘活动发生在没有公开职位信息的渠道中。**“数据量较少”这一描述指的是特定渠道的情况，而非整个招聘市场的状况。**在扫描开始前，系统会打印出这些标签，并列出涉及的数据较少的行业/领域名称。**

### <a name="build-a-field-profile-in-minutes"></a>在几分钟内创建一个字段配置文件

过去，创建一个新的招聘平台通常需要大约一小时的时间，但其中几乎没有任何时间用于实际编写代码。大部分时间都花在了两项任务上：一是确认哪些招聘网站仍在接收新职位信息；二是浏览搜索结果页面，以确保职位标题的显示是正确的。`tools/make_sector_profile.py`这个工具可以同时完成这两项任务。

```bash
python tools/make_sector_profile.py --sector 29 --name "Healthcare" \
  --location "New York, NY" --zip 10029 --radius 20 \
  --companies "Mount Sinai" "Northwell Health" \
  --workday cigna.wd5/cignacareers \
  --out profiles/healthcare.yaml --verify
```

它的功能如下（按顺序）：

1. 读取行业文件中的搜索关键词、已识别的别名、排除项以及工作时间安排信息。
2. 并行查询所有包含“`--companies`”的职位信息，并仅保留那些在职位平台上至少有一个招聘信息的平台；没有招聘信息的公司会被标记为“未找到”，不会被错误地列入结果列表中。
3. 3. 接受那些已经被你验证为有效的（标记为 `--workday`）的电路板，并拒绝那些不符合要求的（标记为 `tools/probe_workday.py`）电路板；同时，也会拒绝任何不属于类型 `tenant.wdN/Site` 的电路板。
4. 4. 编写一个带有注释的个人资料页面，其格式与 `profiles/warehouse_ops.yaml`（即行业搜索模块）相同：个人资料中的认证信息显示为 `must_have_skills`；所有已验证的任职经历也会被列出；同时，所有尚未添加任何任职经历的平台也会被显示出来（这些平台不会产生任何请求）。
5. 使用 `--verify` 功能，可以浏览所有经过验证的招聘平台，筛选出匹配的职位信息，并显示这些职位在各个平台上的分布情况；同时也会显示是否有任何被排除的职位出现在搜索结果中。如果某个招聘平台未被验证，程序会直接使用 JobSpy 进行搜索，并在输出中明确说明这一点（此时输出为 `1`）。


## <a name="connect-to-antigravity"></a>连接到 Antigravity

Sweepy 在 Antigravity 桌面应用程序内部运行，其功能分为两部分：MCP 服务器提供搜索工具，而 `/sweepy` 功能则添加了聊天功能（用于与招聘人员直接交流）。

**联系招聘人员**：打开 Antigravity 应用程序，开始聊天，并发送以下提示内容：

> 为我设置 Sweepy。注册其本地的 MCP 服务器（使用路径 `python <PATH_TO_SWEEPY>/server.py`），并安装来自 `<PATH_TO_SWEEPY>/skills/sweepy` 的相关技能组件。

Antigravity 会自动生成配置文件，并将技能文件安装到你的设备上。

**手动进行设置**：请按照以下步骤操作：

1. **添加 MCP 服务器**：进入 **设置**（齿轮图标）> **MCP 服务器**，然后添加一个名为 `sweepy` 的服务器。将对应的命令设置为 `python`，参数设置为 `["<PATH_TO_SWEEPY>/server.py"]`。
2. **安装相关技能。** 在 Windows 上，打开你的技能文件夹（路径为 `%USERPROFILE%\.gemini\config\skills`）；在 macOS 上，打开该文件夹（路径为 `~/.gemini/config/skills`）。将文件夹 `sweepy` 从文件夹 `skills/sweepy` 复制到相应的文件夹中，然后重启 Antigravity。
3. **进行搜索。** 在聊天框中输入 `/sweepy`。如果你想用更清晰的语言表达请求，可以发送这样的消息：“根据我位于 `C:/path/to/resume.pdf` 的简历，为我创建一个适用于远程技术写作岗位的配置文件，并执行我的第一次技能扫描（sweep）操作。”

Antigravity 使用与其它平台相同的 MCP 工具。关于 MCP 的集成信息，请参考 [MCP 集成](https://pvega62.github.io/software/zh/docs/sweepy/reference/mcp-integration) 页面，该页面涵盖了 Claude Desktop、VS Code 等所有支持的平台及工具列表。

### <a name="guided-setup-over-mcp"></a>通过 MCP 进行引导式设置

管理员的面试流程可以通过该工具实现。`profile_interview_questions`会返回面试中提出的全部17个问题，每个问题都包含其编号、对应的配置字段、是否为必填项以及该字段在用户已保存的配置文件中的默认值。需要逐个向用户展示这些问题，并将用户的回答按照问题编号传递给`create_profile_from_interview`。该工具会验证所有答案，解析用户的简历文件路径，并将处理后的信息写入到配置文件中（即YAML所指定的位置），这样在管理员的界面中就能看到基于聊天记录生成的完整配置文件了。若需要更新已保存的配置文件，请使用`profile_path`：未填写的答案会保留原有的值；而面试中未涉及的部分则保持不变。

`create_profile`会获取面试流程中剩余的所有界面内容。`boards`会从选择器中选取与各个招聘平台相关的信息（包括`locale_boards`、`free_api`和`keyed_api`中的数据）。`custom_platforms`负责生成数据汇总报告，`export_formats`和`output_dir`负责设置报告文件的名称，`timezone`负责指定报告文件的格式，`report_config`负责设置页面布局及卡片数量，`debug`负责启用日志记录功能。`sources_config`还会保存一些系统设置，例如代理使用的代理服务器、数据提供者的信息以及Workday系统的使用权限。

`engine_catalog` 提供了特工选择发动机所需的全部信息，但并不会替特工做出任何决定（即不会替特工选择具体的发动机）。 该列表详细列出了每一台发动机的安装状态、性能参数、飞行前的检测结果（即是否存在任何问题），以及它们被安装在哪些飞机上。 该列表还列出了所有负责特定地区（国家或州）的本地化管理委员会，以及每位母语读者为所对应国家/地区保存的“种子值”（seed value）。 该服务提供商会明确说明其服务覆盖的国家范围；同时，还会在相应国家名称后标注 “`serves_country`”（表示该服务不适用于该国家）。因此，代理人员可以清楚地了解到：Adzuna 的服务覆盖 19 个市场，而 USAJobs 仅在美国提供相关服务。 该电话报告的内容，其实与个人资料（profile）中已记录的信息相同（即个人资料中已经包含的相关信息）。 传递值 `profile_path`，从而根据该配置文件确定国家（country）和行政区划（subdivision）的相关信息。 或者，在任何配置文件（profile）被创建之前，系统会先处理输入值 `location` 和 `country`。 `configure_engines` 表示代理的选择；`engines` 用于替换 `sources.enabled`；`boards` 用于接收用户的输入（即用户的“选择”）；`locale_sites` 在确认每个国家对应的国家信息板（national board）符合用户的需求后，会激活这些信息板。 `dry_run` 表示该计划无需任何书面记录即可被验证为有效（即：该计划的可行性无需通过书面文件来证明）。 `create_profile` 接收相同的参数 `engines` 和 `locale_sites`。 一名代理人仅通过一次通话，就根据自己的判断来创建一个客户档案（即客户的详细信息）。

## <a name="agent-judgment"></a>代理的决策过程

Sweepy 根据求职者使用的词汇量来对职位信息进行评分，这个评分过程并不涉及任何模型或网络调用。相同的输入会得到相同的评分结果，该评分主要考察求职者的表达能力（而非其是否符合职位要求）。MCP 服务器将招聘人员的评估结果视为预期的处理流程。

当输入为 `run_sweep` 时，系统不会调用任何模型，而是直接返回 `assessment_mode: "agent"`、`assessment_required: true` 和 `assessed_count: 0`。随后，系统会独立地对每个职位进行评估（步骤 `get_jobs`），并将评估结果与求职者的简历进行对比（步骤 `submit_judgments` 和 `render_report`）。所有评估结果会被汇总到一个列表 `judgments` 中，以便通过一次调用完成对 24 个职位的评估。已评估的职位会显示在列表中（`NN% MATCH`），未评估的职位则保持原样（`NN% KEYWORD OVERLAP`）。

当输入为 `get_jobs` 时，系统会返回每份简历的解析后的文本。评分时参考的是这些文本内容，而不是简历中的个人资料信息（`must_have_skills` 和 `synonyms`），因为这些信息仅用于判断求职者是否满足职位的基本关键词要求。系统会按照招聘人员的阅读方式来解读简历：包括可转移技能、每个技能项的具体范围和经验年限、所涉及的领域以及相关工具等。评分标准也遵循职位发布方设定的申请者跟踪系统规则。如果解析器在简历的“经验”或“技能”部分找到某个关键词，该关键词将被视为有效证据；但如果该关键词出现在表格、页眉、页脚或侧边栏中，则其重要性较低。当申请链接中明确指出使用了某种 ATS（应用跟踪系统）时，`Sweepy` 会将其归类为相应的 ATS 类型，并记录下解析器的解析结果。

标签 `<0>` 用于描述候选人的资格要求；因此，与就业相关的细节（如兼职时长、合同类型、工作地点等）应记录在标签 `<1>` 中。只有当候选人的技能或经验不符合职位要求的条件时，该职位的评分才会下降。评分实际上反映的是候选人与职位的匹配程度，而非其是否能够立即入职。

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

Sweepy 功能用于获取在线作品集的内容（包括标题和链接）。如果目标页面拒绝响应请求，该工具会保留链接并跳过相关内容的展示。PDF 格式的作品集会直接显示其内容；CSV 和 JSON 格式的数据则会包含额外的信息（`portfolio_url`、`portfolio_pieces`、`portfolio_highlight`）。

要将作品集添加到已保存的个人信息中，需通过 MCP 调用 `set_portfolio` 函数或完成相应的向导操作。无界面的设置方式仅支持使用 `--portfolio` 和 `--portfolio-track` 参数。

函数 `render_report` 需接收一个参数 `playbook`，用于指定作品的展示格式（例如纯文本形式）。在处理数据时，Sweepy 会自动替换其中的特殊字符（如 “&”），并将换行符转换为普通文本。`**bold**` 参数用于设置文本的显示样式（例如加粗显示），同时尖括号会被转换为普通文本。Sweepy 会将处理后的数据存储在会话中，后续渲染时会优先使用这些预存的数据而非重新生成的内容；开始新的扫描任务会清除之前的存储信息。

在 `agent` 模式下，`render_report` 参数用于指定报告的生成规则（例如是否包含混合类型的信息）。如果未提供评估结果，系统会返回错误信息并列出未评估的职位 ID。需要仅显示关键词信息的个人资料应设置 `report.assessment: "keyword"` 参数；通过命令行运行时，系统还会检测关键词的重复情况（因为没有人工审核人员提供判断结果）。当规则需要应用于所有个人资料时，请设置 `SWEEPY_REQUIRE_JUDGMENTS=1` 参数；同样地，该参数也适用于 `export_report` 函数。

“实时扫描”功能会持续一分钟或更长时间地从招聘网站上抓取数据。该功能由MCP服务器在后台执行。`run_sweep`表示等待时间，最长为45秒；之后系统会返回`sweep_status: "running"`并附带`job_id`（可能表示扫描结果或其他状态信息）。系统会不断进行轮询（`get_sweep_status`），直到获取到完整的扫描结果（`completed`）。即使客户端断开连接，扫描过程也会继续进行。如果某些工具的超时设置较短，可以调整`SWEEPY_MCP_WAIT_SECONDS`以缩短等待时间。

- 由MCP创建的职位配置文件会使用内置的搜索引擎，同时也会使用用户安装的可选搜索引擎；这些搜索引擎需要通过默认的配置检查。
- 可以通过`sources_config`来明确指定要使用的搜索引擎。
- 使用OpenRoles平台时，每家公司都需要提供一个唯一的标识符（slug）。

助手可以使用其搜索工具来验证结果并填补信息空白。它需要将未检查的来源和职位信息与雇主的职业页面进行比对；对于已验证但缺失的信息，应将其补充完整；对于无法访问的职位信息，应标注为“未验证”。如果无法确认所有信息的准确性，必须予以说明。

请参阅[关于MCP集成的文档](https://pvega62.github.io/software/zh/docs/sweepy/reference/mcp-integration)以获取设置步骤。

所有的MCP工具都会发布只读性、非破坏性的提示信息（这些提示在工具被调用前会被兼容的客户端读取）。

## <a name="before-you-upload-your-resume"></a>在上传您的简历之前，请先……

网站的布局会直接影响Sweepy能够读取的文本量。使用双栏设计、表格或扫描后的页面会扰乱引擎对文本的解析，从而降低你的评分。使用单栏、格式清晰的文本能更可靠地被读取，而且求职者跟踪系统也是按照这种方式来处理信息的。

在进行第一次扫描之前，请先阅读[简历格式化技巧](https://pvega62.github.io/software/zh/docs/sweepy/guides/resume-tips)。

## <a name="documentation"></a>文档说明

### <a name="getting-started"></a>入门指南

- [简介](https://pvega62.github.io/software/zh/docs/sweepy/intro)
- [安装](https://pvega62.github.io/software/zh/docs/sweepy/installation)
- [配置](https://pvega62.github.io/software/zh/docs/sweepy/setup)
- [首次运行扫描任务](https://pvega62.github.io/software/zh/docs/sweepy/first-sweep)
- [了解您的搜索结果](https://pvega62.github.io/software/zh/docs/sweepy/understanding-results)
- [关于地区设置的注意事项](https://pvega62.github.io/software/zh/docs/sweepy/locale-caveats)

### <a name="resumes-and-match-scores"></a>简历与匹配评分

- [简历格式化技巧](https://pvega62.github.io/software/zh/docs/sweepy/guides/resume-tips)
- [评分规则与限制](https://pvega62.github.io/software/zh/docs/sweepy/guides/scoring-and-limits)

### <a name="command-and-configuration-reference"></a>命令与配置参考

- [命令及参数说明](https://pvega62.github.io/software/zh/docs/sweepy/reference/cli-reference)
- [配置设置指南](https://pvega62.github.io/software/zh/docs/sweepy/reference/configuration-reference)
- [招聘来源与平台](https://pvega62.github.io/software/zh/docs/sweepy/reference/sources-and-platforms)
- [行业分类](https://pvega62.github.io/software/zh/docs/sweepy/reference/sectors)
- [与 MCP 的集成](https://pvega62.github.io/software/zh/docs/sweepy/reference/mcp-integration)
- [MCP 工具参考](https://pvega62.github.io/software/zh/docs/sweepy/reference/mcp-tool-reference)
- [开发者参考文档](https://pvega62.github.io/software/zh/docs/sweepy/reference/developer-reference)

## <a name="legal-and-responsible-use"></a>法律与责任使用规范

Sweepy工具会抓取公共职位板和职位板提供的API数据。请注意，这种行为可能违反某些平台的服务条款；在使用该工具前，请务必仔细阅读相关条款。

- 仅限用于**个人求职**目的，禁止用于批量收集或重新分发数据。
- 遵守速率限制：Sweepy会在发送请求时设置友好的用户代理（User-Agent），并在请求之间添加短暂的延迟。您可以通过环境变量 `SWEEPY_SOURCE_DELAY` 来增加延迟时间。
- 法律建议除外：Sweepy不提供任何法律建议。

数据抓取会涉及使用 [`python-jobspy`](https://github.com/Bunsly/JobSpy)、[`hirehunt`](https://pypi.org/project/hirehunt/)、[`openroles`](https://pypi.org/project/openroles/) 和 [`jobdrop`](https://pypi.org/project/jobdrop/) 等工具或服务。每个项目都会发布自己的使用说明。抓取 Google Jobs、LinkedIn、Indeed 和 Glassdoor 的数据可能会违反这些平台的服务条款。通过付费代理或托管服务来转发请求，只会改变请求的来源，而不会影响平台是否允许此类操作。

## <a name="license"></a>许可证：

Sweepy 是根据 [MIT 许可证](../LICENSE) 进行发布的。
