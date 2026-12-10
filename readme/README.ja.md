<div align="center">
<pre>
████  █   █  ████  ████  ████  █   █
█     █   █  █     █     █  █  █   █
████  █ █ █  ███   ███   ████   █ █ 
   █  ██ ██  █     █     █       █  
████  █   █  ████  ████  █       █  
</pre>
</div>
<h1 align="center">Sweepy：マルチエンジン求人検索とスコアリング</h1>

<p align="center">
  <strong>より賢く、より良く、より速く、より強く検索しましょう。</strong><br>
  主要プラットフォームを横断した並列ジョブスクレイピング、履歴書の自動スコアリング、ランク付けされたレポート。
</p>

<p align="center">
  <a href="https://github.com/pvega62/sweepy/actions"><img src="https://github.com/pvega62/sweepy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white" alt="Python 3.10 以降"></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT ライセンス"></a>
  <a href="https://m8ven.ai/mcp/pvega62-sweepy-07ewva?s=readme"><img src="https://m8ven.ai/badge/mcp/pvega62-sweepy-07ewva?v=a2ea0bac35a4ed6e7512771f55ab2271" alt="M8ven Score"></a>
</p>

<p align="center">
  <a href="#quick-start"><strong>クイックスタート</strong></a> ·
  <a href="#features">機能</a> ·
  <a href="#job-engines">求人エンジン</a> ·
  <a href="#portfolio-support">ポートフォリオ対応</a> ·
  <a href="#documentation">ドキュメント</a> ·
  <a href="https://github.com/pvega62/sweepy/issues/new">問題を報告する</a>
</p>

<p align="center">
  <a href="../README.md">English</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.hi.md">हिन्दी</a> · <strong>日本語</strong> · <a href="README.ar.md">العربية</a> · <a href="README.zh.md">简体中文</a>
</p>

---

Sweepyは無料のツールで、求人ボードを検索し、各求人情報をあなたの履歴書と照合して評価します。企業の採用情報サイトや求人ボードの内容を読み取り、重複したり期限切れになった求人情報を除外した後、ランキング付けされたレポートを作成します。プロフィールを変更することなく、一度の検索で重複チェックをオフにすることも可能です。セットアップウィザードでは、検索設定、プロフィールの編集、Sweepyのツールボックス内の機能（エンジンや情報収集システムの管理など）を行うことができます。

> 現在のバージョンおよびリリース履歴については、**[CHANGELOG.md](../CHANGELOG.md)**を参照してください。

## <a name="features"></a>機能

- **複数の場所を同時に検索します。** Greenhouse、Ashby、Lever、Workable、Workday、SmartRecruiters、Personio、Rippling、Built In NYC、Computrabajo、シンガポール、ドイツ、スウェーデン、イギリス、カナダ、コロンビア、ブラジル、アラブ首長国連邦、ナイジェリア、ガーナ、ケニア、南アフリカ、チュニジア、オーストラリア、ニュージーランドの各求人サイト、および6つの公開されているリモートワーク関連の情報源から求人情報を収集します。これらのサイトを利用するためにアカウントやAPIキー、有料プランは不要です。
- **お住まいの地域に限定してください。** 都市名、州名、場所の一覧、またはZIPコードと半径を指定してください。Sweepyはその範囲外にある求人情報を除外し、除外した件数を報告します。各場所の設定はそのままにしておき、検索範囲は全国に設定されます。
- **米国以外でも利用可能です。** GeoNamesの地名辞典に記載されているすべての国（`London, UK`、`Santo Domingo, Dominican Republic`、`Kowloon, Hong Kong`、`Timbuktu, Mali`）で利用できます。半径の単位はキロメートルであり、ZIPコードは無効となります。各検索は該当国のIndeedサイトに送信されます。Indeedがサービスを提供している国については[米国以外](#outside-the-united-states)をご覧ください。海外でのプロフィール設定に関する注意事項については[Locale caveats](https://pvega62.github.io/software/ja/docs/sweepy/locale-caveats)を参照してください。
- **フィールドのタイトルリストを埋めます。** `search.sectors` は23のSOC主要グループのいずれかを示し、Sweepyはそのフィールドのタイトルを検索して関連する役割名を認識します。Sector 53は7つのクエリを送信し、37の役割を認識します。全カタログでは190のクエリが送信され、1,005の役割が認識されます。
- **ボードが失敗しても処理を続けます。** 各エンジンにはタイムアウトとサーキットブレーカーが設定されます。1つのエンドポイントが失敗しても、実行が止まったり、同じリクエストが5回繰り返されたりすることはありません。
- **名前を指定しなくてもボードを見つけます。** `sweepy --discover-boards` は、手作業での編集を必要としない情報源からATSリストを拡張します。対象は、Hacker Newsの採用スレッド、Ashby自身の顧客ページ、前回のスイープで見つかったすべての雇用主、そしてurlscan.ioのテナントスキャンです。テナントディレクトリを公開しているATSは存在しないため、これがそれに最も近いものです。404または410を返したボードは7日間記録されてスキップされ、403、429、タイムアウトではボードが退役することはありません。
- **所有する検索APIを通じてボード上の求人を検索します。** `Sweepy's Toolbox → Set up API search`はBrave、Tavily、またはSearXNGのキーをオペレーティングシステムのシークレットストアに保存します。プロフィールにもファイルにも保存しません。Sweepyはそれらのエンジンにボードホスト上の求人を問い合わせ、選択したケイデンスでクエリのペースを調整し、回答を24時間キャッシュします。キーがない場合、このレイヤーは何も行わず、コストもかかりません。
- **あなたが考える通貨で支払われます。** カナダの一括検索では、Job Bank からは CAD、LinkedIn からは USD を読み取り、カードにはその両方が表示され、換算後の金額には為替レートの日付が明記されます。換算によって求人情報自体の金額が変わることはなく、求人情報が削除されることもありません。別の通貨での金額は常に保持されます。
- **ご要望に応じてエンジンを追加します。** ターミナルから離れることなく、HireHunt、openroles、またはjobdropをインストールしてください。提供されているすべてのエンジンは無料です。
- **各求人情報をあなたの履歴書と照合して評価します。** PDFやWord形式の履歴書の内容を読み取り、その内容が求人情報とどれだけ一致するかを測定します。
- **期限切れのリンクを除外する。** 各URLをチェックし、もはや存在しない求人情報を削除する。
- **複数の求人情報が存在するかをチェックします。** 求人情報のタイトル、会社名、所在地を正規化した形で比較します。求人ボードが異なるURLを使用していても同様です。`--no-dedupe`を渡すことで、一度の処理ですべての求人情報を保持します。
- **既に見た求人情報はスキップします。** 毎日のスキャンでは、昨日のリストではなく新しい求人情報が報告されます。Sweepyは過去4日間に報告された求人情報を非表示にします。`--include-seen`を指定すると、その情報を再表示させることができます。
- **適切な履歴書にルーティングします。** 各求人をその役割向けに作成した履歴書トラックに送り、カードにカラーバッジでラベルを付けます。
- **あなたのポートフォリオは、あらゆる意思決定の基盤となります。** Sweepyをオンラインポートフォリオ、またはローカルのPDF、Word、Markdown、テキストファイル、またはHTMLファイルに向けて使用してください。各カードには、そのポートフォリオの内容が一覧表示されます。複数の職種に応募する場合は、履歴書ごとに別々のポートフォリオを用意してください。
- **使えるレポートを作成します。** クリック可能なリンクが付いたカード形式のPDFを1ページ分生成し、追跡用にCSVファイルおよびJSONファイルも提供します。
- **CSVを応募管理ツールに変換する。** CSVファイルの末尾には`date_applied`、`status`、`interview_stage`、`offer_amount`、`offer_date`、`follow_up_date`、`contact`、`notes`といったプレースホルダーが含まれています。これらをExcel、Google Sheets、またはNotionを使って入力してください。Sweepyは同じプロフィールのデータを後続の処理に自動的にコピーします。PDFファイルには、各応募情報に応募リンクが付いたランキング付きの一覧表が表示されます。スプレッドシートでは、PDFのカード数を超える応募情報も管理でき、各応募に対して行った処理内容も記録されます。列を非表示にするには`export.tracking: false`を使用してください。

## <a name="quick-start"></a>クイックスタート

**Python 3.10以降**が必要です。Python 3.13では、一部のパッケージをソースからビルドする必要があります。その場合は、Microsoft C++ Build Toolsも事前にインストールする必要があります。[Sweepyのインストール方法](https://pvega62.github.io/software/ja/docs/sweepy/installation)を参照してください。

```bash
git clone https://github.com/pvega62/sweepy.git
cd sweepy
pip install -e .
sweepy
```

`pip install -e .`はすべてのコア依存関係をインストールし、Python Scriptsフォルダに`sweepy`コマンドを登録します。シェルがPATHからそのフォルダを認識できるよう、ターミナルを一度開き直してください。ウィザードを開始するには`sweepy`を実行するか、`sweepy --run`などのコマンドオプションを追加してください。`python swee.py`でスクリプトを直接実行することもできます。

### <a name="check-changes-before-pushing"></a>プッシュ前に変更を確認する

テストツールを一度インストールします:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
```

このチェックアウトでpre-pushフックを有効にします:

```bash
git config core.hooksPath .githooks
```

macOSまたはLinuxでは、`chmod +x .githooks/pre-push`も実行してください。

各プッシュの前に、フックは次の処理を行います:

- Ruffを実行します。
- カバレッジ付きで全テストスイートを実行します。
- いずれかのチェックが失敗した場合、プッシュを停止します。

フックは実際に動作する最初のインタープリターを使用し、`python`、`python3`、次に`py -3`を試します。このフォールバックはWindowsで重要です。Microsoft Storeのエイリアスが、Ruffが起動する前に終了コード9009で終了するスタブで`python`を隠すことがあるためです。

GitHub ActionsはUbuntu上でPython 3.10、3.11、3.12もチェックします。

この1つのコマンドで4つの組み込みエンジンが手に入ります。ウィザードは必要に応じて3つのオプションエンジンを提供し、2つ目のrequirementsファイルを手動でインストールする必要はありません。

代わりに互換性のあるすべてのエンジンを事前に取得するには、同じコマンドに1つのフラグを追加します:

```bash
pip install -e ".[all-engines]"
```

HireHuntおよびopenrolesを1つの解決策として追加します。`jobdrop`は除外されます。なぜなら、そのメタデータがJobSpyの隣に表示されないからです。33の求人ボードを利用したい場合は`sweepy --install-engines jobdrop --allow-engine-conflicts`を使用してインストールしてください。[Jobエンジン](#job-engines)のセクションではこれら両方の方法について説明しています。

アメリカ合衆国外の半径範囲は「`data/geo/cities.csv`」と表記され、チェックアウト処理ではその範囲も含まれます（`data/geo/countries.json`の隣に表示）。GeoNamesには人口15,000人以上の都市がリストアップされており、これによりほとんどの雇用市場がカバーされています。データの更新が必要な場合にのみ再構築してください。リポジトリ内のサイズは3.2MBです。

```bash
python tools/fetch_geo_data.py --all
```

`--all`は、米国のZIPファイルや都市情報も処理しますが、これらはチェックアウト処理から除外されます。米国に関する情報は、該当する国や都市のデータが存在するまで、国や都市のテーブルを参照します。

`sweepy`を実行すると、ウィザードのタイルベースのランチパッドが開きます。矢印キーで**Start Sweep**、**Build Profile**、**Load Profile**、**Sweep Settings**、**Sweepy's Toolbox**、**Exit Sweepy**の間を移動し、Enterを押します。タイルのサブタイトルは**Run your job search now**や**Open a search you saved**のように、動作を平易な言葉で示します。**Load Profile**では、次のスウィープで使用する保存済みプロフィールを選択できます。ツールボックスにはプロフィール編集、エンジン管理、デバッグログ、ヘルプ、最近のログ、ドキュメント変換、更新が含まれます。**Build Profile**では名前、希望職種、場所、履歴書のパスを収集します。ウィザードは完了時にプロフィールを保存します。プロフィールを直接編集するには`sweepy --setup --profile profiles/your_profile.yaml`を実行します。

サブメニューは**← Back**で開き、元のメニューに戻ります。Escキーも同様の機能を果たします。質問に答える際にEscキーを押すと、前の回答が再表示されます。サブメニュー内ではEscキーで一つ上位のメニューに移動します。ウィザード画面ではEscキーで画面を閉じます。Ctrl+Cキーでどこからでもプログラムを終了できます。

バージョンがリリースされたときに新しいコードを取得するには、次を実行します:

```bash
sweepy --update
```

SweepyはGitリモートリポジトリをチェックし、チェックアウト内容を自動的に更新します。既にインストールされている`requirements.txt`やその他のエンジンも再インストールされます。未コミットの変更がある場合はチェックアウト内容の変更を拒否します。新しいバージョンを確認したい場合は`sweepy --check-update`を使用してください。

次に、最初のスウィープを実行します:

```bash
sweepy --run
```

`--run`は最後に保存したプロフィールを使用して検索を行います。別のプロフィール名を設定するには`sweepy --profile profiles/your_profile.yaml`を使用してください。

プロフィール設定を編集せずに、1回の実行で重複チェックをオフにします:

```bash
sweepy --run --no-dedupe
sweepy --profile profiles/your_profile.yaml --no-dedupe
```

デフォルトでは、Sweepyは異なる求人ボードで同じ標準化されたタイトル、会社名、所在地が表示されている場合でも、その求人情報を1つのみ保持します。Model Context Protocol（MCP）の`run_sweep`ツールでは、実行ごとに同じ設定を上書きするために`deduplicate=false`を使用できます。

Sweepyは過去の検索結果も非表示にできます。再度確認したい場合や最初からやり直したい場合もあります。

```bash
sweepy --run --include-seen      # report earlier postings too
sweepy --run --reset-history     # forget them, then sweep
sweepy --reset-history           # forget the last profile's history and exit
```

ボードリストを増やすか、以前のスウィープで除外されたものを再確認します:

```bash
sweepy --discover-boards                     # names and indexes, no seed file
sweepy --discover-boards --deep              # add the paced Wayback CDX walk
sweepy --discover-boards --platforms lever --limit 40
sweepy --run --recheck-boards                # ignore the seven-day dead registry
```

スウィープはデフォルトでステージヘッダーと終了ブロックを出力し、何も返さなかったソースを1行ずつではなく1行にまとめます。より多くまたは少なく表示するには:

```bash
sweepy --run --verbose-sources   # one line per source, board, and URL
sweepy --run --quiet             # stage headers and the closing block only
```

プロフィールで`log.console`を`verbose`または`quiet`に設定し、フラグを省略します。保存された検索認証情報を削除するには`sweepy --forget-search-key`を使用します。

Sweepyをスクリプト化する際に、プロンプトなしでプロフィールを作成または更新します:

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

Sweepyはファイルを書き出す前に有効なエンジンを確認します。必要なフィールドが欠落している場合、その理由とともにすぐにエラーが発生します。インタラクティブなウィザードでは、OpenRolesの会社名を空白のままにしてそのエンジンをスキップできます。OpenRolesは名前付けられた求人ボードのみを検索します。OpenRolesを有効にする非インタラクティブなプロフィールには依然として`--openroles-companies`が必要です。非インタラクティブな設定項目には`--sources`、`--jobspy-sites`、`--hirehunt-sources`、`--jobdrop-sites`、`--openroles-companies`、`--timeout`、`--cache-ttl`、`--no-cache`、`--history-days`、`--no-history`、`--job-tracking`、`--no-job-tracking`が含まれます。

プロンプトやツール呼び出しよりもエディターを好む場合は、プロフィールファイルに入力します:

```bash
cp profiles/template_custom.yaml profiles/my_search.yaml
# replace the four REQUIRED values, then run the copy
sweepy --profile profiles/my_search.yaml
```

テンプレートには各設定項目のデフォルト値が記載されています。Sweepyは処理開始前にユーザーの名前、職種、所在地を表示します。入力ミスがある場合は最初の出力結果に表示されます。

ウィザードを開かずに履歴書やメモファイルをPDF形式に変換できます。

```bash
sweepy --convert path/to/resume.docx
```

`--convert`は`.docx`、`.doc`、`.txt`、`.md`、`.pdf`形式のファイルを受け付けます。変換後のPDFファイルは元のファイルと同じ場所に保存され、最終的なファイルパスも表示されます。

検索には30秒から90秒かかります。Sweepyは処理進行中に進捗状況を表示します。

1. 1. **プロフィールを読み込みます。**
2. 2. 有効にしたプラットフォーム全体で**求人を検出します**。
3. 3. **リンクを検証し**、期限切れのものを除外します。
4. **各職種を採点** あなたの履歴書と照らし合わせて。
5. 5. **レポートを作成します。**

## <a name="what-you-get"></a>レポートを生成する

各実行処理では、日付がタイムスタンプとしてファイル名に追加され、`results/`フォルダに保存されます。以前に生成されたレポートはそのまま残ります。MCPを通じて実行される処理では、ファイル名に`mcp`が追加されます（例：`paralegal_nyc_mcp_2026-10-27-223115.pdf`）。このタイムスタンプはマシンの時計に基づいています。`export.timezone`を設定することで、ファイル名の形式を別のゾーンに合わせることができます。

- **PDFレポート。** 役割ごとに1枚のカードで、マッチスコア順に並べ、給与、福利厚生、応募リンクを含みます。
- **CSVファイル**：各カード情報、求人情報の全文、およびSweepyが後続の処理でコピーする8つのジョブ追跡用列が含まれています。Excel、Google Sheets、またはNotionで開いてください。より小さなファイルサイズにしたい場合は、`export.description_chars`を正の数に設定してください。カットされたデータの末尾には、省略された文字数が記載されたメモが付きます。
- **JSON形式のファイル**。他のツールでも読み取れる同じデータが格納されています。

[サンプルPDF](../docs/sample_report.pdf)を開いてください。または、[ページ1を画像として表示](../docs/sample_report.png)してください。

## <a name="job-engines"></a>ジョブエンジン

Sweepyには4つのエンジンが搭載されており、さらに3つをダウンロードすることができます。`ats`エンジンは応募者管理システム（ATS）を直接読み取ります。どのエンジンを使用しても、プロフィールの表示内容は同じです。

| エンジン | 可用性 | スクレイピング対象 | プロキシ | User-Agent | 説明 |
|---|---|---|---|---|---|
| `jobspy` | ビルトイン | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, Bayt, Naukri, BDJobs | はい | はい | トグル |
| `ats` | ビルトイン機能 | Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Recruitee, Personio, Rippling, BuiltinNYC, Computrabajo | なし | なし | 常に |
| `free_api` | ビルトイン（Built-in） | Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas, Working Nomads | いいえ | いいえ | 常に |
| `keyed_api` | 統合されており、無料で利用可能 | Adzuna, Jooble, USAJobs, Findwork | いいえ | いいえ | 常に |
| `hirehunt` | ダウンロード | LinkedIn、Indeed、Naukri、Internshala、Unstop、および6つの求人サイト（Google Careers、Amazon、Meta、Apple、Netflix、Microsoft） | いいえ | いいえ | 常に |
| `openroles` | ダウンロード | Greenhouse、Lever、Ashby、Workdayの各求人ボード | いいえ | いいえ | 常に |
| `jobdrop` | ダウンロード | Google、Wellfound、Workday、iCIMS、Dice、USAJobsを含む33の求人ボード | はい | はい | オン/オフ切り替え可能 |

これらの行には、各エンジンが要求する情報の名称が記載されています。どのような回答が得られるかは、使用しているネットワークによって異なります。LinkedInではアカウントなしでも求人情報を取得できます。IndeedおよびGlassdoorでは自動化されたリクエストの前にボットによるチェックが行われ、ZipRecruiterではすべての求人検索に対して`403`という応答が返されます。典型的な「スウィープ」処理ではLinkedIn、Google Jobs、ATS（Application Tracking System）から情報を収集しますが、これら3つのサイトからは何も返されません。Sweepyでは情報が返されない各ソースを記録し、PDF出力ではその空白部分がカウントの横に表示されます。以下のセクションでは、それぞれの処理にかかる費用や`ats`ルートがどのように対応しているかが説明されています。

`jobdrop` は JobSpy とのメタデータ競合を報告します。`curl-cffi<0.8` を固定していますが、JobSpy は `curl_cffi>=0.16.2` を要求しています。この固定は古くなっています。`jobdrop` は新しいライブラリでも正常に動作し、そのライブラリには、使用するすべての偽装プロファイル（`safari17_2_ios`、`chrome120`、`chrome124`）が依然として含まれています。

単純に`pip install`を使用してもうまくいきません。`--install-engines all`を使用すると`jobdrop`が除外されてしまいます。サポートされている方法でインストールするには`--allow-engine-conflicts`を追加してください。Sweepyは`--no-deps`を使って`jobdrop`をインストールし、その後他の要件も解決するため、`curl_cffi`はJobSpyのバージョンのままで済み、両方のエンジンが動作します。

```bash
sweepy --install-engines all
sweepy --install-engines openroles
sweepy --install-engines jobdrop --allow-engine-conflicts
```

`pip check`の設定後も、`jobdrop`の古い上限値が引き続き表示されています。この警告は実行中のコードではなく、メタデータに関するものです。

または、ウィザードを開いて**Sweepy's Toolbox**を選択し、次に**Download job engines**を選択します。その画面には各エンジンのボードとインストール状態が一覧表示されます。`pip`を実行する前に確認を求めます。プロフィールの作成中に不足しているエンジンを選択すると、ウィザードが同じダウンロードを提供します。Sweepyは確認なしにインストールを実行することはありません。

### <a name="free-public-feeds"></a>無料のパブリックフィード

`free_api`は、Remotive、RemoteOK、Arbeitnow、Jobicy、Himalayas、Working Nomadsといった6つのエンドポイントからデータを取得します。キーやアカウント情報、ブラウザの設定は不要です。1回のスキャン処理ごとに各フィードから1件のリクエストが送信されます。Jobicyでは検索キーワードが`tag`として使用されます。残りの5つのエンドポイントでは、指定された期間内の最新の求人情報が公開されます。

このエンジンはオフの状態で開始します。2026-12-01に測定した、フィードごとに1回の新しいスウィープでは、**542件の求人が読み取られ、これらのプロフィールが検索する14のテクニカルライター職種や7つの倉庫職種のいずれにも一致はゼロ**でした。同じスウィープで、リモートのエンジニアリング、デザイン、マーケティング職種については**170件の一致**が返され、それぞれに完全な本文が含まれていました。職種がこれらのファミリーに合う場合にオンにしてください:

```yaml
sources:
  free_api:
    enabled: true
    providers: [jobicy, remoteok, working_nomads]
```

2つの制限はSweepyではなく、出版社によるものです。Remotiveは合計16件の求人情報を公開しており、`search`パラメーターを無視しています。各検索結果は同じ情報を表示します。Arbeitnowは`429`を使用してページごとに情報を返し、Sweepyは1ページあたり300件の求人情報を表示します。

### <a name="keyed-aggregators"></a>キー入力型の集計サービス

`keyed_api` は、無料のアクセスキーを提供する4つの集約サービス（Adzuna、Jooble、USAJobs、Findwork）を示しています。Adzunaは19カ国にわたる求人情報を索引化しており、給与範囲も表示されます。Joobleは何千もの雇用主の求人情報を提供しています。USAJobsには他のサービスでは取得できない連邦政府の求人情報が掲載されています。Findworkはリモートワーク向けの求人情報を索引化しています。

そのキーは環境変数に格納されており、プロフィール内には含まれません。プロフィールはサービスの名称を示すものです。「sweep」はその環境変数の値を読み取ります。セッションごとに一度だけその値を設定してください。

```bash
export JOOBLE_API_KEY=your-key          # PowerShell: $env:JOOBLE_API_KEY = "your-key"
sweepy --check-keys
```

| サービス | 環境変数 | 無料キー |
|---|---|---|
| Adzuna | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | https://developer.adzuna.com/ |
| Jooble | `JOOBLE_API_KEY` | https://jooble.org/api/about |
| USAJobs | `USAJOBS_API_KEY`, `USAJOBS_EMAIL` | https://developer.usajobs.gov/apirequest/ |
| Findwork | `FINDWORK_API_TOKEN` | https://findwork.dev/developers/ |

USAJobsはキーをメールで送信しますが、そのエンドポイントでは`USAJOBS_EMAIL`の横に`USAJOBS_API_KEY`として指定されたアドレスが必要です。アドレスが欠落している場合や一致しない場合は`401`という応答が返されます。

`sweepy --check-keys`は各サービスについて1行ずつ情報を出力します。その内容は`ready (ADZUNA_APP_ID, ADZUNA_APP_KEY)`か、サインアップ用のリンクが必要な変数です。キーと値のペアは決して出力されません。

`sweepy --check-keys --live`はさらに一歩進み、各準備が整ったサービスに対して実際のデータを3行分要求し、その結果として返された内容（`USAJobs: key accepted, 3 rows for 'administrative'`、`USAJobs: key rejected`、または`USAJobs: call limit reached (429)`）を出力します。環境内に存在するキーであっても、サービスが受け入れるキーとは限らず、受け入れられない場合はスキャン中に「カバレッジギャップ（coverage gap）」として表示されます。

プロフィール内のサービス名を記載し、`enabled`を使用してください：

```yaml
sources:
  keyed_api:
    enabled: true
    providers: [adzuna, usajobs]
```

変数が設定されていないサービスを指定したプロフィールは、最初のリクエストの前に停止し、変数とサインアップページを表示します。サービスが拒否したキー、または1日の呼び出し上限に達した場合は、カバレッジのギャップを記録し、スウィープは他のサービスで続行します。このエンジンはオフの状態で開始します。キーが設定されていない場合、デフォルトのスウィープはこのエンジンにリクエストを一切送信しません。

### <a name="ats-seed-lists"></a>ATSシードリスト

9つのネイティブリーダーには`data/sources/`の下にオプションの雇用主リストがあります: Greenhouse、Ashby、Lever、Workable、SmartRecruiters、Workday、Personio、Recruitee、Ripplingです。新しいプロフィールではこれらのリストはオフのままです。雇用主ボードを直接指定するか、`sources.seed_lists.enabled: true`を設定して厳選されたリストを追加します:

Built In NYCは雇用主名の代わりにカテゴリパスを使用します。`sources.builtinnyc.categories`を設定してパスを直接選択します。空のリストは、シードリストが有効な場合にのみ`data/sources/builtin_categories.txt`を読み取ります。

```yaml
sources:
  seed_lists:
    enabled: true
  greenhouse:
    boards: [] # empty uses the curated list only when seed lists are enabled
```

名前付きボードIDは、シードリストがオフのままでも機能します。オプトインしたプロフィールは、これらのリーダーにAPIキーを必要としません:

```text
monzo       # 61 postings, UK, GB
cultureamp  # 7 of 25 postings in Australia, AU
deliveroo   # 197 postings, UK/FR/IE, ALL
```

各行は、それが提供する国、または雇用主が複数の国で1つのボードを通じて採用している場合は`ALL`で終わります。プロフィールは、自分の国にタグ付けされた行と`ALL`の行を読み取ります。シドニーのスウィープはベルリンのボードにリクエストを費やしません。タグのない行は、Workdayではアメリカンとして読み取られ、Greenhouse、Ashby、Lever、Workable、SmartRecruitersではすべてのプロフィールに開かれているものとして読み取られます。SmartRecruitersの行には、雇用主が採用するセクターを示す`sect:`タグが付くこともあり、セクターを選択したプロフィールはそれらに対応する行のみを読み取ります。

シードリストは収集された候補から成長し、各行はそれを証明した求人件数を保持します。`engine_catalog`は、各リーダーがプロフィールの国に対して保持するシード数を報告します。

どのATSもテナントのディレクトリを公開していないため、ボードスラッグはどこかから取得する必要があります。`sweepy --discover-boards`は、誰が採用しているかをユーザーに尋ねることなくボードを見つけます。手動編集を必要としない3つの場所から雇用主名を収集します:

- **Ashby自身の顧客ページ** — Ashbyはページに埋め込まれたJSONでサービスを提供する企業を明示します。2026-12-08に測定: 161の名前、そのうち89がライブボードです。
- **Hacker Newsの「Who is hiring」スレッド** — 毎月数百の雇用主。
- **最新の結果ファイル** — 最後のスウィープがすでにあなたの職種を募集していると発見したすべての雇用主。

urlscan.ioスキャンは、それらの名前が決して言及しないテナントを追加し、`--discover-boards --deep`はテナントを直接明示するInternet Archiveのインデックスのペース調整されたウォークを追加します。どちらも数分のリクエストを要するためオプションです。[Board discovery](https://pvega62.github.io/software/ja/docs/sweepy/reference/cli-reference)にはすべてのフラグが一覧表示されます。

各ATSをプローブし、ボードがライブ求人で応答したスラッグのみを書き込みます:

```text
sweepy --discover-boards
  * Employer names: 30 from Hacker News, 60 from the Ashby customer page, 20 from the last sweep
  * Probing 110 employers against greenhouse, ashby, lever, workable
  * New boards: ashby +45
```

スウィープが薄い結果を返すたびに実行してください。ボードを削除することはなく、推測されたスラッグはエンドポイントが求人件数を返した後にのみシードファイルに到達します。

### <a name="workday-boards"></a>Workdayボード

`ats`エンジンは、公開キャリアページが取得するJSONを通じてWorkdayを読み取ります: `POST /wday/cxs/{tenant}/{site}/jobs`は1ページに20件の求人を一覧表示し、詳細パスは求人本文をJSONとして返します。キーもブラウザもページスクレイピングも不要です。`data/sources/workday_boards.txt`は検証済みのシードを保持し、雇用主ごとに1行で、それぞれボードが求人件数で応答した後にのみ書き込まれます:

```text
nvidia.wd5/NVIDIAExternalCareerSite   # 2000 postings, tech, NVIDIA
```

`limit`は20件を指します。つまり、1ページあたり1件のリクエストで1つの求人情報が表示されます。`total`と表示される数値は最初のページでのみ信頼できるため、ページング処理は空のデータバッチで停止します。`pages`はリクエストの交換に使用され、`max_details`はリストに含まれる求人情報の件数を制限するために設定されています。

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

`pages` × 20よりも大きなサイズのボードに、今週新しく掲載された求人情報が表示されます。ここで表示されるのは「誰かが果たせる役割」ではなく、「今週開始された求人内容」です。Sweepyでは、各職種ごとにこのようなボードを生成します。`searchText`はWorkday独自のサーバーサイド検索機能であり、1つの職種名に対して数百行もの求人情報が取得されます。この検索はあいまいな条件で行われるため、職種名はメモリ内で照合されます。ページの表示範囲内に収まるボードは、以前と同様にページ単位で読み込まれます。小規模な雇用主の場合、追加のリクエストは発生しません。`search: false`はページ単位での表示機能を復元し、`max_searches`は各ボードで表示される職種名の数を制限します。

```yaml
sources:
  workday:
    search: true
    max_searches: 6
```

`boards`がリストされていない場合、Sweepyは`sources.seed_lists.enabled`がtrueの場合にのみシードファイルを読み取ります。最大のボードを最初に読み取り、リストを`max_boards`に制限します。

各シード（seed）の最後には、そのシードがサービスを提供する国名が記載されている。また、雇用主が複数の国で求人情報を掲載している場合には`ALL`と表記される。ロンドンのプロフィールには英国向けの求人情報とグローバル向けの求人情報が含まれ、ベルリンのプロフィールにはドイツ向けの求人情報とグローバル向けの求人情報が含まれる。現在、Maersk、Salesforce、Cisco、Intel、PPGの5つのグローバル求人ボードが運用されており、いずれも複数の国からの求人情報が掲載されている。カナダの求人ボードとしてはAviva CanadaとBMOがあり、これらで全体が構成されている。以前は`load_workday_boards`が非米国向けのプロフィールに対応していたが、その情報は空のままだったため、海外における情報源は非常に限られていた。

```text
maersk.wd3/maersk_Careers   # 1208 postings, logistics, Maersk, ALL
aviva.wd1/External   # 132 postings, insurance, Aviva Canada, CA
```

大きな求人ボードには2,000件の求人情報が掲載されており、一度に20件ずつ表示されます。「Sweepy」は初回のリクエスト時にそのボードの状態情報を読み取り、プロフィール名にマッチする求人情報のみを表示します。つまり、表示されるのは本社の職位ではなく、ユーザーが応募可能な求人情報です。ただし、プロフィールが複数の州を対象としている場合、「`states:`」によってこの処理が無効になります。

```yaml
sources:
  workday:
    states: ["New York", "New Jersey"]
```

Workdayでは必ずしも都市名が公開されているわけではありません。一部の雇用主は`NYP/Queens Medical Group`のようにサイト名を記載しています。Sweepyはその求人情報の所在地を「不明」と判断し、プロフィールに記載された`unknown_location`の情報に基づいて所在地を決定します。つまり、サイト名を別の州の都市名と解釈してその求人情報を除外することはありません。

`python tools/probe_workday.py "Employer Name"`を含むボードを1つ追加し、このボードが公開エンドポイントにアクセスした際にのみ1行を出力するようにする。

シードリストは更新可能であり、手動で管理されていません。`data/sources/workday_candidates.txt`には17のセクターにわたる278の米国の雇用主が登録されており、そのセクタータグには「公共部門」が含まれます（これはWorkdayを運用している公立大学や公衆衛生システムを指します）。さらに、16の法律事務所と11の人材紹介会社も含まれています。バッチプローブによってこれらすべてが確認されます。

```bash
python tools/probe_workday_seeds.py                 # hunt the candidates not yet seeded
python tools/probe_workday_seeds.py --merge         # write the boards that answered
python tools/probe_workday_seeds.py --refresh       # re-count the seeded boards
python tools/probe_workday_seeds.py --refresh --prune --merge   # drop boards that stopped answering
```

十個の回答のうちおよそ一つが当たる程度です。これがテナントの情報を推測する際の精度であり、そのため確認済みの投稿数がない限り、どのデータもシードファイルには保存されません。`--refresh`は、雇用主が採用するごとに投稿数が変動し、ホストを変更したテナントが応答を停止するため、すべてのシードデータを再度読み込みます。

### <a name="who-a-posting-is-for"></a>この求人情報は誰を対象としていますか？

`include_remote: true`は、その仕事のオフィスが本社から遠く離れているかどうかを示しますが、別の大陸にあるかどうかは示しません。 プロフィールの所属国以外の国名が記載された投稿は、どのような職場であってもマッチしないため、ニューヨークを所属国とするプロフィールは「`Toronto, Canada (Remote)`」や「`Remote - EMEA`」といった通知を受け取ることがなくなります。 この国の情報は、プロフィールで設定された値（`search.country`）から得られます。 コードとして（`US`、 `GB`)または名前（`United Kingdom`）が`GB`に到達する。 そうでなければ、それらの名称はアメリカの州や地域から来ています。そして「US state」という表現は「アメリカの州」を意味します。 `Remote, Hamburg, Berlin, München`のように、有名な外国の都市のみが名前として挙げられている投稿は、その都市が属する国と見なされます。ただし、同じ文字列がアメリカの州を指している場合は例外です（`Berlin, CT`および`Toronto, OH`はアメリカの州を示しています）。 パーサーがどの国にも分類できない投稿を処理できない場合、その投稿は「ゲート（gate）」として扱われる。なぜなら、分類できない投稿を無視することは本当に大変な作業になるからだ。

### <a name="disk-footprint"></a>ディスク使用量

Windows上でPython 3.13を使用して測定されました：

| インストール | ディスク上のパッケージ | 備考 |
|---|---|---|
| コア（`requirements.txt`） | 283 MB | pandas、pymupdf、およびMCP SDKを含む53個のパッケージ |
| `hirehunt` | +13 MB | リッチなコンテンツとmarkdown-it-pyが含まれています。 |
| `openroles` | +0.3 MB | Python標準ライブラリのみ |
| `jobdrop` | ファイルサイズ：406 MB | 主要な構成要素：scipy（134 MB）、playwright（113 MB）、tls-client（93 MB）、selenium（34 MB） |

互換性のあるエンジンを完全にインストールすると、容量は約**310 MB**になります。`jobdrop`を追加すると、ブラウザをダウンロードする前の総容量は約**716 MB**になります。

ブラウザのバイナリファイルはPython環境の外にあり、初回使用時にダウンロードされます。

- PlaywrightのChromiumビルドは約**710 MB**です。
- FirefoxおよびWebKitを含むPlaywrightのフルセットは、約**1.2GB**の容量を占めます。
- Camoufoxは、その隠密通信用のパスとして`jobdrop`を使用しており、初回起動時に修正済みのFirefoxをダウンロードします。

Sweepyは、ブラウザを使用せずにすべての内蔵エンジンを実行します。コアインストールにはそれらのためのスペースは一切必要ありません。

エンジンとそのインストール状態をいつでも一覧表示します:

```bash
sweepy --list-engines
```

`openroles`は、指定された求人ボードの名前を読み取り、企業名も必要とします。Workdayやその他のネイティブな求人プラットフォームも対象であり、特別なキーは不要です。

Sweepyは有料のエンジンを搭載していません。Apifyは廃止されました。Apifyが読み取っていたデータはLinkedInのものでしたが、JobSpyは既にキーやアカウントなしでそのデータを読み取ることができます。

エンジンをインストールしてもオンにはなりません。次の3つの方法のいずれかでプロフィールに追加します:

1. 1. **ウィザード。** `sweepy`を実行し、**Sweepy's Toolbox**、次に**Manage job engines**、次に**Choose engines and settings**を選択します。インストール済みのエンジンには`[installed]`タグが表示されます。1つにチェックを入れると、ウィザードがその設定を求めます。
2. 2. **プロフィール編集。** プロフィールを読み込み、レビュー画面から**Manage job engines**を選択します。
3. **コマンドライン**：`--sources`にエンジンの名前を入力し、その設定を指定してください。

```bash
sweepy --setup --non-interactive --profile profiles/your_profile.yaml \
  --sources jobspy,ats,jobdrop --jobdrop-sites linkedin,indeed,wellfound
```

各ルートは、ファイルを書き込む前にエンジンの設定を検証します。`openroles`のような欠落値がある場合、破損したプロフィールを保存する代わりにその理由とともに処理が失敗します。

### <a name="choosing-boards"></a>求人ボードの選択

プロフィール作成ウィザードのプラットフォーム設定画面では、Sweepyが検索できるすべての求人サイトが一覧表示されます。これらのサイトは使用しているエンジン別に分類されており、さらにユーザーが入力した場所に対応する国内の求人サイトも含まれます。元の14サイトだけでなく、合計79の求人サイトが一度に表示されます。

| グループ | ボード | タグ |
|---|---|---|
| `jobspy` (8) | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, Bayt, Naukri, BDJobs | `built in` |
| `ats` (12) | グリーンハウス（Greenhouse）、アシュビー（Ashby）、レバー（Lever）、ワークエイブル（Workable）、ワークデイ（Workday）、スマートリクルーターズ（SmartRecruiters）、ペルソニオ（Personio）、リクルーティー（Recruitee）、リップリング（Rippling）、ビルトインNYC（Built-inNYC）、コンピュートラバホ（Computrabajo）、ロケールボードズ（Locale Boards） | `built in` |
| `free_api` (6) | Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas, Working Nomads | `built in`, and off until a profile names its feeds |
| `keyed_api` (4) | Adzuna, Jooble, USAJobs, Findwork | `built in` | 環境にキーが設定されるまで無効にする
| `hirehunt` (12) | LinkedIn, Indeed, Naukri, Shine, Internshala, Unstop, Google Careers, Amazon, Meta, Apple, Netflix, Microsoft | `needs download` （インストール完了まで） |
| `openroles` (4) | Greenhouse, Lever, Ashby, Workday | `needs download` | そして、会社名の表記が必要です。
| `jobdrop` (33) | Google、Wellfound、Workday、iCIMS、Dice、USAJobs、Handshake など | `needs download`。これらはJobSpyと競合関係にある。 |

各行にはエンジンとインストール状態が表示されます（例: `Indeed  [jobspy · built in]` または `Wellfound  [jobdrop · needs download]`）。全国ボードはその場所の国に対応する専用の `locale_boards` グループに表示されます（例: ロンドンでは `Reed  [national · GB]`、シンガポールでは `MyCareersFuture  [national · SG]`）。新しいプロフィールでは、検索対象の国で利用可能なボードが選択されます。選択を確定する前にタグを確認できます。ローカルにインストールされていないエンジンのボードにチェックを入れると、ウィザードがそれをインストールするコマンドを表示します。インストール済みのエンジンでは代わりに `installed` が表示されます。保存済みのプロフィールを再度開くと、現在のボードがすでにチェックされた状態で表示されます。Sweepy は未インストールのエンジンのボードをプロフィールに保持し、スウィープはインストールが完了するまで警告を出してそのエンジンをスキップします。

**SweepyのToolbox > Manage job engines > Choose engines and settings**内で`ats`を選択すると、ATS（応募管理システム）のチェックリストと全国規模の求人ボードへの参加オプションが表示され、`free_api`を選択すると公開求人情報のチェックリストが表示されます。

### <a name="engine-settings"></a>エンジン設定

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

古いプロフィールも引き続き動作します。`sources.jobspy` 配下のボードのブール値は、個々の JobSpy ボードのオン・オフを引き続き切り替えます。プロフィールが `sources.enabled` を省略している場合、Sweepy は JobSpy を実行し、検索対象の国に対応する全国ボードを有効にします。雇用主の ATS リーダーには、名前付きのボード ID または明示的な `sources.seed_lists.enabled: true` オプションが必要です。

- **説明文はデフォルトで表示されます。** スコアリングでは、求人情報の内容が履歴書と一致するかどうかが判定されます。より迅速な検索を希望する場合のみ、`fetch_descriptions`をオフにしてください。
- **LinkedInではタイトルの間に2秒の間隔が設けられています。** JobSpyは各タイトルに対して1回のリクエストを送信しますが、連続したリクエストはLinkedInの制限機能を引き起こします。リクエストが拒否された場合、そのタイトルはスウィープ処理にはカウントされません。`sources.jobspy.request_delay_seconds`のデフォルト値は1であり、`429`の場合は約8秒後に再試行が1回行われます。`rate_limit_retries: 0`を設定すると再試行が無効になり、`rate_limit_backoff_seconds`を設定すると待機時間が変更されます。
- **Greenhouseはリクエストに応じてより多くの求人ボードの情報を読み取ります。** `sources.greenhouse.boards` で読みたい求人ボードの名前を指定します。`sources.greenhouse.discovery: broad` を設定すると、`data/sources/greenhouse_slugs_broad.txt` にある619件の求人ボード一括リストもスキャンされ、さらにSweepyアプリはあなたのプロフィールに既に登録されている求人ボードも追加して読み取ります。`sources.greenhouse.concurrency` ではSweepyが一度に読み取る求人ボードの数を設定できます：ブロードモードでは20件、それ以外の場合は1件です。ブロードモードでは設計上多くの404エラーが返されます。Sweepyはエラーの件数と最初の10件の求人ボードの情報を一つの警告メッセージとして表示します。
- **プロキシ設定は各エンジンごとにオプトイン方式です。** ウィザードはプロキシ設定をファイルから読み取るか、ユーザーが入力する際にその情報を直接受け取ります。パスワードは表示されません。`hirehunt`ではプロキシ設定のオプションが提供されていないため、プロフィールにプロキシ設定が含まれている場合、Sweepyは警告を出します。
- **キャッシュの有効期限は…** 同じエンジンと設定を使用した繰り返しクエリは、1時間間前の結果を返します。`cache.enabled: false`を使用してキャッシュをクリアするか、`ttl_seconds`を短縮してください。
- **タイムアウトは境界で停止する。** Pythonでは、ライブラリの呼び出し内で既にブロックされているスレッドを停止させることはできない。Sweepyは待機を中止して処理を続行し、各ライブラリはそれぞれ独自のHTTPタイムアウト設定に従って動作する。
- **サーキットブレーカーは故障したエンジンを無視する。** 連続して5回故障が発生すると、Sweepyはそのエンジンへの呼び出しを30秒間停止し、その情報を`skipped_sources`に報告する。

### <a name="runtime-at-national-scale"></a>国家規模での実行時環境

ボードリーダー（Board Reader）は、検索した雇用主ごとに1回のリクエストが発生するため、検索範囲が広がります。一方、クエリエンジン（Query Engine）は、職種ごと・所在地ごとに1回のリクエストが発生するため、検索結果が限定されます。

```yaml
search:
  locations: ["New York, NY", "Newark, NJ", "Elizabeth, NJ"]
  primary_location: "New York, NY"   # optional; defaults to `location`, then the first city
  max_queries: 12
  max_query_pairs: 12                # titles x locations; 0 disables the cap
report:
  max_postings: 300                  # PDF ceiling; 0 = no ceiling
```

- **1つのメトロでIndeedやLinkedInなどに行けます。** `primary_location`で目的地を選択し、次に`search.location`でさらに詳細を指定し、その後`search.locations`にある最初のエントリーを選びます。この場合でも、指定したすべての都市が対象地域として含まれます。
- **ZIP と半径は単一の都市を上書きします。** `zip` と `radius_miles` を指定すると、円内のすべての都市に展開され、その横の `location` がリストに加わります。`11101` から 25 マイル以内の `New York, NY` を指定したプロフィールは、以前は都市だけで絞り込んでいたため、ブルックリン、クイーンズ、ジャージーシティが除外されていました。現在は 325 件の求人のうち 77 件ではなく 147 件が保持されます。
- **`max_query_pairs`は乗算の範囲を示しています。** タイトルと所在地の組み合わせは上限値以下に抑えられます。3つの大都市が記載されているプロフィールでは、各大都市に対して12件ではなく4件のタイトルが表示されます。
- **PDF は上位のカードを印刷し、CSV はすべての行を保持します。** `report.max_postings`（デフォルト 300）は PDF が描画する対象の集合を制限し、`report.max_cards`（デフォルト 24）は印刷するカードの数を設定します。CSV と JSON はすべての行を保持します。
- **キャッシュは自動的にクリアされます。** 実行するたびに`cache.ttl_seconds`より後ろのデータが削除され、最大で2,000件までしか保持されません。そのため、全国規模のプロフィール情報を保存するとファイルサイズが無制限に増大してしまいます。

### <a name="paid-in-the-currency-you-think-in"></a>普段使っている通貨で支払い

カードには求人票自体の金額が表示され、その隣に同じ金額があなたの通貨で表示されます：

```yaml
report:
  currency_conversion:
    enabled: true      # default
    target: ""         # blank follows the profile's country; or write "USD", "CAD", "EUR"
```

- **換算は表示上のものです。** `min_amount`、`max_amount`、`currency` は求人が印刷したとおりに正確に保持されます。換算された数値は `converted_currency`、`converted_min_amount`、`converted_max_amount`、`fx_rate`、`fx_as_of`、`converted_comp` に入り、カードには `≈ 70K - 81K USD @ 2026-12-08` として印刷されます。
- **求人は決して除外されません。** `min_salary` はプロフィール自身の通貨の数値のみを比較し続けます。古いレートでは実際の求人が隠れてしまうためです。
- **レートは `api.frankfurter.app` を通じて ECB の参照フィードから取得されます**。キーもアカウントも不要です。応答は 1 日間キャッシュされ、`data/fx/rates.json` はコミット済みのスナップショットなので、オフライン実行でも描画できます。レートのないペアは、架空の数値を表示する代わりに元の数値を保持します。

### <a name="searching-board-hosts-with-your-own-api-key"></a>独自の API キーでボードホストを検索する

一部の求人は、どの ATS ディレクトリにも掲載されていないボードホストに存在します。Sweepy は検索エンジンにそれらを問い合わせることができます。

```yaml
site_search:
  enabled: true        # default; with no stored key the layer does nothing
  provider: brave      # brave, tavily, or searxng
  cadence: weekly      # every_sweep, weekly, or custom
  rotate_days: 7       # used only when cadence is custom
  queries_per_sweep: 0 # 0 means one full pass for the chosen cadence
  cache_hours: 24
```

`Sweepy's Toolbox → Set up API search` を実行してプロバイダーを選択し、非表示のプロンプトにキーを貼り付けると、Sweepy は保存する前に 1 回のライブクエリでそれを検証します。キーはオペレーティングシステムのシークレットストア（Windows では DPAPI、macOS では Keychain、Linux では Secret Service）に保存され、平文のフォールバックはありません。プロフィールにはプロバイダーと実行間隔のみが記録されます。`sweepy --forget-search-key` で削除でき、環境変数の `SWEEPY_BRAVE_KEY`、`SWEEPY_TAVILY_KEY`、または `SWEEPY_SEARXNG_URL` はストアより優先されます。

SearXNG インスタンスにはキーが不要なため、そのベース URL が唯一の認証情報となり、`site_search.base_url` としてプロフィールに保持されます。Sweepy はプロフィールが指定したプロバイダーを呼び出し、スウィープ、MCP の `site_search` ツール、および `engine_catalog` はすべて同じ応答を読み取ります。

実行間隔が存在する理由はコストです。Brave は月に 20 ドルのクレジットを提供し、Tavily はカードなしで 1,000 クレジットを提供し、自分でホストする SearXNG インスタンスは無料で応答します。`weekly` はスウィープごとに 1 つのボードホストをローテーションするため、毎日のプロフィールではフルパスのクエリのほんの一部のコストで済みます。


### <a name="outside-the-united-states"></a>米国以外

Sweepy は 244 か国の 34,255 都市を収録した同梱の地名辞典と、252 エントリの国テーブルおよびその下位区分から地名を読み取るため、ロンドンで作成されたプロフィールはニューヨークで作成されたものと同じように動作します。

```yaml
name: "London Sales"
search:
  titles: ["Account Executive", "Sales Manager"]
  location: "London, UK"       # or "London, ENG, GB"
  radius_km: 40                # kilometres; a US profile uses radius_miles
  country: GB                  # optional: derived from the place otherwise
```

- **ZIPコードがなくても半径指定は可能です。** 名前付けされた都市を中心に設定した半径`radius_km`は、その円内にあるすべての都市を対象とします。`radius_unit`を使用するとデフォルト設定が上書きされ、アメリカのプロフィールではマイル、それ以外の国ではキロメートルが使用されます。この拡張処理には`data/geo/cities.csv`が必要で、チェックアウト時に3.2MBのデータが消費されます。更新するには`python tools/fetch_geo_data.py --all`を実行してください。
- **曖昧な名称については根拠をもとに判断する。** `Berlin, CT`、`Hamburg, PA`、`Toronto, OH`はアメリカ関連のものとして扱う。`Berlin, Germany`および`Toronto, Canada`については海外の情報を参照する。どちらの国にも該当する可能性があり、他の情報がない場合はその国の情報を使用しない。その場合、求人情報自体は削除されずにそのまま残される。この処理により、Indeed経由での検索も行われない。`London, UK`を記入するか`country: GB`を設定することでルーティングを変更でき、適用された際にはログにその変更内容が記録される。
- **`min_salary`**はプロフィール情報に記載されている国の通貨を表します。Sweepyでは為替レートは提供されません。他の通貨で表示されている求人情報は、古い為替レートによって本当の求人情報が見えなくなる恐れがあるため、たとえ金額が基準以下であっても掲載されます。
- **各クエリは対応する国のIndeedサイトに送信されます。** `country: GB`はindeed.co.ukにクエリを送信しますが、アメリカのIndeedサイトには送信しません。Indeedは252カ国のうち71カ国向けに専用のサイトを提供しています。ドミニカ共和国、ラオス、マリ、ロシアなどの残りの国々ではLinkedInや公開されているリモートワーク関連の情報が利用され、レポートではその差異が示されます（空の結果として表示されることはありません）。
- **引き継ぎでは、そこに存在しないチャネルが除外されます。** ロンドンのスウィープは `uk.indeed.com` をリンクし、ZipRecruiter、GovernmentJobs、Snagajob、Craigslist を除外します。`www.indeed.com` と `london.craigslist.org` はどちらも北米を指しているためです。Indeed がサービスを提供していない国では、引き継ぎブロックは空になり、レポートにその理由が記載されます。
- **Workdayのシードデータは、ある国に属するか、すべての国に属します。** プロフィール情報では、その国にタグ付けされたシードデータに加えてグローバルなシードデータも読み取られ、もし特定の国のシードデータがない場合は「その国に該当するデータはない」と表示されます（オハイオ州に関するリクエストは行われません）。現在、検証済みの46のシードデータのうち13が米国以外で回答しています：Maersk、Salesforce、Cisco、Intel、PPG、Mastercard、ASML、Sony、Blackstone、Bain Capital（複数国）、Aviva Canada、BMO、CIBC（カナダ）です。
- **タイトルは使用言語に応じて表示されます。** 各セクターでは、英語版のタイトルに加えて現地語版のタイトルも用意されています。例えば、イギリス向けには`sales assistant`および`staff nurse`、スペイン・ラテンアメリカ向けには`ejecutivo de ventas`および`enfermero`があり、さらに販売促進のためにフランス語、ドイツ語、ポルトガル語、イタリア語版のタイトルも存在します。利用可能な言語は合計9種類です（`en-GB`、`en-CA`、`es`、`fr`、`de`、`pt`、`it`、`sv`、`nl`）。どの言語のタイトルを使用するかは`location`で設定します。ロンドン向けのプロファイルでは`staff nurse`が、サントドミンゴ向けのプロファイルでは`ejecutivo de ventas`が自動的に選択されます（追加の設定は不要です）。現地語版のタイトルを使用する場合には別途料金が発生し、その件数は`max_locale_queries`（デフォルト値：4）で制限されます。残りの言語版の投稿も引き続き受け付けられます。`locale`を設定すると国別の設定を上書きでき、`title_aliases`を入力するとセクターで対応していない言語版のタイトルも追加できます。また、これらの言語版のタイトルも自動的に検索対象に含まれます。
- **17の業界ではイギリス英語が使用され、3つの業界ではカナダ英語が使用されています。** ロンドンの倉庫では`warehouse operative`、`transport manager`、`distribution centre manager`を検索しています。イギリスの病院では`healthcare assistant`と`carer`を検索しています。トロントのクリニックでは`registered practical nurse`を検索しています。カナダ英語は独自の`en-CA`ブロックに分類されており、そのタイトルのほとんどがアメリカのリストと共通しています。`en-GB`ブロックのない業界は標準的な情報のみを保持しています。アメリカ側からの検索では、以前と同じクエリが送信されます。スウェーデン語とオランダ語は、コンピューター・数学、セールス、オフィス・管理サポート、輸送といった市場で採用活動を行っている4つの業界に含まれています。

#### <a name="national-boards"></a>国家別の求人ボード

Computrabajoはラテンアメリカを対象地域としており、その地域の求人情報はComputrabajoで公開されています。他にもいくつかの国別求人情報サイトがあり、Sweepyもそれらの情報も扱っています。各サイトは特定の国のみを対象としており、どのサイトがその国の求人情報を提供するかは「country gate」と呼ばれるシステムによって決定されます。

```yaml
sources:
  locale_boards:
    enabled: true          # off by default; turning it on reads only your country's board
    sites: ["ba"]          # optional; empty means every board that serves your country
    max_searches: 6        # titles asked of the board per sweep
    max_details: 8         # posting pages read per sweep, across every title
```

| ボード | 国 | アクセス | 返される内容 |
|---|---|---|---|
| `mcf` MyCareersFuture | シンガポール | オープン、キー不要 | 給与は法律で必須です。給与範囲は地区と掲載日を含む構造化された形で届きます |
| `ba` Arbeitsagentur Jobsuche | ドイツ | 機関自身の Web アプリが送信するクライアントキー | ドイツの雇用主が機関に報告する求人。求人本文は詳細エンドポイントから取得します |
| `mjm:ng` MyJobMag | ナイジェリア | オープン、キー不要 | 1 ページ 20 枚のカードで、各求人ページは都市、州、日付を含む schema.org の `JobPosting` を公開しています |
| `mjm:ke` MyJobMag | ケニア | オープン、キー不要 | 同じリーダーです。ケニアのページは schema ブロックを公開していません。都市はページ自身のキー情報行から取得します |
| `mjm:za` MyJobMag | 南アフリカ | オープン、キー不要 | 同じリーダーで、通貨はランドです |
| `cj` CareerJunction | 南アフリカ | オープン、キー不要 | 1 ページ 25 枚のカードで、それぞれランドの範囲、都市、掲載日を印刷します |
| `tnj` Tanitjobs | チュニジア | オープン、キー不要 | 雇用主と都市を示すフランス語のカード |
| `jobtech` Arbetsformedlingen | スウェーデン | オープン、キー不要 | 機関の公開検索 API。都市、職種、給与形態、求人本文を構造化フィールドとして提供します |
| `reed` Reed | 英国 | オープン、キー不要 | 1 ページ 27 枚のカードで、それぞれ給与範囲、都市、掲載者を印刷します |
| `jobbank` Job Bank Canada | カナダ | オープン、キー不要 | 連邦ボードで、1 ページ 25 枚のカードに給与と都市が含まれます |
| `talentca` Talent.com Canada | カナダ | オープン、キー不要 | 1 ページ 20 枚のカードで、給与範囲はカード自身のアイコンラベルにあります |
| `eluta` Eluta | カナダ | オープン、キー不要 | 1 ページ 20 枚のカードで、それぞれ雇用主、都市、給与範囲を印刷します。ボードは時給を `/hr` 付きで、年額を接尾辞なしで印刷するため、リーダーは桁の大きさを単位として読み取ります |
| `alberta` Alberta Job Postings | アルバータ | オープン、キー不要 | 州政府のボードで、1 ページ 50 行です。アルバータ専用のため、トロントのプロフィールでは読み取りません。州が雇用主なので、ボードは雇用主を印刷しません |
| `bandana` Bandana | 米国 | オープン、キー不要 | ローカルファーストのインデックスです。検索には都市中心とバウンディングボックスが必要で、行にタイトルがないため、リーダーはクエリごとに最大 12 の求人ページを読み取ります。場所を特定できない都市では、どこかの米国結果ではなく何も返しません |
| `elempleo` Elempleo | コロンビア | オープン、キー不要 | 1 ページ 20 枚のカードに雇用主と相対的な掲載日が含まれます |
| `empregos` Empregos.com.br | ブラジル | オープン、キー不要 | 1 ページ 20 枚のカードで、それぞれに雇用主が含まれます |
| `bayt` Bayt | アラブ首長国連邦 | オープン、キー不要 | 1 ページ 30 枚のカードで、それぞれ都市、国、給与範囲を印刷します |
| `jbm:gh` Jobberman | ガーナ | オープン、キー不要 | 1 ページ 20 枚のカードで、バッジ行に都市、雇用形態、給与が含まれます |
| `jbm:ng` Jobberman | ナイジェリア | オープン、キー不要 | ナイジェリアのホストで動作する同じリーダーで、通貨はナイラです |
| `jwk` Jobweb Kenya | ケニア | オープン、キー不要 | 1 ページ 24 枚のカードに都市と日付が含まれます |
| `jobswa` Jobs WA | 西オーストラリア | オープン、キー不要 | 州政府のボードで、WA 専用です。2 つのリクエストが必要です。ページには 5 つの隠しフィールドが含まれ、結果は Turbo Stream として届きます |
| `ethical` Ethical Jobs | オーストラリア | オープン、キー不要 | 1 ページ 30 枚のカードで、それぞれ地域、郊外、雇用主を印刷します。全国の非営利ボードであり、シドニーとメルボルンをカバーする唯一の読み取り可能なボードです |
| `qldjob` SmartJobs Queensland | クイーンズランド | オープン、キー不要 | 州政府のボードで、`in_position` を通じて検索します。公共部門の職種のみで、州全体で営業の求人は 1 件だけです |
| `nzgovt` NZ Government Jobs | ニュージーランド | オープン、キー不要 | 公共部門のテーブルで、雇用主、都市、掲載日、締切日、および求人が記載している場合は NZD の給与帯が含まれます。`robots.txt` により検索パスが許可されます |

アフリカにはこのテーブルに独自の行が必要でした。大陸には 58 か国に対して Indeed サイトが 4 つしかないためです。2026-12-01 に測定したところ、ラゴスのスウィープでは国ボードが何も返さなかったのに対しラゴスで 28 件の求人が見つかり、ナイロビのスウィープでは国にボードがまったくない中でナイロビで 13 件が見つかりました。どちらの CSV もすべての行に `MyJobMag` を含んでいました。

24 のボードが 6 つの大陸をカバーしています。そのうち 23 は 2026-12-01 と 2026-12-02 に求人を返し、`eluta`、`alberta`、`bandana` は 2026-12-08 に応答しました。

| 大陸 | ボード |
|---|---|
| 北米 | `jobbank`, `talentca`, `eluta`, `alberta`, `bandana` |
| 南アメリカ | `elempleo`, `empregos`、およびComputrabajoが対応する18カ国 |
| ヨーロッパ | `ba`, `jobtech`, `reed` |
| アジア | `mcf`, `bayt` |
| アフリカ | `mjm` (ホスト数：3)、`cj`、`tnj`、`jbm:gh`、`jbm:ng`、`jwk` |
| オセアニア | `jobswa`, `ethical`, `qldjob`, `nzgovt` |

その求人ボードは独自の用語で応答し、Sweepyはボードのインデックスが特殊な場合に適応する。Jobs WAは単語ごとにマッチングを行う：2026年12月1日時点で、`sales associate`は「magistrates」と「assistants」のカードを5枚返したが、いずれも保持しなかった。一方、`sales`は12枚のカードを返し、そのうち2枚を保持した。現在、そのボードは`head_word: true`を表示している。Sweepyは各タイトルの先頭にある単語を要求し、重複する情報を1つのリクエストにまとめる。また、役職名（`retail`、`shop`、`store`、`customer service`）については独自の表現を使用しており、`Shop Supervisor`は「sales work」としてカウントされる。「profile」が`sources.locale_boards.queries`を設定した場合、それが優先され、Sweepyはそのままの内容を送信する。

求人ボードは、処理に必要な時間を明示することもできる。Baytの検索ページのサイズは237KBで、このネットワーク環境では処理に22秒かかるため、デフォルトの20秒の制限時間内に結果が返されなかった。現在では処理時間を45秒と明示しており、以前は何も見つからなかった求人情報が27件見つかっている。MyCareersFutureも同様の問題を抱えており、1件の回答データのサイズは135～253KBで処理に8～13秒かかる。そのため、デフォルトの20秒の制限時間では読み取りが完了せず、2回の処理では求人ボードの動作が一時的に停止した。こちらも処理時間を45秒と明示している。ページ全体を表示するのではなく、ボットによるチェックで回答する求人ボードの場合は、市場に求人情報がないというエラーメッセージが表示される。

ある国の一部を覆うボードはその地域の状況（`regions`）を示します。`jobswa`は`WA`を、`qldjob`は`QLD`を示すため、シドニーやメルボルンのプロフィールはこれらの情報を無視し、何も読み取りません。ゲートの前にあるシドニーのレポートにはパースに関する3つの投稿が含まれていました。全国統括機関の`ethical`はどの地域の状況も示さず、オーストラリア国内のすべてのプロフィールに対して回答を行います。

オーストラリアはカバーするのが最も困難な市場であり、その理由はデータの解析ではなく供給側の問題にあります。2026年12月1日時点での調査結果です。使用されたエージェントはSEEKで、調査対象となったウェブサイトはIndeed、Adzuna、CareerOne、I Work for NSW、Jobs TASでした。これらのウェブサイトでは403エラーが返されました。Jora、Workforce Australia、Career VICはrobots.txtファイルで検索パスを許可していませんでした。APS Jobsでは404エラーが返されました。Careerjetではページ内に求人情報が一切表示されませんでした。正しく情報を取得できたのは、JobSpy経由のIndeed、Adzunaの無料API、Western Australian公共部門向けのJobs WA、Queensland公共部門向けのSmartJobs、そして全国的な非営利団体のEthical Jobsでした。

両方の読者がサイトにアクセスした後に測定された値です。各都市につき、1回の`sales associate`または`sales assistant`検索が行われました。

| 都市 | ボードからの求人 | 都市内 | 以前 |
|---|---|---|---|
| シドニー | Ethical Jobsから13件 | 9 | 0 |
| メルボルン | Ethical Jobsから13件 | 3 | 0 |
| ブリスベン | Ethical Jobsから13件 | 1 | 0 |
| パース | Ethical Jobsから13件、Jobs WAから3件 | 2 | 3 |

Ethical Jobsは、オーストラリアの販売職が実際に閲覧可能なボード上に並んでいる場所です。チャリティー小売です。シドニーの行は、Brookvale、Surry Hills、Greystanes、Mosman、North ParramattaにわたるSt Vincent de Paulの`Shop Assistant`求人に加え、CaringbahとGlebeの`Store Manager`、Rydalmereの`Inside Sales Representative`、そしてParramattaの`Customer Service Sales Specialist`の職種です。このサイトのインデックスはクエリのすべての単語を要求します。`sales associate`は0件のタイルしか返さなかった一方、`sales`は30件を返しました。したがって、このボードは`head_word: true`を宣言しており、そのエイリアスリストによって`Shop Assistant`が販売職としてカウントされるのです。

民間の小売業界の採用情報は、SweepyではIndeed経由でのみ確認できます（無料アカウントを設定した場合に限りAdzunaでも確認可能）。また、クイーンズランド州の販売職に関する情報はEthical Jobsからのみ取得されます。

ログでは、ブロックがオフの状態でもそのマーケットを「market」と呼んでいる：`Locale board MyCareersFuture serves SG; set sources.locale_boards.enabled: true to read it.`。まだ求人ボードが設置されていない国は一度そのように記録された後、処理を続ける。

60 のボードが 2026-12-01 に測定され、大陸ごとに 10 でした。ほとんどは除外されました。拒否もまた 1 つの答えだからです。

| ボード | 国 | 応答した内容 |
|---|---|---|
| SEEK、CareerOne | オーストラリア、ニュージーランド | `403` – 指定されたエージェントに送信されます。これはボットによる処理であり、ロボットのルールではありません。 |
| 私はNSW、OCC Mundial、Catho、Pracuj.pl、CV-Library、TopCV、Monster、Snagajob、CareerBuilderで働いています。 | オーストラリア、メキシコ、ブラジル、ポーランド、イギリス、ベトナム、アメリカ合衆国 | `403` |
| JobStreet, JobsDB | フィリピン、マレーシア、タイ、インドネシア、香港 | `403` または `404`。SEEK がこのプラットフォームを所有している。 |
| Dice, USAJOBS, HelloWork, GaijinPot | アメリカ合衆国、フランス、日本 | `robots.txt` – 検索パスが許可されていません。 |
| Totaljobs, IrishJobs, Eluta | イギリス、アイルランド、カナダ | ページ読み込みに失敗したかTLS設定がリセットされた |
| Jobindex | デンマーク | ブラウザ上で情報が表示されるが、実際には求人情報がない |
| Bumeran, Zonajobs, Laborum, Aptitus, Vagas.com.br | メキシコ、アルゼンチン、チリ、ペルー、ブラジル | 求人情報がない |
| APSジョブズ | オーストラリア | `404`。このサイトマップには求人情報ではなく、サイト内のページ一覧が掲載されています。 |
| Careerjet | Australia | `200` このページには何の投稿もありません。 |
| Talent.com Canada, Tanqeeb, AllJobs | カナダ、エジプト、イスラエル | 表示される求人情報が5件以下で、リストはクライアント側でフィルタリングされている |
| hh.ru | ロシア、カザフスタン、ベラルーシ、ウズベキスタン | `403 forbidden`（アクセス不可）、`/vacancies`（アクセス可能）。これは、クローラーとして宣言されているユーザーエージェントを含むすべてのユーザーエージェントに対して同様です。このサイトでは解析エラーではなく、アクセス許可/拒否の判断が行われました。 |
| JustJoin.it | ポーランド | `/api/offers` にアクセスすると 404 エラーが返されます。JSON の API は移動しました。 |
| 英国の公務員採用情報 | イギリス | `<title>Quick Check Needed</title>` ボットチャレンジ |
| NEOGOV / GovernmentJobs | アメリカ合衆国、カナダ | `robots.txt` このサイト全体で未公開のクローラーのアクセスを禁止しています。 |
| Wuzzuf, Emploi.ma | エジプト, モロッコ | Cloudflare `<title>Just a moment...</title>` |
| 採用 | モロッコ | （空白の）`403 access denied` |
| PNet | 南アフリカ | TLSハンドシェイク中に接続がリセットされます。 |
| BrighterMonday | ケニア、ウガンダ | 埋め込みペイロードのないJavaScriptリストです。 |
| BrighterMonday TZ | タンザニア | ドメインが求人サイトではなく求人エージェンシーにリダイレクトされるようになりました。 |

ReliefWebは、NGOや国連の求人情報をアフリカのすべての国に配信するためのAPIを1つ運用しており、これは単一のAPIとしては最も広範な機能拡張となります。 `v1`は運用を終了し、`v2`は未登録の`appname`の接続を拒否する（`You are not using an approved appname. Kindly request an appname from ReliefWeb`）。 登録は無料で記録も残りますので、これは回避すべき障害というよりはむしろ踏み越えるべきステップです。

Adzunaは1つの無料キーで19カ国の情報にアクセスでき、アダプターはアメリカの情報ではなくプロフィールの所属国の情報を取得します。対象国はオーストリア、オーストラリア、ベルギー、ブラジル、カナダ、スイス、ドイツ、スペイン、フランス、イギリス、インド、イタリア、メキシコ、オランダ、ニュージーランド、ポーランド、シンガポール、南アフリカ、アメリカです。このリストにない国の情報は取得できません（`no site for NG`）。

### <a name="reported-postings"></a>报告された求人情報

Sweepy は報告するすべての求人を記録し、次のスウィープで同じ求人をスキップします。Sweepy は記録を `~/.sweepy/history.db` に保存し、プロフィールごとにスコープされます。別の場所に保存するには `SWEEPY_HISTORY_PATH` を設定します。ウィザードの **Sweep Settings** 画面でオン・オフの切り替えと保持期間を設定できます。

```yaml
history:
  enabled: true
  retention_days: 4   # 0 reports every posting on every run
  match: url+role     # url (strict) or url+role (default)
  path: null          # null uses ~/.sweepy/history.db
```

- **保持期間：** Sweepyは`retention_days`の条件を満たすまで求人情報を非表示にし、その後再び表示します。リアルタイムでの更新は最大で4日に1回です。
- **マッチング：** デフォルトでは緩やかなマッチング基準を採用しています。Sweepyはトラッキングパラメーターやフラグメントを除去した後でURLを比較します。そのため、他の求人サイトで同じ求人情報が再投稿されても同じものとして扱われます。`match: url`を設定すると、URLが正規化されている必要があります。
- **有効な求人情報のみがカウントされます。** URLが検証に合格した求人情報のみが履歴に記録されます。期限切れのリンクは非表示になりません。
- **MCP 呼び出し元も同じデフォルトを受け取ります。** `run_sweep` は `previously_seen_count` と `new_count` を報告します。以前の求人を確認するには `include_seen=true` を渡すか、`clear_history` を呼び出して忘れさせます。`create_profile` は `history_config` を受け付けます。

### <a name="shift-schedule-and-credential-filters"></a>シフト、スケジュール、認証情報のフィルター

検索時には求人情報に記載されているシフト名がすべて表示されます。`search`の設定により、表示される求人情報が絞り込まれます。Sweepyはタイトルと本文を読み取り、特に指定がない求人情報も保持します。

```yaml
search:
  shifts: [first, second]           # allowed shifts; others drop
  schedules: [full-time]            # commitment pattern; never trips the shift filter
  credentials_required: [forklift]  # keep only postings that name one of these
  credentials_excluded: [CDL-A]     # drop postings that name one of these
```

- **シフトの名称は「postings」で使用されている用語と一致しています。** `first`、`1st`、`day`、`second`、`2nd`、`afternoon`、`swing`、`evening`、`third`、`3rd`、`night`、`overnight`、`graveyard`はそれぞれ1つのシフトを表します。`rotating`および`on-call`も同様に、求人情報がシフト名と組み合わされている場合にカウントされます（`rotating shifts`、`on-call rotation`）。
- **シフトとスケジュールは異なる問いに答えます。** `shifts` は 1 日の時間帯を決定します。`schedules` はコミットメントを決定します: `full-time`、`part-time`、`weekend`、`seasonal`。トークンはどこに書いても独自の軸に配置されるため、`full-time` と記載された求人がシフトフィルターに引っかかることはありません。
- **沈黙は求人を保持します。** シフトを指定しない求人はレポートに残ります。Sweepy が求人を除外するのは、リストにないシフトを指定した場合のみです。
- **`credentials_required` は any-of です。** 求人は、タイトルまたは本文にリストされた用語の少なくとも 1 つを含む場合に保持されます。
- **スウィープを空にしてしまうフィルターは取り消されます。** 自分のフィルターによって空のレポートを受け取ることはありません。Sweepy はガードをログに記録し、すべての求人を保持します。
- **各フィルターによって削除されたデータの数は表示され続けます。** Sweepyは各フィルターがどのデータを削除したかを記録し、その情報をPDFにも同じ形式で含めます。また、そのデータは`skipped_sources`と`kind: filter`というプレースホルダー内に記録されます。

6 つの公開フィードからの **522 件のライブ求人** で 2026-12-01 に測定しました: `shifts: [first, second]` は **9 件** を除外しました。同じフィルターの単一軸バージョンは **101 件** を除外しました。82 件の求人が `full-time` のみを記載していたためです。`credentials_excluded: [CDL]` は 522 件のうち 1 件も除外しませんでした。これはリモートエンジニアリングのフィードとしてあるべき姿です。

### <a name="channels-sweepy-leaves-to-you"></a>Sweepyが提供する情報源

Indeed、ZipRecruiter、GovernmentJobs、Snagajob、Craigslist は自動読み取りを拒否します。Sweepy はそれらと戦いません。人がたどり着く検索 URL をタイトル、場所、半径とともに構築し、スウィープ後に **Search these yourself** ブロックを印刷し、PDF でもクリック可能なリンクとして繰り返します。`run_sweep` は `handoff` の下で同じリストを返します。

```yaml
report:
  handoff: true        # false omits the block
  handoff_titles: 2    # links per channel, taken from the top of your title list
```

Indeedは所在地情報を含むため、所在地がZIPコードのみの場合はCraigslistの情報は表示されません。

### <a name="adding-another-engine"></a>新しいエンジンの追加

1. 1. `engine/adapters/<name>_adapter.py`を作成し、`ScraperAdapter`をサブクラスとして作成します。
2. `name`、3つの`supports_*`フラグ、`default_concurrency`、および`library`を設定します。
3. `preflight()`を実行すると設定内容が確認され、`scrape()`を実行するとDataFrameが返されます。
4. 4. `engine/adapters/__init__.py`に登録してください。
5. 5. `engine/engines.py`内でその内容を説明してください。そうすることで、ウィザードがそれを表示し、インストールできるようになります。
6. `engine/sweep_config.py`に設定ブロックを追加し、`engine/config.py`の`_ENGINE_PROMPTS`にプロンプトを追加してください。
7. `requirements-engines.txt`にそのパッケージを追加し、pyprojectのエクストラにも含めてください。
8. 8. アダプターを単独でテストしてから、スウィープ中にそれだけを有効にします。

オーケストレーターが残りを処理します。名前でディスパッチし、タイムアウトを適用します。返ってきたフレームはすべて正規化されます。

## <a name="sectors"></a>分野

すべての人が職務名で検索するわけではありません。倉庫の担当者はその業界については知っていても、求人情報の正式名称を知らないことがあります。「warehouse manager」というキーワードだけでは`distribution center manager`、`fulfillment supervisor`、`receiving manager`といった情報が取得できません。業界ごとに求人情報のタイトルリストが自動的に生成されます。

```bash
sweepy --profile profiles/warehouse_ops.yaml         # ships with sector 53
sweepy --profile profiles/my_search.yaml --sector 53 # add a sector to your own profile
sweepy --profile profiles/my_search.yaml --sector 53,43   # stack two
sweepy --profile profiles/my_search.yaml --sector all     # the whole catalogue
```

またはプロフィールで:

```yaml
search:
  sectors: ["53"]
  max_queries: 12
```

このカタログはSOCの23の主要グループをすべて網羅しており、各グループについて1つのファイルが`data/sectors/`内に存在します。各ファイルには検索用のタイトル、マッチと見なされる範囲を広げるためのエイリアス、除外すべきタイトル、およびそのフィールドで使用される資格情報やシフト情報が記載されています。

| コード | セクター | カバレッジ |
|---|---|---|
| 11 | マネジメント | 高 |
| 13 | ビジネスおよび財務業務 | 高 |
| 15 | コンピュータおよび数学 | 高 |
| 17 | 建築および工学 | 中 |
| 19 | 生命・物理・社会科学 | 中 |
| 21 | 地域・社会サービス | 中 |
| 23 | 法務 | 低 |
| 25 | 教育指導および図書館 | 中 |
| 27 | 芸術・デザイン・エンターテインメント・スポーツ・メディア | 高 |
| 29 | 医療従事者および技術職 | 高 |
| 31 | 医療サポート | 高 |
| 33 | 保安サービス | 中 |
| 35 | 食品調理および給仕関連 | 高 |
| 37 | 建物および敷地の清掃・保守 | 中 |
| 39 | パーソナルケアおよびサービス | 中 |
| 41 | 営業および関連職 | 高 |
| 43 | 事務および管理サポート | 高 |
| 45 | 農業・漁業・林業 | 低 |
| 47 | 建設および採掘 | 低 |
| 49 | 設置・保守・修理 | 中 |
| 51 | 生産 | 中 |
| 53 | 運輸および資材移動 | 高 |
| 55 | 軍事事項 | 低 |

**2つのリスト、1つの料金。** 各セクターには、検索対象となる職種の短いリストと、求人情報のみを認識する長いリストがあります。セクター53では7件のクエリが送信され、37件の職種名が認識されます。全体のカタログでは190件のクエリが送信され、1,005件の職種名が認識されます。料金は各職種名・各地域ごとに1回のクエリごとにかかるため、`search.max_queries`によりデフォルトで12件までに制限されています。

**「Keep the widened set honest」という条件は除外されます。** 「Manager」という呼称に幅広いエイリアス（別名）がリストアップされているため、その他あらゆる種類のマネージャーも含まれてしまうのです。 したがって、セクター53では`product manager`、`project manager`、`account manager`の値、およびその他7つの値が除外される。 セクターを積み重ねるとき、 選択されたセクターのいずれかがそのタイトルを希望する場合、その除外設定は解除されます。 53は`case manager`を除外している。 そして21もそれを欲している。 つまり、53 + 21の値を保持するようになっているのだ。

**「カバレッジラベル」の意味はその通りです。** `high` とは、Sweepyが読み取れる求人ボードに掲載されている情報を指します。`low` とは、公開されている求人情報がない場所で採用活動が行われていることを意味します。「Thin result」とはチャンネル自体を指し、市場全体を表すものではありません。スキャン開始前に、実行ログにはこのラベルと該当する業界名が表示されます。

### <a name="build-a-field-profile-in-minutes"></a>数分でフィールドプロフィールを作成する

新しい求人情報ページの作成には約1時間かかっていましたが、そのうち実際の執筆作業に費やされた時間はほとんどありませんでした。1時間のうちの大部分は、まだ応募を受け付けている雇用主の情報を調べたり、表示される求人情報のタイトルが正しいかを確認するために結果一覧を読んだりする作業に費やされました。`tools/make_sector_profile.py`はこれらの作業をすべて自動で行ってくれます。

```bash
python tools/make_sector_profile.py --sector 29 --name "Healthcare" \
  --location "New York, NY" --zip 10029 --radius 20 \
  --companies "Mount Sinai" "Northwell Health" \
  --workday cigna.wd5/cignacareers \
  --out profiles/healthcare.yaml --verify
```

動作の順序は次のとおりです。

1. 1. セクターファイルから検索タイトル、認識される別名、除外項目、資格情報、シフトを読み取ります。
2. 2. 各`--companies`という名前を公開されているATS（Application Tracking System）のエンドポイントに対して並行して照会し、少なくとも1件の求人情報が返される求人ボードのみを保持する。求人ボードがない企業は「miss」として処理され、結果には含まれない。
3. `--workday`で既に検証済みの求人ボードを`tools/probe_workday.py`で受け入れ、`tenant.wdN/Site`に該当しない行は拒否する。
4. 4. `profiles/warehouse_ops.yaml`の形式に従ってコメント付きのプロフィールを記述する。セクター検索用のブロック、資格情報（`must_have_skills`）、認証済みの求人ボードの一覧などを含む。認証されていない求人ボードは除外し、不要なリクエストが発生しないようにする。
5. 5. `--verify`を使用すると、検証済みの求人情報掲示板をすべて閲覧し、一致する求人内容や雇用主情報、各プラットフォームでの分布状況、および除外された求人情報が結果に含まれているかどうかが表示される。除外処理が行われた場合は`1`となる。検証済みの求人情報掲示板がない場合、プロフィール情報はJobSpyのみで処理され、ツールは偽の「0」の値を表示する代わりにその旨を明確に示す。


## <a name="connect-to-antigravity"></a>Antigravityに接続する

SweepyはAntigravityデスクトップアプリ内で動作し、その機能は2つの部分から構成されています。MCPサーバーが検索ツールを提供し、`/sweepy`というショートカットがチャット機能を追加します。

**エージェントに尋ねてください。** Antigravityを開き、チャットを開始し、以下のプロンプトを送信してください：

> 私のためにSweepyをセットアップしてください。`python <PATH_TO_SWEEPY>/server.py`で動作するローカルのMCPサーバーを登録し、`<PATH_TO_SWEEPY>/skills/sweepy`からスキルをインストールしてください。

Antigravityは設定ファイルを作成し、そのスキル関連のファイルをユーザーのマシンに追加します。

**手動で設定します。** 次の手順を順番に実行してください。

1. 1. **MCP サーバーを追加します。** **設定**（歯車アイコン）> **MCP サーバー**を開き、`sweepy` という名前のサーバーを追加します。コマンドを `python` に、引数を `["<PATH_TO_SWEEPY>/server.py"]` に設定します。
2. **スキルのインストール方法。** Windowsでは「skills」フォルダー（`%USERPROFILE%\.gemini\config\skills`）、macOSでは「skills」フォルダー（`~/.gemini/config/skills`）を開きます。`skills/sweepy`から`sweepy`フォルダーをそのディレクトリにコピーした後、Antigravityを再起動してください。
3. 3. **検索を実行します。** チャットに「`/sweepy`」と入力してください。平易な言葉で依頼する場合は、次のように送信してください：「`C:/path/to/resume.pdf`にある私の履歴書からプロフィールを作成し、リモート技術ライターの職種に対する最初の検索を実行してください。」

Antigravityは他のホストと同様にMCPツールを利用している。[MCP統合](https://pvega62.github.io/software/ja/docs/sweepy/reference/mcp-integration)ページでは、Claude Desktop、VS Code、および全てのツール一覧について説明されている。

### <a name="guided-setup-over-mcp"></a>MCPを通じたガイド付きセットアップ

ウィザードのインタビュー機能はエージェントが利用できる。`profile_interview_questions`はウィザードが尋ねる順に17個の質問を返す。各質問にはID、記入されるプロフィール情報、必須かどうかを示すフラグ、および保存されているプロフィールのデフォルト値が含まれる。ユーザーに各質問を尋ねた後、その回答をIDに基づいて`create_profile_from_interview`に送信する。このツールはすべての回答を検証し、履歴書のパスを処理した上で、ウィザードが生成するプロフィールデータをYAMLに書き出す。これにより、チャット内で作成されたプロフィールがウィザード側に表示される。保存されているプロフィールを更新するには`profile_path`を使用する。省略された回答はそのまま保持され、インタビューで尋ねられなかった項目も維持される。

`create_profile`はウィザードの他の画面に移動します。`boards`はピッカーから各エンジンに関連する情報を取得し、`locale_boards`、`free_api`、`keyed_api`も含まれます。`custom_platforms`では集計用のツール（アグリゲーター）を設定し、`export_formats`および`output_dir`ではデータのエクスポート設定を行います。`timezone`ではレポートファイルの名前を決定し、`report_config`ではレポートの表示スタイルやカードの数を設定します。`debug`ではロギング機能を有効にします。`sources_config`ではプロキシ設定や提供元情報、Workdayページの予算などのエンジン設定が引き続き保持されます。

`engine_catalog`は、エージェントがエンジンを選択するために必要な情報を提供するだけで、実際の選択は行わない。この情報には、各エンジンのインストール状況、機能、フライト前に発生したエラー、および対応している国や地域が記載されている。また、各国や地域をサポートするローカルボードの一覧も含まれ、さらに各ネイティブリーダーがプロファイルの対象国に関連して保持しているデータ（シードカウント）も表示される。キー付きのプロバイダーは、そのルートが到達する国々を示し、`serves_country`はプロファイル自体が対応する国々を示す。これにより、Adzunaが19の市場でサービスを提供しているのに対し、USAJobsはアメリカ合衆国内でのみサービスを提供していることがわかる。同じ呼び出しでは、プロファイルが既にどのような検索を行ったかも確認できる。プロファイルの対象国や地域を決定するには`profile_path`を使用し、プロファイル自体が存在しない場合は`location`または`country`を使用する。`configure_engines`はエージェントの選択結果を保存し、`engines`は`sources.enabled`の内容を置き換える。`boards`はエージェントの選択結果を受け取り、`locale_sites`は各ローカルボードがプロファイルの対象国をサポートしているかを確認した後にそれらを有効にする。`dry_run`は計画内容を書き込むことなくその正当性を検証する。`create_profile`は`engines`および`locale_sites`で指定された情報を使用する。エージェントはこれらの情報を基に、一度の呼び出しでプロファイルを作成する。

## <a name="agent-judgment"></a>エージェントの判断

Sweepyは投稿内容に含まれる単語の共通性に基づいてスコアを付けますが、そのスコアリングにはモデルの利用やネットワークの活用はありません。同じ入力データに対して常に同じスコアが出力され、このスコアは文章の表現方法を評価するものであり、適合度を測定するものではありません。MCPサーバーはエージェントの評価結果を予想通りの形で処理します。

`run_sweep`はモデルを呼び出しません。代わりに`assessment_mode: "agent"`、`assessment_required: true`、`assessed_count: 0`を返します。その後、ワークフローは`get_jobs`に進み、各職務について履歴書と照らし合わせた独立した評価が行われます（`submit_judgments`、`render_report`）。すべての評価結果は`judgments`というリストに一括して格納され、24職務分の評価が一度の呼び出しで処理されます。評価済みのカードは`NN% MATCH`に表示され、未評価のカードは`NN% KEYWORD OVERLAP`の状態のままです。

`get_jobs`は、各履歴書の内容が解析された結果を返します。その際、各履歴書の項目（トラック）に関するテキストも含まれます。最終的に返される値は`resume_documents`です。 そのテキストを評価してください。プロフィールの「`must_have_skills`」や「`synonyms`」は、単に決定的なキーワード処理のためのデータとして使用されるだけです。 採用担当者がその文書を読むように、あなたもその文書を読んでみてください。 転用可能なスキル 各項目の内容やその重要性（スコープおよびシニアリティ）について… ドメイン ツール そしてそれが証明する結果もある。 その場合は、投稿に含まれる申請者追跡システムがデータを解析する方法に従って採点を行ってください。 パーサーが標準的な「Experience（経験）」または「Skills（スキル）」セクションで見つけた項目は、証拠として扱われます。 テーブル、ヘッダー、フッター、画像、または2列構成のサイドバー内にある同じテキストや項目は、実際にユーザーの目に届くことがない場合もあるため、その重要性（「重み」）は低いと見なされます。 申込み用URLからATSファミリーの情報が明らかになると、Sweepyはそれをその名前で呼び出す。また、この処理過程においてパーサーがどのようなデータを失うかも記録されている。

`match_pct`では資格や経験が評価されるため、雇用に関する詳細（パートタイムの勤務時間、契約形態、所在地など）は`concerns`に記載されます。候補者がその役職を果たせるかどうかは、持っているスキルや経験が求人情報で指定された要件に合致していない場合にのみ評価対象となり、その場合は採用の可能性が下がります。つまり、ランキングは候補者の利用可能性ではなく、その役職に適しているかどうかを示します。

事例の両方の側面を評価する。`alignment`には、候補者が該当する最も強力な根拠が記載されている。`concerns`には、候補者に不利な点が記載されている。例としては、資格の不足、在職期間のギャップ、パートタイムの勤務時間、契約期間、移住が必要なこと、または給与が最低基準を下回ることなどが挙げられる。この報告書では、これらの情報が要件の行の下に1行で表示され、CSVファイルには`concerns`という列が追加される。キーワードのみを使用した処理では、履歴書に記載されていない求人情報のキーワードが`concerns`に反映される。

`submit_judgments`は`portfolio_highlight`も受け付けます。その求人情報に対応するポートフォリオの内容を渡すと、カードが**ハイライト**表示されます。ハイライト情報が提出されていないカードには、Sweepyが見つけたポートフォリオの内容が一覧表示されます。

## <a name="portfolio-support"></a>ポートフォリオサポート

Sweepyは一度の処理でポートフォリオを読み取り、その内容を各カードに表示します。プロフィールを作成する前にポートフォリオのデータを収集します。オンラインURL、またはローカルのファイル（拡張子`.pdf`、`.docx`、`.md`、`.txt`、`.html`）を指定してください。複数の職種を対象とする場合は、各履歴書ごとに1つのエントリを渡してください。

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

Sweepy はオンラインのポートフォリオを取得して、その見出しとリンクを読み取ります。ページがリクエストをブロックすると、カードはリンクを保持し、作品リストをスキップします。PDF カードはポートフォリオとその作品を表示します。CSV および JSON エクスポートは `portfolio_url`、`portfolio_pieces`、`portfolio_highlight` を追加します。

保存済みのプロフィールにポートフォリオを添付するには、MCP から `set_portfolio` を呼び出すか、ウィザードのポートフォリオ手順に回答します。ヘッドレス設定では `--portfolio` と `--portfolio-track` を受け付けます。

`render_report` は締めくくりの戦略ボックスに `playbook` 引数を取ります。プレーンな文章で記述してください。Sweepy はアンパサンドをエスケープし、改行を改行タグに変換します。`**bold**` は太字テキストとしてレンダリングされ、山かっこはプレーンテキストになります。Sweepy はプレイブックをセッションとともに保存し、後のレンダリングでは生成されたものではなくそれを再利用します。新しいスウィープを開始するとクリアされます。

`agent` モードでは、`render_report` は混在したレポートの構築を拒否します。未評価の求人 ID を列挙したエラーを返します。アシスタントはそのリストを読み取り、不足している ID の判定を送信します。キーワードのみのレポートを希望するプロフィールは `report.assessment: "keyword"` を設定します。コマンドライン実行でもキーワードの重複が報告されます。エージェントが判定を提供しないためです。ゲートをすべてのプロフィールと `export_report` にも適用する必要がある場合は `SWEEPY_REQUIRE_JUDGMENTS=1` を設定してください。

ライブスウィープは求人ボードを 1 分以上スクレイピングします。MCP サーバーはそれをバックグラウンドで実行します。`run_sweep` は最大 45 秒待機し、その後 `job_id` を伴う `sweep_status: "running"` を返します。`completed` を報告するまで `get_sweep_status` をポーリングしてください。クライアントが切断してもスウィープは実行を続けます。ツールのタイムアウトがより厳しいホストでは、待機時間を短縮するために `SWEEPY_MCP_WAIT_SECONDS` を設定してください。

- MCP で作成されたプロフィールは、組み込みエンジンに加え、デフォルトの構成チェックに合格したインストール済みのオプションエンジンを使用します。
- エンジンを明示的に選択するには `sources_config` を指定してください。
- OpenRoles では各企業のスラッグが必要です。

アシスタントは検索ツールで結果を検証し、不足を補うことができます。スキップされたソースと求人を雇用主のキャリアページと照合する必要があります。検証済みの漏れを追加し、アクセスできない求人は未検証としてラベル付けする必要があります。完全なカバレッジを確認できない場合は開示しなければなりません。

セットアップ手順については [MCP 統合](https://pvega62.github.io/software/ja/docs/sweepy/reference/mcp-integration) をお読みください。

すべての MCP ツールは読み取り専用、破壊的、冪等、オープンワールドのヒントを公開します。互換性のあるホストはツールを呼び出す前にそれらのヒントを読み取ります。

## <a name="before-you-upload-your-resume"></a>履歴書をアップロードする前に

レイアウトによって Sweepy が読み取れるテキスト量が決まります。2 段組のデザイン、表、スキャンしたページはエンジンが読み取るテキストを乱し、スコアを下げます。実際のテキストによるきれいな 1 段組が最も確実に抽出でき、応募者追跡システムも同じように読み取ります。

最初のスウィープの前に [履歴書フォーマットのヒント](https://pvega62.github.io/software/ja/docs/sweepy/guides/resume-tips) をお読みください。

## <a name="documentation"></a>ドキュメント

### <a name="getting-started"></a>はじめに

- [概要](https://pvega62.github.io/software/ja/docs/sweepy/intro)
- [インストール](https://pvega62.github.io/software/ja/docs/sweepy/installation)
- [構成](https://pvega62.github.io/software/ja/docs/sweepy/setup)
- [最初のスウィープの実行](https://pvega62.github.io/software/ja/docs/sweepy/first-sweep)
- [結果の理解](https://pvega62.github.io/software/ja/docs/sweepy/understanding-results)
- [ロケールに関する注意事項](https://pvega62.github.io/software/ja/docs/sweepy/locale-caveats)

### <a name="resumes-and-match-scores"></a>履歴書とマッチスコア

- [履歴書フォーマットのヒント](https://pvega62.github.io/software/ja/docs/sweepy/guides/resume-tips)
- [スコアリングと制限](https://pvega62.github.io/software/ja/docs/sweepy/guides/scoring-and-limits)

### <a name="command-and-configuration-reference"></a>コマンドと構成のリファレンス

- [コマンドとフラグ](https://pvega62.github.io/software/ja/docs/sweepy/reference/cli-reference)
- [構成リファレンス](https://pvega62.github.io/software/ja/docs/sweepy/reference/configuration-reference)
- [求人ソースとプラットフォーム](https://pvega62.github.io/software/ja/docs/sweepy/reference/sources-and-platforms)
- [セクター](https://pvega62.github.io/software/ja/docs/sweepy/reference/sectors)
- [MCP 統合](https://pvega62.github.io/software/ja/docs/sweepy/reference/mcp-integration)
- [MCP ツールリファレンス](https://pvega62.github.io/software/ja/docs/sweepy/reference/mcp-tool-reference)
- [開発者リファレンス](https://pvega62.github.io/software/ja/docs/sweepy/reference/developer-reference)

## <a name="legal-and-responsible-use"></a>法的および責任ある使用

Sweepyは公開求人ボードと求人ボードAPIをスクレイピングします。スクレイピングは一部のプラットフォームの利用規約に違反する可能性があります。ツールに依存する前に、それらの規約を確認してください。

- **個人的な求職**に使用してください。一括収集や再配布には使用しないでください。
- レート制限を尊重してください。Sweepyは礼儀正しいUser-Agentとリクエスト間の短い遅延を送信します。`SWEEPY_SOURCE_DELAY`環境変数で遅延を増やせます。
- Sweepyは法的助言を提供しません。

スクレイピングは[`python-jobspy`](https://github.com/Bunsly/JobSpy)を通じて実行され、インストールした場合は[`hirehunt`](https://pypi.org/project/hirehunt/)、[`openroles`](https://pypi.org/project/openroles/)、[`jobdrop`](https://pypi.org/project/jobdrop/)も通じて実行されます。各プロジェクトは独自の使用上の注意を公開しています。Google Jobs、LinkedIn、Indeed、Glassdoorのスクレイピングは、それらのプラットフォームの利用規約に違反する可能性があります。有料プロキシやマネージドアクターを経由したリクエストは、送信者を変えるだけで、プラットフォームがそれを許可するかどうかは変わりません。

## <a name="license"></a>ライセンス

Sweepyは[MIT License](../LICENSE)の下でリリースされています。
