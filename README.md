<div align="center">
  <img src="static/assets/logo-mark.webp" alt="知构引擎标志" width="112" />

  <h1>知构引擎（SCIG）</h1>
  <p><strong>面向小样本科研数据的证据感知科学判断与下一实验决策引擎</strong></p>

<p>
  <img alt="Version" src="https://img.shields.io/badge/version-0.9.1-1f6feb" />
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white" />
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-Optional_Persistence-4169E1?logo=postgresql&logoColor=white" />
  <img alt="Windows Desktop" src="https://img.shields.io/badge/Windows_Desktop-x64-0078D6?logo=windows&logoColor=white" />
  <img alt="Tests" src="https://img.shields.io/badge/tests-62_passing-2ea44f" />
</p>

<p>
  <a href="#核心能力">核心能力</a> ·
  <a href="#windows-桌面离线版">桌面版</a> ·
  <a href="#商业演示模式">商业演示</a> ·
  <a href="#系统架构">系统架构</a> ·
  <a href="#快速开始">快速开始</a> ·
  <a href="#api-参考">API</a> ·
  <a href="#生产部署">生产部署</a> ·
  <a href="#安全与责任边界">安全边界</a>
</p>

</div>

---

## 项目简介

知构引擎（Scientific Cognition & Inference Graph，SCIG）用于辅助研究人员从有限实验数据中完成模型比较、证据审查、异常复核和下一实验规划。系统不会把“拟合最好”等同于“科学规律成立”，而是依次检查：

1. **科学约束**：边界、单调性、可行域与机制先验是否成立；
2. **统计证据**：AICc、BIC 与交叉验证是否支持候选模型；
3. **稳定性证据**：Bootstrap 下的可识别性与预测稳定性是否可靠；
4. **开放集风险**：候选机制不完整或证据冲突时，是否应拒绝形成唯一结论；
5. **行动价值**：在安全、温度、预算和成本约束下，哪个实验点最有信息增益。

> [!IMPORTANT]
> 本项目是科研决策辅助系统，不替代研究人员、实验负责人或安全负责人的最终判断，也不直接控制实验设备。进入真实设备或高风险实验流程前，必须完成领域校准、专家验收和安全联锁集成。

### 项目状态

| 项目 | 当前状态 |
| --- | --- |
| 当前版本 | `0.9.1` |
| 成熟度 | 可运行、可测试、可进行商业演示的科研决策原型，并提供 Windows 离线桌面版 |
| 演示界面 | 封面页（可拖动 3D 徽章 + 账户入口）+ 登录/注册面板 + 证据决策工作台：左侧 01–04 编号目录与章节高亮、四套科研主题、账户卡、论证路径、拟合与实验、渐进披露的证据与记录、33 组化学/材料/能源/环境/高分子数据（3 核心 + 30 案例库）、领域筛选与响应式布局 |
| 桌面端 | Windows 10 / 11 x64 离线桌面程序：PySide6 Qt WebEngine 原生窗口 + 内置 FastAPI 本地服务（仅监听 `127.0.0.1` 随机端口）+ 本地 SQLite；不依赖 Python、PostgreSQL 或网络；安装包与便携 ZIP 随 GitHub Release 发布 |
| 默认工作模式 | 本地规则代理 + 物理约束优化 |
| 生产数据存储 | 网页版推荐外部 PostgreSQL；账号、会话、登录审计与对话/报告记录共用该库；未配置时进入临时模式并在界面明确提示。桌面版固定使用本地 SQLite 文件 |
| 可选大模型 | DeepSeek API；不可用时可配置为本地规则兜底 |
| 自动化验证 | 62 项 `unittest`，覆盖核心分析、33 组案例契约与决策输出、案例目录/单案例接口、账户注册/登录/会话/并发原子限流/哈希存储、预置管理员与用户名登录、代理信任与数据库别名校验、问答意图、大模型解读与降级、HTTP、封面/登录界面静态契约、报告和公式安全，桌面版 SQLite 持久化（账户/会话、对话/分析/报告、并发限流原子性），以及左侧编号目录导航与页脚清理契约 |

## 核心能力

| 能力域 | 实现内容 | 关键输出 |
| --- | --- | --- |
| 数据契约 | CSV、JSON、行式表格；摄氏度、开尔文、华氏度；比例与百分比归一化 | `data_contract`、标准化数据、原始值快照 |
| 数据追溯 | 样本号、批次、仪器、操作员、重复编号、记录时间和数据来源 | `rows[].raw`、`rows[].provenance` |
| 科学约束 | 边界、单调性、可行域投影、反向求解和残差诊断 | `physics_constraints` |
| 候选机制 | 幂律、Arrhenius、Langmuir-Hinshelwood、显式符号回归 | `models`、`symbolic_regression_layer` |
| 证据门控 | 科学约束、AICc/BIC/交叉验证、Bootstrap 稳定性 | `evidence_gates`、`hypothesis_ranking` |
| 异常归因 | 录入问题、测量误差、模型失配与机制变化的后验归因 | `anomaly_attribution` |
| 开放集判断 | 保留 `H_other`，在高不确定性或候选库不足时拒答 | `open_set_decision` |
| 主动实验设计 | 在温度、安全、预算和成本权重约束下推荐下一实验点 | `experiment_design` |
| 报告与审计 | Markdown/DOCX 报告；数据哈希、随机种子、版本和决策链 | `audit`、可下载报告 |
| 商业演示 | 封面页与可拖动 3D 徽章、四套科研主题、决策简报、研究解读、3 组核心实时场景 + 30 组领域案例、领域筛选、渐进式证据视图、实验候选导出、演示路线与研究助手 | `demo_scenarios`、`case_library`、`/api/scenarios`、`/api/interpret`、证据决策工作台 |
| 案例目录 | 33 组案例的元数据、分类计数、样本数、温区与安全上限摘要；按 ID 获取完整案例数据 | `case_library`、`/api/scenarios`、`/api/scenarios/{id}` |
| 用户账户 | 邮箱注册、邮箱或管理员账号登录、预置 `admin` 管理员、30 天 HttpOnly 会话、退出、登录失败限流、登录/注册/退出审计；密码仅保存 scrypt 摘要，会话仅保存令牌哈希 | `users`、`user_sessions`、`auth_events`、`/api/auth/*` |
| 桌面端 | Windows 原生窗口（PySide6 Qt WebEngine）、内置 FastAPI 本地服务、本地 SQLite、菜单与下载对话框、`--smoke-test` 打包自检 | 安装版、便携 ZIP、`SHA256SUMS.txt`（GitHub Release） |
| 交互工作台 | 响应式证据决策工作台、CSV/JSON 导入、报告预览与下载、可选 DeepSeek 适配 | `/api/bootstrap`、`/api/analyze`、`/api/report`、`/api/chat` |

异常样本只会被**标记与解释**，不会被静默删除；所有模型选择均保留证据链和拒答路径。

## Windows 桌面离线版

v0.9.0 起，SCIG 提供独立的 Windows 桌面程序：把同一套证据分析引擎、33 组案例与前端工作台封装为原生窗口，面向没有 Python / PostgreSQL 环境、或不方便联网的使用者。桌面版与网页版共用 `backend/` 与 `zhi_engine/` 的同一套分析内核和界面，不是另起一套实现。v0.9.1 重新设计了左侧章节导航并移除页脚小字。

### 下载

发布页：[GitHub Releases · Rose-ZG/SCIG_V2.0](https://github.com/Rose-ZG/SCIG_V2.0/releases)

| 文件 | 说明 |
| --- | --- |
| `SCIG-Desktop-Setup-0.9.1-windows-x64.exe` | 安装版（推荐）：向导式安装到当前用户目录，创建开始菜单与可选桌面快捷方式，无需管理员权限 |
| `SCIG-Desktop-0.9.1-windows-x64.zip` | 便携版：解压后运行 `SCIG\SCIG.exe`，无需安装 |
| `SHA256SUMS.txt` | 安装包与便携包的 SHA-256 校验值 |

### 首次使用

1. 启动程序。首次打开会解压并初始化本地引擎，通常需要数秒；窗口内会先显示加载页。
2. 预置管理员账号为 `admin`，初始密码为 `092421`。在登录面板的“邮箱 / 管理员账号”输入 `admin` 即可；普通账户仍可通过“注册”创建。登录成功后浏览器 Cookie 与界面状态由随程序内置的 WebEngine 配置文件保存。
3. 选择内置案例或导入 CSV / JSON，即可离线完成模型比较、证据门控、异常复核、开放集判断、下一实验设计与报告导出。
4. 报告与实验计划导出会弹出系统保存对话框，默认定位到“下载”目录；外部链接在系统默认浏览器中打开。

### 本地数据位置

默认数据目录为 `%APPDATA%\SCIG\ZhigouEngine\`：

| 路径 | 内容 |
| --- | --- |
| `scig.sqlite3` | 用户、会话、认证事件、对话、分析记录与报告，使用 WAL 模式的本地 SQLite 文件 |
| `webengine\` | 登录 Cookie、主题与最近分析等界面状态 |
| `logs\desktop.log` | 桌面端运行日志 |

备份该目录即可保留管理员、注册用户与分析记录；删除该目录会重置本地数据，管理员账号会在下次启动时重新预置。桌面版通过环境变量 `ZHIGOU_DESKTOP_DATA_DIR` 或命令行参数 `--data-dir` 支持自定义数据目录，通过菜单“文件 → 打开数据目录”可直接定位。

### 离线架构

```text
┌──────────────────────────────────────────────────────────────┐
│  PySide6 Qt WebEngine 原生窗口（菜单 / 加载页 / 下载对话框）  │
├──────────────────────────────────────────────────────────────┤
│  内置 FastAPI + Uvicorn，仅监听 127.0.0.1 的随机端口          │
├──────────────────────────────────────────────────────────────┤
│  与网页版共用的证据分析内核、33 组案例、报告与认证服务        │
├──────────────────────────────────────────────────────────────┤
│  本地 SQLite（scig.sqlite3）与 WebEngine 配置文件             │
└──────────────────────────────────────────────────────────────┘
```

- 桌面版只监听本机回环地址，不使用外部 PostgreSQL，也不需要联网即可完成全部分析。
- 若系统环境变量中配置了 `DEEPSEEK_API_KEY`（可选 `DEEPSEEK_BASE_URL`、`DEEPSEEK_MODEL`），桌面版会自动启用 DeepSeek 研究解读润色；未配置时使用本地规则，界面会标明解读来源。
- 桌面版启动时会读取 `ZHIGOU_ADMIN_PASSWORD`：非空时自动计算 scrypt 摘要并轮换已存在管理员的密码，适合在启动前设置强密码。其余 `ZHIGOU_ADMIN_*` 变量同样生效。
- 本地 SQLite 数据库未加密；设备多人共用时请依赖 Windows 账户隔离并保护数据目录。

### 本地构建与发布

桌面端由 `.github/workflows/desktop-release.yml` 在推送 `v*` 标签时自动构建并发布：Windows runner 上安装 `requirements-desktop.txt`，用 PyInstaller 打包，运行打包后的 `SCIG.exe --smoke-test` 验证 WebEngine 页面、SQLite 持久化与预置管理员登录，再生成便携 ZIP、Inno Setup 安装包与 `SHA256SUMS.txt`，由 `softprops/action-gh-release` 创建 Release。烟雾报告会作为 Actions artifact 保存。

本地复现：

```powershell
python -m pip install -r requirements-desktop.txt
python -m PyInstaller --clean --noconfirm desktop\scig.spec
$env:ZHIGOU_SMOKE_REPORT = "release\desktop-smoke.json"
Start-Process dist\SCIG\SCIG.exe -ArgumentList "--smoke-test" -Wait
```

安装包由 [Inno Setup](https://jrsoftware.org/isinfo.php) 6 编译（本地从用户级目录调用 `ISCC.exe`，CI 通过 Chocolatey 安装）：

```powershell
ISCC.exe /DMyAppVersion=0.9.1 desktop\installer.iss
```

> [!NOTE]
> 桌面版当前仅提供 Windows x64 构建，安装包与可执行文件尚未进行商业代码签名，首次运行可能触发 SmartScreen“未知发布者”提示；请先用 `SHA256SUMS.txt` 校验文件。预置初始密码 `092421` 为按要求提供的弱密码，仅适合内部演示，正式使用前请通过 `ZHIGOU_ADMIN_PASSWORD` 覆盖这一初始密码。

## 商业演示模式

网页端已升级为“证据决策工作台”：入口是一张研究刊物式的封面，进入后按“决策简报 → 论证路径 → 拟合与实验 → 证据与记录”阅读，把一次科学判断讲成一份可以直接翻阅的**决策备忘录**。v0.6 进一步减少界面小图标，新增四套朴素的科研主题、可拖动 3D 徽章，以及按主题适配的极光、毛玻璃、流光边框、三维倾斜、黏性融合与点击融合。v0.7 将案例库扩展到 **33 组**（3 组核心演示 + 30 组领域数据），新增环境化学、高分子材料两类，加入领域筛选、案例目录与单案例后端接口，并补齐案例契约校验。v0.8 加入邮箱注册/登录与 PostgreSQL 用户库，替换侧栏的工作区占位信息，并继续删减封面和工作台上的装饰性小字。v0.8.1 增加预置管理员账号和用户名登录。v0.9.0 发布 Windows 离线桌面版，同时网页版保持原有部署与访问方式。v0.9.1 重新设计左侧章节导航（目录标识、01–04 编号、末节高亮与点击反馈修复）并移除页脚小字。

### 登录、注册与用户数据库

- **入口**：封面右上角提供“登录 / 注册”；点击“进入工作台”时先打开登录面板，可直接登录、注册，或点“暂不登录，先浏览工作台”以访客身份进入。“浏览 33 组实验数据”也会以访客身份进入并打开案例库。进入工作台后，左上角账户卡可随时打开登录面板或查看账户。
- **管理员账号**：系统在启动或冷启动时幂等预置管理员 `admin`（显示名“管理员”，角色 `admin`，内部邮箱 `admin@scig.local`），初始密码 `092421`。登录面板的“邮箱 / 管理员账号”输入 `admin` 即可；也支持 `admin@scig.local`。预置账号在每次实例初始化时补齐，因此线上未接入数据库时管理员仍可登录，但会话仍属于临时模式。账号弹窗会显示“管理员账户”与 `@admin` 标识。`092421` 是明确按要求提供的弱初始密码，不适合生产：公开部署前请用 `ZHIGOU_ADMIN_PASSWORD` 覆盖，或限制入口访问。
- **界面**：登录与注册共用一张双栏面板，窄屏时为上下布局。登录可填邮箱或管理员账号；注册填写姓名/称呼、邮箱、密码和确认密码；前端先做基本校验，服务端再做最终校验；错误在表单上方就地提示。注册成功后自动登录，并继续进入工作台。面板会明确显示当前账户是“写入用户数据库”还是“临时模式”。
- **用户库**：账户、会话与认证事件写入应用 PostgreSQL 的 `users`、`user_sessions`、`auth_events` 表，与对话、分析记录、报告共用同一个数据库连接配置。桌面版不需要 PostgreSQL，改为写入本机 `%APPDATA%\SCIG\ZhigouEngine\scig.sqlite3` 的同名表（`users`、`user_sessions`、`auth_events`、`conversations`、`messages`、`analysis_runs`、`reports`），界面显示“本地 SQLite · 账户与记录持久化”。`users` 含 `username`、`role` 等字段；普通用户通过邮箱登录，`admin` 通过用户名登录。密码只保存带随机盐的 `scrypt` 摘要（`scrypt$16384$8$1$...`）；浏览器只持有随机生成的会话令牌，数据库只保存其 SHA-256 哈希。
- **会话**：默认 30 天，可用 `ZHIGOU_SESSION_DAYS` 调整；Cookie 名称为 `scig_session`，带 `HttpOnly`、`SameSite=Lax`，HTTPS/生产环境带 `Secure`。每次登录生成新令牌，退出时服务端删除对应会话并清除 Cookie。
- **滥用控制与审计**：同一“登录标识（邮箱或管理员账号）+ IP”在 10 分钟内累计 5 次失败登录后暂停尝试；成功登录会重置失败计数。登录尝试在 `auth_events` 中以 `login_attempt` 原子占位（PostgreSQL 同键使用事务级 advisory lock，SQLite 桌面版使用 `BEGIN IMMEDIATE` 事务与 `busy_timeout`，避免并发请求同时绕过限制），并记录登录成功、失败、限流拦截、注册、管理员预置与退出事件。默认仅信任 socket 对端地址；Vercel 或显式 `ZHIGOU_TRUST_PROXY=true` 时才采用 `X-Forwarded-For`。
- **持久化边界**：连接数据库时账户持久保存；桌面版使用本地 SQLite，账户、会话、对话与报告在重启后保留。网页版未连接数据库的 Serverless 实例使用临时内存账户，页面会显示“临时模式”提示；Serverless 可能把下一次请求路由到没有内存状态的实例，因此刷新或重启后普通账户会失效。预置管理员每次冷启动都会补回，因此 `admin` 可在每个实例登录，但其会话和账户信息仍是临时的。要在线上长期保存账号与会话，请为部署配置 PostgreSQL（见“生产部署”）。
- **最近分析**：仍保存在浏览器 `localStorage`，登录后按账户 ID 隔离，不会上传到用户数据库；“账户”弹窗只展示账户本身与加入/最近登录时间。

> [!NOTE]
> 当前账户系统是轻量身份层：尚未包含邮箱验证、密码找回、多因素认证、第三方登录与账户注销接口；管理员目前只有角色与账户标识，没有额外管理后台或权限控制；工作台仍保留访客路径，分析流程本身不按账户隔离数据。

### 封面与四套科研主题

首次打开页面会进入封面页：左侧为刊头式标题、判断说明与进入按钮，右侧是一枚可拖动的黄铜六边形徽章。徽章保留金属厚度、拉丝、珐琅面与随角度移动的高光；按住拖动即可旋转，双击或按 Home 复位，方向键可微调，也支持触摸拖动。点击“进入工作台”时先打开登录/注册面板，也可点“暂不登录，先浏览工作台”；进入后可从侧栏底部“返回封面”。

| 主题 | 真实场景 | 背景 / 强调 | 适配效果 |
| --- | --- | --- | --- |
| **纸页**（默认） | 实验记录纸、期刊校样 | 暖纸色 + 墨绿；铜色标记 | 暖光窗景极光、黄铜徽章、纸感表面 |
| **蓝图** | 蓝晒工程图、制图台 | 深普鲁士蓝 + 青蓝 / 制图黄 | 灯箱式极光、封面细网格、白色制图线 |
| **石墨** | 暗房、石墨与铜质仪器 | 暖石墨 + 灰绿 / 铜色 | 暗房暖光、低饱和极光、铜色反光 |
| **标本** | 植物与矿物标本纸 | 标本纸 + 苔绿 / 赭石 | 博物馆天光、苔绿与陶土色极光 |

主题可在封面底部与侧栏底部切换，选择会写入浏览器本地存储 `zhigou.theme.v1`，刷新后保持；主题只改变视觉 token，不改变任何分析结果或数据请求。直接进入工作台可在 URL 后加 `?skipCover=1`，便于截图与自动化测试。

侧栏底部只保留必要的信息：**最近分析**收敛为固定高度的单行滑动窗口（最多展示 3 条、保留最近 6 条，超出后在窗口内滚动，并在可滚动方向显示渐隐提示）；每条只显示案例名称与状态点，状态与时间收进悬停提示。主题切换、引擎状态与“返回封面”合并为两行。

v0.8 继续做减法：侧栏顶部的“工作区”占位卡替换为真正的账户卡（访客显示“访客模式”，登录后显示账户名与“账户”入口）；封面删去刊号、英文副题、能力清单、徽章操作提示、图注和说明小字，只留标题、判断说明、两个动作、徽章、主题切换与引擎状态；封面右上角仅保留账户入口。工作台删去顶栏“研究案例 /”前缀、案例编号与时间小字、数据指纹、章节说明、图表副标题和块副标题；v0.9.1 进一步移除页脚小字，合成数据与责任边界说明保留在案例库弹窗、审计卡片与报告中。删除后，首屏重新以判断、证据路径和下一步实验为主。

### 去 AI 感：设计依据与取舍

这次改版参考了以下公开资料，并把结论落到具体取舍：

- [Paralect — Signs of AI slop in design](https://www.paralect.com/blog/signs-of-ai-slop-in-design)：小图标、彩色侧边条、装饰性毛玻璃、统一圆角和光晕都是模板感来源；没有图标也可以是好列表。→ 移除全部界面图标雪碧图（`data-icon` 计数为 0），导航、按钮与空状态改用文字、编号、细线和状态点；去掉研究解读的彩色侧边条；毛玻璃只保留在顶栏、侧栏、弹窗、助手抽屉与封面上的小型切换控件。
- [Creative Bloq — Everything looks the same. Now what?](https://www.creativebloq.com/ai/everything-looks-the-same-now-what) 与 [Built In — The New Skeuomorphism](https://builtin.com/articles/ai-design-slop-era)：AI 会放大默认均值；“技术上正确但可以属于任何产品”才是 AI 感的核心。→ 四套主题均从真实科研材料提炼，封面采用刊物扉页式非对称版式，文案只陈述能力与边界。
- [Nielsen Norman Group — Icon Usability](https://www.nngroup.com/articles/icon-usability/)：多数图标存在歧义，图标旁需要常显文字标签。→ 主要动作全部改为带文字的按钮，只保留 ×、→ 等排版符号、状态点与图表元素。
- [Nielsen Norman Group — Glassmorphism](https://www.nngroup.com/articles/glassmorphism/)：毛玻璃应适量使用，并优先保证文字对比度。→ 数据内容卡片保持不透明，仅浮层使用毛玻璃。
- [IBM Carbon Design System — Motion](https://www.carbondesignsystem.com/building-blocks/foundations/motion/overview)：区分任务型动效与少量表现性时刻；表现性动效应留给少数重要节点。→ 极光只做极慢漂移；3D 倾斜仅用于研究解读、实验便笺与案例卡；封面与主按钮保留一个表现性时刻。
- [web.dev — prefers-reduced-motion](https://web.dev/articles/prefers-reduced-motion) 与 [WCAG 2.2](https://www.w3.org/TR/WCAG22/)：尊重减少动态偏好，正文对比度至少 4.5:1。→ 减少动效时关闭极光漂移、3D 倾斜、黏性/点击融合与位移动画，保留静态状态；四套主题的关键文字 token 已按 4.5:1 校准。
- [Stanford Web Credibility Guidelines](https://credibility.stanford.edu/guidelines.html)：专业、克制并与目的相符的视觉设计有助于建立可信度。→ 案例库弹窗、审计卡片与报告明示合成演示数据与责任边界，主题采用“纸页 / 蓝图 / 石墨 / 标本”这类朴素名词。

### 首屏讲什么

打开工作台后，首屏直接回答四个问题：

1. **结论是什么**：决策徽标与一句话判断（例如“建议补证”“证据闭环”）；
2. **凭什么**：综合证据置信度、五步论证路径与候选机制证据；
3. **哪里还不确定**：H_other 开放集风险、触发因素、异常点与后验归因；
4. **下一步做什么**：受温度、安全、预算和成本权重约束的下一实验点。

围绕这张简报，页面只保留与判断直接相关的层次：

- **论证路径**：科学约束、统计证据、稳定性、开放集、行动价值五个节点串在一条可点击的路径上，不再做重复的指标卡片；
- **拟合与实验**：可交互曲线包含观测点、Bootstrap 90% 预测带、异常点与下一实验位置；旁边只放一张深色的“下一步实验”便笺，说明为什么是这一点；
- **研究解读**：一段像合作者便笺一样的边栏批注。没有模型时由本地规则生成；配置 DeepSeek 后，模型在同一份分析摘要上润色表达，结果返回后淡入替换，不改变任何数字或判断；
- **渐进式证据视图**：默认只露出决策需要的信息；“候选机制 / 风险与异常 / 数据与审计”三个视图按需切换，包含机制对比、开放集后验、异常复核、数据契约、决策轨迹与审计指纹；
- **跨领域数据案例库**：顶部“案例库 33”包含 30 组化学、材料、热电、能源、环境与高分子实验数据，可按 8 个领域筛选并一键载入同一套证据链；
- **交付与追问**：CSV / JSON 导入（支持单位选择）、Markdown 预览、DOCX / Markdown 报告下载、实验计划 CSV 导出，以及证据约束的研究助手。

### 阅读节奏与动效

动效只用来解释“发生了什么变化”，而不是制造热闹：

- **封面与进入**：封面以轻微景深退场，工作台以淡入、轻提与去模糊进入；进入后焦点落到主内容区，可从侧栏底部返回封面；
- **3D 徽章**：可拖动旋转的黄铜徽章，带金属厚度、拉丝环、珐琅面、随角度移动的高光与投影；支持惯性、双击复位、Home 复位与方向键微调；
- **极光与材质**：四套主题各自拥有独立的极光配色；蓝图在封面显示制图细网格，其余主题使用更轻的纸纹或暗房暖光；黄铜徽章在四套主题下都保留，但珐琅底色随主题变化；
- **三维倾斜**：研究解读、下一步实验便笺与案例卡片随指针产生约 ±2.5°–4° 的轻微透视倾斜与高光，只在精确指针设备启用；
- **流光边框**：封面“进入工作台”、主按钮与当前案例卡片使用 1.5px 的铜色/主题色流光边框，慢速绕行；
- **毛玻璃**：顶栏、侧栏、弹窗、报告预览与助手抽屉使用半透明材料和背景模糊；数据卡片、表格与图表保持不透明；
- **黏性融合**：切换主题时，金色下划线与移动墨点通过 SVG goo 滤镜合并；**点击融合**则在按钮、标签、案例卡上触发一次性的三点墨迹融合；
- **案例与证据视图**：切换案例时旧内容先退后、新内容带轻透视淡入，标题、图表与实验卡片同节拍出现；证据视图切换保留 View Transitions；候选机制对比重绘曲线并重新绘线；
- **减少动效**：`prefers-reduced-motion` 下关闭极光漂移、3D 倾斜、徽章惯性、黏性/点击融合与封面位移动画，仍保留所有信息与操作；同时使用 CSS 媒体查询与 JS `matchMedia`。

### 三套一键演示场景

工作台默认展示三套核心场景，全部实时运行真实分析管线。以下数字是当前内置配置（前三个核心演示的安全上限 160°C；新增案例按各自温区设置安全上限；预算 3.0、成本权重 0.08）下的实际输出，修改数据或约束后以页面结果为准。

| 演示场景 | 数据设计 | 当前实际判断 | 适合讲什么 |
| --- | --- | --- | --- |
| **催化转化 · 证据补全**（默认） | 12 个温度点，2 个中等级别异常 | 推荐符号回归#3；H_other 39.8%，高于 35% 门槛；建议在 156.7°C 做判别实验 | “R² 接近 1，为什么不直接下结论？”——拒答、补证与异常复核 |
| **饱和吸附 · 证据闭环** | 9 个点，无注入异常 | Langmuir-Hinshelwood 通过全部门控；H_other 10.2%；0 异常；建议在 156.7°C 验证 | 什么证据状态下可以形成暂定结论 |
| **批次漂移 · 异常复核** | 在演示数据中加入 110°C 突升 | 保留 1 个高严重度异常；H_other 49.6%；物理评分 86.6；建议先复核再补证 | 数据质量优先、原始值保留与风险抬升 |

> [!NOTE]
> 三套核心场景与后续三十组案例库数据均为合成演示数据，不代表真实实验。H_other 与异常后验是启发式概率，只用于展示可解释的决策流程；进入真实科研或生产环境前，必须完成领域数据校准与专家验收。

### 数据案例库：30 组化学、材料与能源实验数据

顶部“案例库 33”入口包含三组核心演示和以下三十组领域数据，覆盖化学催化、化学工艺、材料合成、热电材料、能源材料、环境化学与高分子材料。全部数据进入同一套分析管线；前三组仍保留在顶部快速切换；其余三十组可按领域筛选。

| 领域 | 数据集（ID） | 温度 / 响应设计 | 当前实际结果 |
| --- | --- | --- | --- |
| 化学催化 | **甲醇合成 · Cu/ZnO/Al₂O₃**（`methanol-synthesis`） | 10 点，190–280°C；CO₂ 加氢转化率；250°C 附近 1 个高严重度异常 | 建议先复核异常；H_other 44.4%；判别实验 276.2°C |
| 化学催化 | **丙烷脱氢 · Pt/Al₂O₃**（`propane-dehydrogenation`） | 11 点，450–600°C；丙烷转化率 | 建议补证；H_other 63.8%；2 个中等级别异常；判别实验 590°C |
| 化学催化 | **氨合成 · Ru/CeO₂**（`ammonia-synthesis`） | 10 点，320–500°C；氨合成转化率；低端 3 个中等级别异常 | 建议补证；H_other 73.4%；判别实验 493.8°C |
| 化学催化 | **甲烷干重整 · Ni/La₂O₃**（`methane-dry-reforming`） | 11 点，600–850°C；甲烷干重整转化率；高温端 2 个中等级别异常 | 建议补证；H_other 91.1%；判别实验 811.7°C |
| 化学催化 | **肉桂醛加氢 · Pd/C**（`cinnamaldehyde-hydrogenation`） | 8 点，40–110°C；肉桂醛转化率 | 证据闭环；Langmuir-Hinshelwood；H_other 8.0%；建议 112.9°C |
| 化学工艺 | **酯化反应 · 离子交换树脂**（`ethyl-acetate`） | 9 点，40–80°C；乙酸转化率 | 证据闭环；Langmuir-Hinshelwood；H_other 7.2%；建议 90°C |
| 化学工艺 | **碳酸二甲酯 · 甲醇氧化羰基化**（`dimethyl-carbonate`） | 9 点，90–170°C；甲醇转化率；低端 3 个中等级别异常 | 建议补证；H_other 87.7%；判别实验 172.5°C |
| 化学工艺 | **硝基苯加氢 · 连续流微反应器**（`nitrobenzene-hydrogenation`） | 9 点，80–160°C；硝基苯转化率；140°C 高异常 | 先复核 · 再补证；H_other 67.6%；判别实验 162.1°C |
| 材料合成 | **钙钛矿退火 · 相转化**（`perovskite-anneal`） | 11 点，90–190°C；钙钛矿相转化率；150°C 附近高异常 | 建议先复核异常；H_other 55.6%；判别实验 185.6°C |
| 材料合成 | **MOF 陈化 · 晶化转化**（`mof-crystallization`） | 11 点，40–140°C；晶化转化率；PXRD | 证据闭环；H_other 9.6%；建议 135.6°C |
| 材料合成 | **分子筛晶化 · 相对结晶度**（`zeolite-crystallization`） | 11 点，60–180°C；相对结晶度 | 证据闭环；H_other 9.2%；建议 184.4°C |
| 材料合成 | **二氧化钛晶化 · 溶胶-凝胶**（`tio2-sol-gel`） | 11 点，350–650°C；目标相结晶度 | 证据闭环；Langmuir-Hinshelwood；H_other 31.6%；建议 642.5°C |
| 材料合成 | **尖晶石合成 · 固相煅烧**（`spinel-calcination`） | 11 点，500–800°C；目标相转化率；680°C 高异常 | 先复核 · 再补证；H_other 86.0%；判别实验 792.5°C |
| 材料合成 | **MOF 后修饰 · UiO-66-NH₂**（`mof-post-synthetic`） | 9 点，40–120°C；后修饰转化率；含不确定度 | 证据闭环；Langmuir-Hinshelwood；H_other 9.4%；建议 122.1°C |
| 材料合成 | **碳点水热 · 柠檬酸体系**（`carbon-dots-hydrothermal`） | 11 点，120–220°C；前驱体转化率；200°C 高异常；含不确定度 | 先复核 · 再补证；H_other 77.4%；判别实验 215.6°C |
| **热电材料** | **热电晶体 · 退火相转化**（`thermoelectric-anneal`） | 11 点，80–280°C；XRD/Rietveld 目标相转化率；含批次、样品号、仪器、操作员与不确定度 | 证据闭环；Langmuir-Hinshelwood；H_other 10.5%；建议 271.9°C |
| **热电材料** | **热电薄膜 · 硒化相转化**（`thermoelectric-selenization`） | 11 点，320–520°C；目标相转化率；440°C 附近高异常 | 建议先复核异常；H_other 86.0%；判别实验 511.2°C |
| **热电材料** | **半赫斯勒合金 · 退火有序化**（`half-heusler-anneal`） | 11 点，500–800°C；有序化转化率；含不确定度 | 数据干净但 H_other 38.0% 略高于门槛；建议补证；判别实验 792.5°C |
| **热电材料** | **SnSe 陶瓷 · 热压烧结**（`snse-sintering`） | 11 点，400–600°C；目标相转化率；含不确定度 | 数据干净但 H_other 38.0% 略高于门槛；建议补证；判别实验 591.7°C |
| **热电材料** | **Bi₂Te₃ 晶体 · 区熔退火**（`bi2te3-zone-melting`） | 11 点，250–450°C；目标相转化率；含不确定度 | 证据闭环；Langmuir-Hinshelwood；H_other 14.2%；建议 441.7°C |
| 能源材料 | **固态电解质 · 烧结相转化**（`solid-electrolyte-sintering`） | 11 点，600–1000°C；目标相转化率；XRD/Rietveld | 数据干净但 H_other 38.0% 略高于门槛；建议补证；判别实验 973.8°C |
| 能源材料 | **锂电正极 · 煅烧相转化**（`lithium-cathode-calcination`） | 9 点，650–850°C；层状相转化率；750°C 附近高异常 | 建议先复核异常；H_other 69.8%；判别实验 860°C |
| 能源材料 | **硅碳负极 · 热解包覆**（`silicon-carbon-anode`） | 11 点，600–900°C；碳包覆转化率；810°C 高异常；含不确定度 | 先复核 · 再补证；H_other 39.1%；判别实验 696.7°C |
| 能源材料 | **钠电正极 · 煅烧相转化**（`sodium-cathode`） | 11 点，650–950°C；层状相转化率；含不确定度 | 数据干净但 H_other 38.0% 略高于门槛；建议补证；判别实验 933.3°C |
| 能源材料 | **硫化物电解质 · 退火晶化**（`sulfide-electrolyte`） | 11 点，180–320°C；目标相转化率；含不确定度 | 证据闭环；Langmuir-Hinshelwood；H_other 13.4%；建议 316.7°C |
| 能源材料 | **钙钛矿吸光层 · 热退火结晶**（`perovskite-solar`） | 9 点，80–160°C；相对结晶度；含不确定度 | 证据闭环；Langmuir-Hinshelwood；H_other 9.8%；建议 162.1°C |
| 环境化学 | **芬顿氧化 · 苯酚降解**（`fenton-phenol`） | 9 点，30–70°C；苯酚降解率；45°C 中等级别异常 | 建议补证；H_other 59.1%；判别实验 52.1°C |
| 环境化学 | **VOCs 催化氧化 · Mn-Ce 氧化物**（`voc-catalytic-oxidation`） | 12 点，150–315°C；甲苯转化率；285°C 高异常 | 先复核 · 再补证；H_other 85.1%；判别实验 306.2°C |
| 高分子材料 | **环氧树脂固化 · 胺类固化剂**（`epoxy-curing`） | 9 点，90–170°C；环氧基转化率 | 证据闭环；Langmuir-Hinshelwood；H_other 7.6%；建议 80.0°C |
| 高分子材料 | **PLA 醇解 · 丙交酯收率**（`pla-depolymerization`） | 11 点，140–200°C；丙交酯收率；188°C 高异常 | 先复核 · 再补证；H_other 86.0%；判别实验 185.0°C |

点击顶部“案例库 33”后，可按“全部 / 核心演示 / 化学催化 / 化学工艺 / 材料合成 / 热电材料 / 能源材料 / 环境化学 / 高分子材料”筛选；筛选只改变浏览范围，不改变数据或分析结果。每张案例卡片都会显示样本数、温度范围与数据描述；点击卡片后，顶部会出现该案例的临时标签，标题、摘要、论证、图表与实验建议全部按新数据重算。“风险与异常”“数据与审计”中的批次、样品号、仪器、操作员、重复编号、记录时间和原始 `source` 也会随数据一起保留。热电材料与多种能源/材料案例带 `uncertainty` 字段，用于异常归因中的测量误差判断。

后端将案例库收拢为可校验的目录结构（`zhi_engine/scenarios.py`）：`demo_scenarios()` 返回 33 组完整数据；`scenario_catalog()` 生成轻量目录、8 个领域的计数与温区摘要；`get_scenario(id)` 按 ID 查找单组数据；`validate_scenarios()` 检查 ID 唯一性、索引、分类、温区/安全上限、转化率范围与批次/样品/仪器/操作员/来源字段。全部 33 组案例都走同一套校验与分析管线。

### 大模型用在哪里

大模型只负责**表达与追问**，不参与科学计算，也不会改写结论：

| 位置 | 作用 | 输入 / 边界 |
| --- | --- | --- |
| 决策简报边栏“研究解读” | 生成 `note_title`、`note`、`experiment_reason`、`follow_up` 四个字段，把判断写得更像资深合作者的批注 | 只接收服务端整理的紧凑分析摘要（样本数、门控、H_other、实验点与约束等），不接收原始数据行，不允许编造或改写数字 |
| 研究助手 | 回答拒答依据、公式含义、物理约束、异常与下一步实验设计 | 使用当前分析结果作为上下文；本地规则兜底始终可用 |
| 报告 / 实验导出 | **不调用大模型** | Markdown、DOCX、CSV 均由确定性引擎生成，保证同一份结果可复现 |

调用流程与降级策略：

1. `/api/analyze` 先完成确定性分析；只有 `/api/bootstrap` 报告 `llm_provider.enabled=true` 时，前端才请求 `/api/interpret`；
2. 页面会**立即**显示本地规则解读（标签为“本地规则”）；模型响应返回后以淡入方式替换，标签切换为“DeepSeek 辅助”，避免读者等待空白；
3. 服务端按分析摘要哈希缓存解读结果（30 分钟），切换回已看过的案例不会重复请求；输出字段经过长度与 JSON 解析校验；
4. 模型调用失败、超时或返回格式异常时，静默保留本地解读，不阻塞分析、报告与实验导出；服务端超时上限 18 秒，前端 22 秒后自动回退；
5. 前端同时缓存本次会话的模型解读；快速切换案例时，旧请求结果会被丢弃，不会串到当前证据链上。
6. 首屏解读返回后，工作台只会在后台预取其余两个**核心**案例的解读（不会批量调用案例库中的三十组数据）；切换核心案例时直接命中预取或服务端缓存，避免每次都要等模型数秒。案例库数据按需生成解读，模型生成需要数秒时本地解读会先出现。
7. 前端会把案例的标题、类别与响应定义作为 `context` 发给 `/api/interpret`；服务端只把这份轻量上下文并入分析摘要，让模型使用“退火、晶化、烧结、相转化”等对应领域词汇，而不是把所有数据都叫作转化率。

启用方式（密钥只放在服务端环境变量，不写入前端和仓库）：

```powershell
$env:DEEPSEEK_API_KEY="sk-..."
# 可选；如使用兼容 OpenAI 协议的代理地址或其它模型名
$env:DEEPSEEK_BASE_URL="https://api.deepseek.com"
$env:DEEPSEEK_MODEL="deepseek-v4-pro"
python main.py
```

未配置密钥时，工作台的本地解读、研究助手、图表、证据视图与报告全部可用；配置后重启服务即可启用模型润色，无需改动前端代码。页面会明确标出解读来源，用户始终能看到“哪些是分析引擎的数字，哪些是模型辅助的表达”。

### 3 分钟演示路线

1. 先在封面停留：拖动黄铜徽章，切换一两种主题（纸页 / 蓝图 / 石墨 / 标本），说明主题只换材质不换数据，再点“进入工作台”；
2. 默认进入“催化转化 · 证据补全”：先用首屏说明结论、H_other 风险与下一实验点；
3. 点击“论证路径”第 4 步，解释“高拟合度为何仍触发补证”；
4. 在“证据与记录 → 候选机制”点击另一行，观察上方曲线重新绘出、公式与证据分同步变化；再用“查看候选机制”回到明细；
5. 打开“查看候选点”，展示受约束候选集并导出实验计划，说明系统只给建议、不直接控制设备；
6. 切换顶部“证据闭环”“异常复核”对比判断差异；点击“生成报告”预览并下载 DOCX / Markdown；最后点“研究解读”下的“继续追问”，看同一份证据如何被接着问下去；
7. 需要跨领域时，点顶部“案例库 33”，按领域筛选并载入热电晶体、半赫斯勒合金、SnSe 陶瓷、硫化物电解质、芬顿氧化、PLA 醇解等数据，展示同一套证据链如何适配不同化学、材料、能源、环境与高分子场景。

侧栏中的“**演示路线**”内置同一路线，可直接从案例 01 开始演示。工作台在宽度不超过约 1120px 时折叠侧栏导航；平板上顶部案例切换会折到第二行，手机上证据视图改为单列，图表与排行保留横向滑动。

## 系统架构

```mermaid
flowchart LR
    A[CSV / JSON / 表格数据] --> B[数据契约与单位归一化]
    B --> C[科学约束与可行域检查]
    C --> D[机制模型 + 符号回归]
    D --> E[统计证据门控]
    E --> F[Bootstrap 稳定性]
    F --> G{开放集判断}
    G -->|证据充分| H[候选机制排序]
    G -->|证据冲突| I[拒答与补证建议]
    H --> J[受约束的下一实验设计]
    I --> J
    J --> K[Markdown / DOCX 报告]
    J --> L[(PostgreSQL / SQLite 审计记录)]
```

### 运行时分层

```text
┌──────────────────────────────────────────────────────────────┐
│  展示层：HTML + CSS + JavaScript 工作台（浏览器 / WebEngine） │
├──────────────────────────────────────────────────────────────┤
│  接口层：本地 ThreadingHTTPServer / FastAPI（桌面内置 Uvicorn）│
├──────────────────────────────────────────────────────────────┤
│  决策层：科学约束 → 统计证据 → 稳定性 → 开放集 → 实验设计    │
├──────────────────────────────────────────────────────────────┤
│  模型层：机制模型、符号回归、异常归因、可行域投影            │
├──────────────────────────────────────────────────────────────┤
│  基础设施：PostgreSQL / SQLite、DOCX、DeepSeek、Vercel / 桌面 │
└──────────────────────────────────────────────────────────────┘
```

## 技术栈

### 后端与接口

| 技术 | 版本/要求 | 用途 |
| --- | --- | --- |
| Python | `>= 3.10`，推荐 `3.12` | 分析引擎、接口服务与报告生成 |
| FastAPI | `>= 0.115` | 生产 API、静态资源服务与 OpenAPI 文档 |
| Uvicorn | `>= 0.30` | ASGI 服务运行时 |
| Python 标准库 HTTP Server | Python 内置 | 零额外 Web 框架的本地演示入口 |

### 科学计算与决策

| 技术/方法 | 用途 |
| --- | --- |
| Python `math` / `statistics` | 轻量数值计算、拟合评分和统计摘要 |
| 机制模型 | 幂律、Arrhenius、Langmuir-Hinshelwood 候选机制 |
| 显式符号回归 | 安全受限的基函数组合、公式搜索与重拟合 |
| AICc / BIC / 交叉验证 | 小样本模型比较与泛化证据 |
| Bootstrap | 参数可识别性、排名稳定性与预测区间检查 |
| 开放集 `H_other` | 候选库不完备时的拒答与风险控制 |
| 受约束信息增益 | 下一实验点推荐 |

### 数据、报告与集成

| 技术 | 版本/要求 | 用途 |
| --- | --- | --- |
| PostgreSQL | 生产持久化推荐（网页版） | 对话、分析结果和报告审计记录 |
| SQLite | Python 标准库 `sqlite3` | 桌面版本地持久化：账户、会话、认证事件、对话、分析与报告 |
| Psycopg 3 | `>= 3.2` | PostgreSQL 驱动与 JSONB 数据访问 |
| pg0-embedded | `>= 0.15.1` | 本地演示的内嵌 PostgreSQL |
| python-docx | `>= 1.1` | DOCX 科研报告生成 |
| DeepSeek API | 可选 | 对话解释与结果表达增强 |
| Vercel Python Runtime | 配置见 `vercel.json` | Serverless 部署入口 |

### 前端与工程质量

| 技术 | 用途 |
| --- | --- |
| HTML5 / CSS3 / Vanilla JavaScript | 无构建步骤的封面与证据决策工作台；SVG 拟合曲线、响应式布局与本地演示状态 |
| CSS 变量主题、内联 SVG 滤镜与原生 3D 变换 | 四套主题 token、毛玻璃、极光、流光边框、3D 徽章/倾斜、goo 黏性融合与点击融合；不依赖第三方动画库或外部字体 |
| `unittest` | 核心分析与接口自动化测试 |
| `pyproject.toml` / Setuptools | Python 包元数据、依赖和可编辑安装 |
| Git | 源码版本管理与审计 |

### 桌面端打包与发布

| 技术 | 版本/要求 | 用途 |
| --- | --- | --- |
| PySide6（Qt WebEngine） | `6.12.1` | 原生窗口、Chromium 内核、菜单、下载对话框与外部链接 |
| SQLite | Python 内置 `sqlite3` | 桌面版本地数据库（WAL、`BEGIN IMMEDIATE` 原子限流占位） |
| PyInstaller | `6.22.3` | Windows onedir 打包（过滤 DevTools 调试资源，缩小体积） |
| Inno Setup | `6.x` | 简体中文安装向导、开始菜单/桌面快捷方式与卸载 |
| GitHub Actions | `.github/workflows/desktop-release.yml` | `v*` 标签触发构建、打包烟雾测试与 GitHub Release 发布 |

> [!NOTE]
> 当前核心数值流程刻意保持轻量，不依赖 NumPy、SciPy 或 scikit-learn。若未来引入大规模矩阵计算或更复杂优化器，应同步补充基准测试、数值容差和依赖治理策略。

## 代码结构

```text
SCIG/
├─ main.py                  # 推荐的本地启动入口
├─ app.py                   # 本地 HTTP 服务与内嵌数据库运行时
├─ backend/
│  └─ server.py             # FastAPI / Vercel 生产入口
├─ desktop/
│  ├─ main.py               # Qt WebEngine 原生窗口、本地服务启动、菜单与烟雾自检
│  ├─ backend.py            # 桌面运行时组合（SQLite + AuthService + 可选 DeepSeek）
│  ├─ scig.spec             # PyInstaller 打包配置
│  ├─ installer.iss         # Inno Setup 安装包脚本
│  ├─ version_info.txt      # Windows 文件版本信息
│  ├─ README.txt            # 随包分发的用户说明
│  ├─ release-notes.md      # Release 说明模板
│  ├─ assets/app.ico        # 应用图标
│  └─ installer-languages/  # Inno Setup 简体中文语言文件
├─ zhi_engine/
│  ├─ analysis.py           # 数据标准化、物理约束、模型拟合与总流程
│  ├─ decision.py           # 证据门控、Bootstrap、开放集与实验设计
│  ├─ symbolic.py           # 安全公式求值、符号搜索与基函数重拟合
│  ├─ chat.py               # 证据约束的本地问答意图与回答
│  ├─ interpretation.py     # 研究解读提示词、解析、缓存与无密钥降级
│  ├─ scenarios.py          # 33 组案例数据、目录生成与契约校验
│  ├─ reporting.py          # Markdown / DOCX 报告生成
│  ├─ store.py              # PostgreSQL 数据访问与记录持久化
│  ├─ auth.py               # scrypt 密码、会话令牌、Cookie 与认证服务
│  ├─ user_store.py         # 用户、会话与登录审计表；无数据库时的临时实现
│  ├─ sqlite_store.py       # 桌面版 SQLite 数据访问（对话/分析/报告/用户/会话/审计）
│  ├─ runtime_config.py     # 数据库地址、Cookie 与运行配置解析
│  └─ deepseek_client.py    # 可选 DeepSeek 对话适配器
├─ static/
│  ├─ index.html            # 封面 + 证据决策工作台页面
│  ├─ styles.css            # 基础视觉、布局与部件样式（四套主题 token 在顶部）
│  ├─ theme.css             # 封面、3D 徽章、极光 / 毛玻璃 / 流光 / 融合等质感交互
│  ├─ app.js                # 前端交互、主题与封面、SVG 图表、导入、报告与助手抽屉
│  └─ assets/               # 标志、透明徽章（logo-badge.webp）与静态资源
├─ tests/                   # 自动化测试（含 test_sqlite_store.py）
├─ .github/workflows/       # desktop-release.yml：Windows 打包与 GitHub Release
├─ requirements-desktop.txt # 桌面端构建依赖
├─ .env.production.example  # 生产环境变量模板
├─ pyproject.toml           # 包与依赖配置
└─ vercel.json              # Vercel 路由与运行时配置
```

## 快速开始

> [!TIP]
> 如果只想直接使用桌面版，无需按以下步骤安装 Python：前往 [GitHub Releases](https://github.com/Rose-ZG/SCIG_V2.0/releases) 下载 Windows 安装包或便携包即可，详见 [Windows 桌面离线版](#windows-桌面离线版)。

### 1. 环境要求

- Python 3.10 或更高版本；推荐 Python 3.12；
- Windows PowerShell、macOS 或 Linux 终端；
- 首次安装依赖时可访问 Python 包索引；
- 如需持久保存对话和审计记录，生产部署需提供外部 PostgreSQL。

确认 Python 版本：

```shell
python --version
```

### 2. 创建并激活虚拟环境

```shell
python -m venv .venv
```

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

安装项目及其依赖：

```shell
python -m pip install --upgrade pip
python -m pip install -e .
```

### 3. 启动本地工作台

```shell
python main.py
```

浏览器访问：<http://127.0.0.1:8000>

本地入口默认允许使用内嵌 PostgreSQL，并在未配置 DeepSeek 时使用本地规则代理，适合演示和开发验证。注册与登录会写入该内嵌库的 `users`、`user_sessions` 与 `auth_events` 表，重启本地服务后账号和会话仍然有效。启动后即预置管理员 `admin`，可直接用初始密码登录。

启动后默认载入“催化转化 · 证据补全”演示场景。可切换顶部三套核心案例、打开“案例库 33”按领域筛选三十组化学/材料/能源/环境/高分子数据、点击侧栏“演示路线”，或直接导入自己的 CSV / JSON 数据体验完整证据链。

### 4. 运行测试

```shell
python -m unittest discover -s tests -v
```

预期结果：62 项测试全部通过。测试覆盖：

- 单位归一化、原始值保留与追溯字段；
- 三道证据门控、Bootstrap 稳定性和开放集拒答；
- 33 组案例的契约完整性与分析输出可用性、“补证 / 闭环 / 异常复核”状态覆盖、新案例的模型家族多样性，以及来源字段与不确定度；
- 案例目录、分类计数、单案例查询与 `validate_scenarios()` / `get_scenario()` 契约；
- 账户注册、自动登录、重复邮箱、错误密码、JSON Content-Type 限制、Cookie 属性、会话恢复、退出失效、会话过期、失败登录并发原子限流与成功重置，以及 scrypt 密码摘要和会话令牌哈希存储；
- 预置管理员在内存与 FastAPI 临时模式下的初始化、按用户名/邮箱登录、角色与用户名返回、重复初始化幂等、环境变量覆盖密码滚动，以及管理员种子配置解析；
- 桌面版 SQLite 持久化：桌面运行时组合（`desktop` 模式 / `sqlite` 模式 / 无 DeepSeek）、管理员预置与用户名登录、普通账户注册与会话跨实例读取、对话/分析/报告记录落库、并发登录限流原子占位与成功重置；
- 数据库连接变量优先级与托管别名、非 Postgres 连接拒绝、Cookie `Secure` 默认值与显式覆盖/空值回退、代理 IP 信任策略与会话有效期解析；
- 本地研究助手对拒答、下一步实验与异常问题的证据约束回答；
- 研究解读的本地兜底、DeepSeek JSON 解析、摘要内容、缓存与调用失败降级；
- 异常后验归因与受约束实验推荐；
- 审计摘要与结果可重复性；
- 安全公式求值与符号基函数重拟合；
- 本地 HTTP（含 `/api/health`、`/api/interpret`、`/api/auth/*`、`/api/scenarios`、`/api/scenarios/{id}` 与 404）、FastAPI 能力一致性与 DOCX 二进制响应；
- 封面/主题/登录界面静态契约：封面控件、账户入口、登录与注册表单、账户弹窗、主题切换入口、三套覆盖主题样式表（蓝图 / 石墨 / 标本）、无图标雪碧图、透明 WebP 徽章与 `image/webp` 响应；
- 界面减法回归：刊号、英文副题、能力清单、徽章操作提示、图注、章节/块副标题、数据指纹、旧工作区占位卡与页脚版本提示小字不再出现；
- 左侧章节导航契约：01–04 编号目录、`aria-current` 初始状态、目录分隔与高亮状态切换逻辑；
- Markdown 与 DOCX 报告生成。

## 数据契约

### 最小要求

- 至少 4 行有效数据；
- 每行必须包含温度和转化率；
- 温度必须是有限数值；
- 转化率建议位于 `[0, 1]`，越界值会进入科学约束诊断；
- 支持行对象、行数组或 CSV 文本。

### 推荐字段

| 标准字段 | 必需 | 支持别名示例 | 说明 |
| --- | :---: | --- | --- |
| `temperature` | 是 | `temp`、`t`、`x`、`温度` | 温度自变量 |
| `conversion` | 是 | `response`、`yield`、`y`、`转化率` | 转化率/响应值 |
| `temperature_unit` | 否 | `temp_unit`、`温度单位` | `C`、`K` 或 `F` |
| `conversion_unit` | 否 | `response_unit`、`转化率单位` | `fraction` 或 `percent` |
| `uncertainty` | 否 | `error`、`sigma`、`测量误差` | 测量不确定度 |
| `batch` | 否 | `批次` | 批次标识 |
| `sample_id` | 否 | `source_id`、`样本号` | 样本追溯标识 |
| `instrument` | 否 | `device`、`仪器` | 仪器信息 |
| `operator` | 否 | `researcher`、`操作员` | 操作人员 |
| `replicate` | 否 | `repeat`、`重复编号` | 重复实验编号 |
| `recorded_at` | 否 | `timestamp`、`记录时间` | 采集时间 |
| `source` | 否 | `data_source`、`数据来源` | 数据来源 |

系统内部统一使用摄氏度和 `[0, 1]` 比例值，同时在 `raw` 字段保留原始输入。

## API 参考

### 接口总览

| 方法 | 路径 | 用途 | 持久化要求 |
| --- | --- | --- | --- |
| `GET` | `/api/health` | 检查部署、数据库模式与 DeepSeek 配置状态 | 无 |
| `GET` | `/api/auth/session` | 读取当前浏览器登录状态、用户公开信息与账户持久化标记 | 无数据库时为临时账户模式 |
| `POST` | `/api/auth/register` | 邮箱注册；成功后写入用户库并自动登录（设置 `scig_session` Cookie） | 数据库用于持久保存；无数据库时仅当前实例有效 |
| `POST` | `/api/auth/login` | 邮箱或管理员账号 + 密码登录并轮换会话令牌 | 同上 |
| `POST` | `/api/auth/logout` | 撤销当前会话并清除 Cookie | 同上 |
| `GET` | `/api/bootstrap` | 获取工作台能力、33 组案例（`demo_scenarios`）、案例目录摘要（`case_library`）、演示结果与配置警告 | 无数据库时可降级返回 |
| `GET` | `/api/scenarios` | 获取 33 组案例的轻量目录、8 个领域计数与样本/温区摘要（不含原始数据行） | 无 |
| `GET` | `/api/scenarios/{id}` | 获取单个案例的完整元数据与 `dataset`（可直接提交 `/api/analyze`）；未知 ID 返回 404 | 无 |
| `POST` | `/api/analyze` | 执行完整科学判断流程 | 临时模式可用；数据库用于审计持久化 |
| `POST` | `/api/interpret` | 基于当前分析生成“研究解读”和实验理由；无密钥或调用失败时回退本地规则 | 无 |
| `POST` | `/api/chat` | 生成本地规则或 DeepSeek 对话回复 | 临时模式可用；数据库用于历史持久化 |
| `POST` | `/api/report` | 生成 Markdown 或 DOCX 报告 | 临时模式可用；数据库用于记录持久化 |
| `GET` | `/api/conversations/{id}` | 读取对话与分析记录 | 临时模式仅保证当前函数实例内可用 |

FastAPI 部署还提供自动接口文档：`/docs` 和 `/redoc`。

`/api/bootstrap` 返回 33 个完整演示场景（每个含 `id`、`short_label`、`title`、`focus`、`category`、`description` 与可直接提交给 `/api/analyze` 的 `dataset`），并附带 `case_library`：包含 `total`、`quick`、`library`、`featured`、8 个领域的 `categories` 计数，以及不含数据行的 `scenarios` 摘要。工作台切换场景时不会读取静态写死的结果，而是重新运行分析管线。

`GET /api/scenarios` 返回同一份目录（不含数据集），适合浏览与轻量集成；`GET /api/scenarios/{id}` 返回完整案例数据，例如：

```shell
curl http://127.0.0.1:8000/api/scenarios
curl http://127.0.0.1:8000/api/scenarios/sulfide-electrolyte
```

本地 `app.py` 与 FastAPI `backend/server.py` 提供一致的目录和单案例路由；案例库在生成时会经过 `validate_scenarios()` 契约校验。

### 账户与认证接口

本地与 FastAPI 入口提供同一套认证路由。注册示例（请替换邮箱与密码）：

```shell
curl -i -c cookies.txt -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"display_name":"林知夏","email":"lin@example.test","password":"ScigPass2026!"}'

curl -b cookies.txt http://127.0.0.1:8000/api/auth/session
curl -b cookies.txt -X POST http://127.0.0.1:8000/api/auth/logout \
  -H "Content-Type: application/json" -d '{}'
```

预置管理员登录示例（请在生产环境先通过 `ZHIGOU_ADMIN_PASSWORD` 覆盖初始密码）：

```shell
curl -i -c admin-cookies.txt -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"admin","password":"092421"}'
```

注册/登录成功返回统一的会话状态（不包含密码或会话令牌）：

```json
{
  "authenticated": true,
  "user": {
    "id": "b1f5c1d8-…",
    "email": "lin@example.test",
    "username": null,
    "display_name": "林知夏",
    "role": "member",
    "created_at": "2026-12-29T03:20:00+00:00",
    "last_login_at": "2026-12-29T03:20:00+00:00"
  },
  "persistent": true,
  "persistence": "postgres",
  "database_mode": "embedded",
  "session_days": 30
}
```

- 注册体字段：`display_name`（也兼容 `name`）、`email`、`password`；密码需为 8–128 位且同时包含字母和数字。
- 登录体字段：`identifier`（邮箱或管理员账号，兼容旧字段 `email`）、`password`；邮箱和用户名均大小写不敏感。管理员登录后响应中的 `user.username` 为 `admin`、`user.role` 为 `admin`；普通用户 `username` 为 `null`。
- 登录错误统一返回“账号或密码不正确。”；登录标识格式错误返回 `invalid_identifier` 或 `invalid_email`。
- 登录、注册与退出请求必须使用 `Content-Type: application/json`；仅靠简单跨站表单或 `text/plain` 请求无法触发账户操作，否则返回 `415` 与 `code=unsupported_media_type`。
- 认证响应带 `Cache-Control: no-store`；会话 Cookie 默认 `Max-Age=2592000`（30 天）、`HttpOnly`、`SameSite=Lax`，HTTPS/生产环境附带 `Secure`。
- 认证成功与失败响应都带 `Cache-Control: no-store`，FastAPI 还会带 `Vary: Cookie`；服务端未处理异常仅返回通用错误，不暴露堆栈或数据库细节。
- 用户不存在时仍执行一次等效的 scrypt 校验，以减小邮箱枚举的时序差。连续失败登录会返回 `429` 与 `code=too_many_attempts`。
- 失败响应体为 `{"error": "...", "code": "..."}`，可能的 `code` 包括 `invalid_identifier`、`invalid_email`、`invalid_name`、`invalid_password`、`email_taken`、`invalid_credentials`、`too_many_attempts`、`auth_unavailable`。
- `/api/auth/session` 在未登录、Cookie 缺失或过期时返回 `authenticated=false`、`user=null`，但保留 `persistent` / `persistence` 信息，供界面提示临时模式。

`/api/health` 额外返回 `auth_persistence`、`database_source` 与 `database_env`（仅环境变量名，不含值），便于确认线上是否真正连接了用户数据库。

`POST /api/interpret` 接收 `{"result": <一次 /api/analyze 的返回>, "context": {"title": "...", "category": "...", "description": "..."}}`，也兼容只传 `{"dataset": {...}}`（服务端会先执行分析）。`context` 是可选领域上下文，只用于让模型使用正确的案例词汇，不进入数值计算。响应包含 `note_title`、`note`、`experiment_reason`、`follow_up`、`source`（`deepseek` / `local` / `local_fallback`）、`cached` 与 `llm` 元数据。该接口只生成表达字段，不修改 `result` 中的任何数值、门控或推荐实验点。

### 分析请求示例

`POST /api/analyze`

```json
{
  "dataset": {
    "data": [
      {
        "sample_id": "S-001",
        "temperature": 313.15,
        "temperature_unit": "K",
        "conversion": 16.0,
        "conversion_unit": "percent",
        "uncertainty": 1.2,
        "batch": "B07",
        "instrument": "reactor-2",
        "operator": "researcher-a",
        "replicate": 1,
        "source": "lab-notebook-2026-09"
      },
      {
        "sample_id": "S-002",
        "temperature": 323.15,
        "temperature_unit": "K",
        "conversion": 22.5,
        "conversion_unit": "percent",
        "batch": "B07"
      },
      {
        "sample_id": "S-003",
        "temperature": 333.15,
        "temperature_unit": "K",
        "conversion": 31.0,
        "conversion_unit": "percent",
        "batch": "B08"
      },
      {
        "sample_id": "S-004",
        "temperature": 343.15,
        "temperature_unit": "K",
        "conversion": 40.2,
        "conversion_unit": "percent",
        "batch": "B08"
      }
    ],
    "config": {
      "bootstrap_samples": 36,
      "cv_folds": 4,
      "random_seed": 2026,
      "experiment_constraints": {
        "temperature_min": 40,
        "temperature_max": 180,
        "safety_max_temperature": 160,
        "budget": 3.0,
        "cost_weight": 0.08
      }
    }
  },
  "conversationId": "optional-conversation-id"
}
```

> [!CAUTION]
> API 顶层字段是 `dataset`。`data` 和 `config` 位于 `dataset` 内部；若省略 `dataset`，服务会使用内置演示数据。

### 主要分析配置

| 配置 | 默认值 | 约束/说明 |
| --- | ---: | --- |
| `temperature_unit` | `C` | 全局温度单位：`C`、`K` 或 `F` |
| `conversion_unit` | `fraction` | `fraction` 或 `percent` |
| `cv_folds` | `4` | 小样本时自动下调 |
| `bootstrap_samples` | `36` | 自动限制在 12–200 |
| `random_seed` | `2026` | 控制稳定性分析的可重复性 |
| `lambda` | `10` | 科学约束在初始排序中的权重 |
| `solver` | `L-BFGS-B` | 记录于审计信息的求解器标识 |
| `max_iter` | `5000` | 最大迭代配置 |
| `symbolic_max_depth` | `2` | 符号表达式搜索深度 |
| `symbolic_basis_limit` | `16` | 符号基函数数量上限 |
| `symbolic_max_terms` | `3` | 单个符号公式的项数上限 |
| `experiment_constraints` | — | 温度、安全、预算和成本权重约束 |

### 关键响应对象

| 字段 | 说明 |
| --- | --- |
| `summary` | 样本量、区间、异常数、置信度和拒答状态摘要 |
| `recommended_model` | 当前证据下排名最高的候选模型 |
| `physics_constraints` | 科学约束、可行域与模型违规详情 |
| `evidence_gates` | 科学、统计和稳定性三道门控 |
| `hypothesis_ranking` | 候选机制的证据排序 |
| `anomaly_attribution` | 异常原因后验与建议复核动作 |
| `open_set_decision` | `H_other` 概率、后验熵和拒答判断 |
| `experiment_design` | 满足约束的下一实验候选 |
| `data_contract` | 标准单位、原始值与追溯约定 |
| `audit` | 数据哈希、引擎版本、随机种子与决策链 |

### 报告请求示例

```json
{
  "dataset": {
    "data": [
      [40, 0.16, "B01"],
      [60, 0.25, "B01"],
      [80, 0.36, "B02"],
      [100, 0.47, "B02"]
    ]
  },
  "title": "催化反应小样本分析报告",
  "format": "docx",
  "conversationId": "optional-conversation-id"
}
```

`format` 支持 `docx` 和 `markdown`。也可以直接传入已有的 `result`，避免重复分析。

## 生产部署

### 部署模式矩阵

| 模式 | 启动入口 | 数据库 | DeepSeek | 适用场景 |
| --- | --- | --- | --- | --- |
| 本地演示 | `python main.py` | 默认内嵌 PostgreSQL（账号持久保存） | 可选，本地规则可兜底 | 开发、演示、离线验证 |
| Windows 桌面版 | `SCIG.exe`（内置 Uvicorn） | 本地 SQLite（`%APPDATA%\SCIG\ZhigouEngine\scig.sqlite3`） | 可选，本地规则可兜底 | 单机离线使用、交付演示 |
| 自托管 ASGI | `uvicorn backend.server:app` | 外部 PostgreSQL 或临时会话/临时账户 | 生产默认必需 | 内网服务、容器平台 |
| Vercel | `backend.server:app` | 外部 PostgreSQL 或临时会话/临时账户 | 生产默认必需 | Serverless Web 部署 |

### 环境变量

生产配置模板见 [`.env.production.example`](.env.production.example)。密钥和数据库连接只能放在服务端环境变量或部署平台密钥管理中，禁止写入前端和仓库。

| 变量 | 生产要求 | 默认值 | 说明 |
| --- | :---: | --- | --- |
| `ZHIGOU_ENV` | 是 | 本地为 `development` | 生产使用 `production` |
| `ZHIGOU_HOST` | 否 | `127.0.0.1` | 本地 HTTP 监听地址 |
| `ZHIGOU_PORT` | 否 | `8000` | 本地 HTTP 监听端口 |
| `ZHIGOU_DATABASE_URL` | 持久化时必需 | 空 | PostgreSQL DSN，建议启用 SSL；账号、会话、对话与审计记录共用；留空时使用临时会话与临时账户 |
| `ZHIGOU_REQUIRE_EXTERNAL_DB` | 否 | `false` | 设为 `true` 时，数据库不可用将阻止服务启动 |
| `ZHIGOU_ALLOW_EMBEDDED_DB` | 是 | 生产为 `false` | 是否允许内嵌 PostgreSQL |
| `DEEPSEEK_API_KEY` | 条件必需 | 空 | DeepSeek 服务端密钥 |
| `DEEPSEEK_BASE_URL` | 否 | `https://api.deepseek.com` | DeepSeek API 地址 |
| `DEEPSEEK_MODEL` | 否 | `deepseek-v4-pro` | 模型名称 |
| `DEEPSEEK_TIMEOUT` | 否 | `45` | 请求超时秒数；`/api/interpret` 单次上限 18 秒，前端 22 秒后回退 |
| `DEEPSEEK_MAX_TOKENS` | 否 | `1200` | 限制在 256–8192 |
| `DEEPSEEK_TEMPERATURE` | 否 | `0.35` | 限制在 0–2 |
| `ZHIGOU_REQUIRE_DEEPSEEK` | 是 | 生产为 `true` | 是否在生产环境强制要求大模型 |
| `ZHIGOU_SESSION_DAYS` | 否 | `30` | 登录会话有效天数，限制在 1–365 |
| `ZHIGOU_COOKIE_SECURE` | 否 | 生产/HTTPS 为 `true` | 是否给会话 Cookie 加 `Secure`；仅在本机以 HTTP 调试 FastAPI 时可显式设为 `false` |
| `ZHIGOU_TRUST_PROXY` | 否 | Vercel 为 `true`，自托管为 `false` | 是否采用 `X-Forwarded-For` 作为客户端 IP；启用前确保反向代理覆盖该头，否则客户端可伪造限流 IP |
| `ZHIGOU_ADMIN_USERNAME` | 否 | `admin` | 预置管理员登录名；3–32 位小写字母/数字/._-，会转为小写 |
| `ZHIGOU_ADMIN_PASSWORD` | 强烈建议覆盖 | 内置初始密码 | 管理员初始/轮换密码；非空时启动时计算 scrypt 摘要，并更新已存在管理员的摘要；留空时沿用内置初始密码 |
| `ZHIGOU_ADMIN_EMAIL` | 否 | `admin@scig.local` | 管理员内部邮箱（可用于邮箱方式登录与账户展示） |
| `ZHIGOU_ADMIN_NAME` | 否 | `管理员` | 管理员显示名 |

数据库连接的解析顺序为：`ZHIGOU_DATABASE_URL` → `POSTGRES_URL_NON_POOLING` → `POSTGRES_URL` → `DATABASE_URL` → `NEON_DATABASE_URL` → `SUPABASE_DATABASE_URL` → `PGDATABASE_URL`（仅接受 `postgres://` / `postgresql://`）。因此接入 Vercel Postgres、Neon 或 Supabase 的常见托管注入方式时，无需重复改写连接变量；仍建议在部署平台确认实际来源。启动或首次请求时会自动创建 `users`、`user_sessions`、`auth_events` 及索引；现有对话/审计表保持不变。

布尔变量与 Cookie 设置中的空字符串视为“未设置”并回退默认值，例如空白的 `ZHIGOU_COOKIE_SECURE` 不会在生产环境关闭 `Secure`。自托管在反向代理后且需要按真实客户端 IP 限流时，设置 `ZHIGOU_TRUST_PROXY=true`；直连公网时保持 `false`，避免客户端直接伪造 `X-Forwarded-For`。

> [!CAUTION]
> Serverless 平台上的文件系统不持久。未配置 PostgreSQL 时，账号、会话、对话和报告都只活在当前函数实例中；界面上的“临时模式”提示不是装饰，线上正式使用账户功能前必须先连接数据库。`ZHIGOU_REQUIRE_EXTERNAL_DB=true` 可让缺失数据库直接阻止启动，适合严格生产环境。

PowerShell 启动示例：

```powershell
$env:ZHIGOU_ENV="production"
$env:ZHIGOU_HOST="0.0.0.0"
$env:ZHIGOU_PORT="8000"
$env:ZHIGOU_DATABASE_URL="postgresql://user:password@host:5432/zhigou?sslmode=require"
$env:ZHIGOU_REQUIRE_EXTERNAL_DB="true" # 需要持久化时启用严格模式
$env:ZHIGOU_ALLOW_EMBEDDED_DB="false"
$env:DEEPSEEK_API_KEY="your-secret"
python main.py
```

### 上线检查清单

- [ ] 使用受支持的 Python 版本并锁定部署依赖；
- [ ] PostgreSQL 使用独立账号、最小权限、TLS 和备份策略；
- [ ] 所有密钥由密钥管理服务注入，仓库和前端中无明文；
- [ ] 需要持久保存账号、审计与历史时配置 PostgreSQL（`ZHIGOU_DATABASE_URL` 或平台注入的 Postgres 变量），并设置 `ZHIGOU_REQUIRE_EXTERNAL_DB=true`；
- [ ] 公开部署前设置 `ZHIGOU_ADMIN_PASSWORD` 覆盖弱初始密码，并在不需要时限制管理员入口；
- [ ] 运行完整自动化测试并保存测试记录；
- [ ] 使用真实领域数据完成模型校准、误差评估和专家验收；
- [ ] 在反向代理或平台层配置 TLS、角色授权、全站级速率限制和请求体限制（应用内已提供登录失败限流）；
- [ ] 为数据库、API 错误率、延迟和容量建立监控与告警；
- [ ] 制定数据保留、脱敏、删除和灾难恢复策略；
- [ ] 高风险实验建议必须经过人工审批，不得直接驱动设备。

## 质量保证

### 测试策略

| 层级 | 当前覆盖 |
| --- | --- |
| 单元测试 | 单位转换、公式安全、符号重拟合、开放集与审计 |
| 决策链测试 | 三道门控、异常归因、主动实验设计、可重复性 |
| 案例库测试 | 33 组案例契约、分类计数、温区/安全约束、新案例证据状态、模型家族多样性、来源字段与不确定度 |
| 目录与查询测试 | `scenario_catalog()`、`validate_scenarios()`、`get_scenario()` 与未知 ID |
| 账户与安全测试 | scrypt 加盐摘要、密码强度、邮箱/用户名与称呼校验、预置管理员登录、管理员密码覆盖、角色返回、会话令牌哈希、Cookie 属性、注册自动登录、重复邮箱、错误凭据、登录失败并发原子限流与成功重置、过期会话、退出失效与审计事件 |
| 桌面持久化测试 | SQLite 账户/会话/管理员跨实例持久化、对话/分析/报告记录读写、并发登录限流原子占位、桌面运行时组合与离线（无 DeepSeek）模式 |
| 问答测试 | 拒答、开放集、下一步实验、公式与物理约束问题的证据约束回答 |
| 研究解读测试 | 本地兜底、摘要最小化、DeepSeek JSON 解析、缓存命中与调用失败降级 |
| 接口冒烟测试 | 本地 HTTP 的 Health、Bootstrap、Analyze、Interpret、`/api/auth/*`、`/api/scenarios` 与 `/api/scenarios/{id}`（含 404）；FastAPI 能力一致性与 DOCX 响应 |
| 界面契约测试 | 封面与主题控件、登录/注册表单、账户卡与账户弹窗、四套主题 CSS、`prefers-reduced-motion`、无图标雪碧图、透明 WebP 徽章与 MIME 类型、左侧编号目录与 `aria-current` 契约 |
| 界面减法回归 | 已删除的刊号、英文副题、能力清单、徽章提示、图注、章节/块副标题、数据指纹、工作区占位卡与页脚版本提示小字不再出现在 DOM |
| 文档生成测试 | Markdown 章节与 DOCX 二进制生成 |

每次变更至少执行：

```shell
python -m unittest discover -s tests -v
```

### 可重复性与审计

- 输入数据在标准化后生成摘要哈希；
- 原始值、单位、来源与标准化结果同时保留；
- Bootstrap 随机种子写入分析配置和审计信息；
- 候选模型、门控状态、拒答原因和实验建议保留完整决策链；
- 报告生成动作可记录到 PostgreSQL。

当前尚未内置分布式追踪、指标采集或集中日志后端。生产部署应在平台层补充 OpenTelemetry/指标、结构化日志、告警与审计归档。

## 安全与责任边界

### 已实现的安全原则

1. 原始实验值只读保留，异常仅标记，不自动删除；
2. 公式求值采用受限语法树，不允许任意 Python 执行；
3. 所有归一化、模型版本、随机种子和判断链进入审计信息；
4. 高不确定性、模型冲突或候选库不足时允许拒答；
5. 生产模式禁止默认使用内嵌数据库；
6. DeepSeek 密钥仅由后端环境变量读取；
7. 静态文件访问进行路径边界检查。
8. 大模型解读只接收紧凑分析摘要，不接收原始数据行；输出只作为带来源标记的表达层，不参与数值计算、排序、门控、拒答或实验选点。
9. 用户密码仅保存带随机盐的 scrypt 摘要；注册、登录、会话接口均不返回密码摘要或会话令牌。
10. 会话令牌为随机值，数据库只保存其 SHA-256 哈希；Cookie 设置 `HttpOnly`、`SameSite=Lax`，HTTPS/生产环境附带 `Secure`，退出时服务端撤销会话。
11. 登录错误统一返回“账号或密码不正确。”；未知标识仍执行等效 scrypt 校验。同一“登录标识 + IP”在 10 分钟内累计 5 次失败后返回 429，成功登录重置失败计数；认证事件写入 `auth_events`。
12. 未连接数据库时，API 与界面都会明确标记“临时模式”，不把内存账户伪装成持久数据。
13. 登录、注册与退出只接受 JSON 请求，跨站简单表单无法触发；登录限流使用事务级锁原子占位。仅 Vercel 或显式配置 `ZHIGOU_TRUST_PROXY=true` 时才信任 `X-Forwarded-For`。
14. 管理员初始密码以 scrypt 摘要形式预置，可通过 `ZHIGOU_ADMIN_PASSWORD` 在启动时轮换；管理员角色当前不授予额外后台接口，但仍应在公开部署前覆盖弱初始密码。
15. 桌面版只监听 `127.0.0.1` 的随机端口；WebEngine 主窗口把导航限制在本地工作台，外部 `http/https` 链接交给系统默认浏览器，不创建新窗口。
16. 桌面版的 SQLite 数据库与 WebEngine 配置文件仅保存在当前用户的数据目录；发布页提供 `SHA256SUMS.txt` 供校验安装包与便携包。

### 使用方必须补充的控制

- 角色权限、多租户与工作台接口的强制鉴权、全站级速率限制和账户生命周期管理（当前认证覆盖账户本身，工作台保留访客访问）；
- 敏感科研数据分级、脱敏、传输加密与访问审计；
- 数据库备份、密钥轮换、依赖漏洞扫描与事件响应；
- 领域基准集、模型漂移监控和定期再校准；
- 实验安全审查、人工审批和设备侧硬联锁。

## 已知限制与演进方向

- 内置 33 组演示场景（3 组核心 + 30 组领域数据）均为合成示例数据，用于展示证据链和交互流程，不代表真实实验结论；
- 研究解读和助手回答在启用 DeepSeek 后可能存在措辞波动，应视为表达辅助而非科学证据；页面会标注来源并保留本地规则解读；
- 异常原因后验和 `H_other` 当前是可解释的启发式概率，不能视为经领域校准的真实因果概率；
- 主动实验设计目前以单一主变量“温度”为核心，多变量、离散工艺条件和批量选点仍需扩展；
- 约束 DSL 已有内部规则结构，但尚未提供完整用户语法、版本化规则仓库和迁移机制；
- 知识图谱当前用于结果组织，尚未接入经过审校的文献证据库和引用系统；
- 账户系统当前覆盖邮箱注册、邮箱/用户名登录、预置管理员、会话与登录审计；尚未提供邮箱验证、密码找回、多因素认证、第三方登录、账户注销接口与细粒度角色权限，管理员目前没有独立管理后台，工作台分析流程本身不按账户隔离；注册接口尚未单独设置 IP 级配额，重复邮箱会明确返回 `409`，生产使用应叠加边缘限流与验证码/验证邮件；
- 管理员初始密码 `092421` 是按要求预置的弱密码且已在文档中公开，仅适合内部演示；正式上线前必须用 `ZHIGOU_ADMIN_PASSWORD` 覆盖（启动时自动更新摘要），并限制访问入口；
- 桌面版目前仅提供 Windows x64 构建，未进行商业代码签名，也尚未内置自动更新、单实例锁、系统托盘或 macOS/Linux 构建；DeepSeek 仍通过系统环境变量配置，桌面内暂无设置页；
- 桌面版本地 SQLite 数据库与 WebEngine 配置未加密，设备多人共用时应依赖 Windows 账户隔离并保护 `%APPDATA%\SCIG\ZhigouEngine\` 数据目录；
- 尚未内置多租户、任务队列、分布式追踪、全站级限流和模型插件注册；现有登录限流按“登录标识 + IP”计数，不能替代边缘/WAF 限流；
- `auth_events` 当前不自动归档或清理（过期会话在登录/注册时清理），生产部署应补充事件表保留策略、归档任务和监控；
- 当前自动化测试聚焦功能正确性，仍需增加负载、并发、故障注入、数据库迁移和端到端浏览器测试；
- 在任何真实设备或高风险实验环境中使用前，必须完成领域专家验收与独立安全评估。

## 常见问题

<details>
<summary><strong>为什么启动 FastAPI 后分析接口提示数据库未配置？</strong></summary>

`backend.server:app` 默认按生产入口运行。未配置 `ZHIGOU_DATABASE_URL` 或受支持的 Postgres 托管变量时，会降级为临时会话与临时账户模式；若设置了 `ZHIGOU_REQUIRE_EXTERNAL_DB=true`，则缺少数据库会直接阻止启动。仅做本地体验时，请使用 `python main.py` 启动内嵌数据库模式。
</details>

<details>
<summary><strong>桌面版需要安装 Python 或 PostgreSQL 吗？数据存在哪里？</strong></summary>

不需要。Windows 桌面版已内置 Python 运行时、FastAPI 本地服务、证据分析引擎与前端界面，双击安装包或解压便携包即可使用。账户、会话、对话、分析记录与报告保存在本机 `%APPDATA%\SCIG\ZhigouEngine\scig.sqlite3`；备份该目录即可保留数据，删除后管理员会在下次启动时重新预置。只有从源码自行构建桌面版或运行网页版时才需要安装 Python 与构建依赖。
</details>

<details>
<summary><strong>桌面版启动时提示“未知发布者”或被杀毒软件拦截怎么办？</strong></summary>

当前安装包与可执行文件未进行商业代码签名，Windows SmartScreen 可能因此提示“未知发布者”。请从 [GitHub Releases](https://github.com/Rose-ZG/SCIG_V2.0/releases) 下载，并用 `SHA256SUMS.txt` 核对文件哈希后再决定是否运行；企业环境可将应用加入内部白名单或自行签名分发。
</details>

<details>
<summary><strong>桌面版如何更换管理员密码？</strong></summary>

启动前在系统环境变量中设置 `ZHIGOU_ADMIN_PASSWORD` 为强密码，再启动桌面程序。程序启动时会为已存在的管理员计算新的 scrypt 摘要并更新密码；不设置时继续使用内置初始密码 `092421`。该方式同样适用于网页版部署。
</details>

<details>
<summary><strong>注册的账号保存在哪里，线上重启会丢吗？</strong></summary>

账号写入应用连接的 PostgreSQL：`users` 保存用户名、角色、账户与密码摘要，`user_sessions` 保存会话哈希与过期时间，`auth_events` 保存登录尝试、注册、登录成功/失败、管理员预置、限流与退出事件。本地 `python main.py` 默认使用持久化的内嵌 PostgreSQL；线上 Serverless 必须接入外部 PostgreSQL 才能真正保存账号与登录会话。未连接数据库时，认证接口会返回 `persistent=false`，登录面板与账户弹窗显示“临时模式”；刷新、实例回收或请求落到其他实例后普通账户可能失效。预置管理员会在每次实例初始化时补齐，因此 `admin` 可重新登录，但其会话仍可能随实例切换而失效。可访问 `/api/health` 查看 `auth_persistence`、`database_source` 与 `database_env`。
</details>

<details>
<summary><strong>预置管理员账号是什么，怎么修改密码？</strong></summary>

默认管理员登录名为 `admin`、初始密码为 `092421`，显示名“管理员”，角色为 `admin`。登录时在“邮箱 / 管理员账号”输入 `admin` 即可（也支持内部邮箱 `admin@scig.local` 或大写形式）。在部署环境中设置 `ZHIGOU_ADMIN_PASSWORD` 后重新启动，应用会为已存在的管理员滚动更新密码摘要；还可通过 `ZHIGOU_ADMIN_USERNAME`、`ZHIGOU_ADMIN_EMAIL`、`ZHIGOU_ADMIN_NAME` 覆盖其余资料。公开部署前请改用强密码。
</details>

<details>
<summary><strong>登录面板和访客模式是什么关系？</strong></summary>

登录是可选的。封面右上角、进入工作台时的登录面板、侧栏账户卡都可以登录或注册；面板底部与封面“浏览 33 组实验数据”仍提供访客路径。账户用于保存研究身份与登录状态，目前不会限制分析、报告或助手功能，也不会把最近分析上传到服务器。
</details>

<details>
<summary><strong>为什么请求返回的是演示数据结果？</strong></summary>

请确认请求体使用顶层 `dataset` 字段，并把 `data` 与 `config` 放在其中。省略 `dataset` 时，服务会主动使用内置演示数据。
</details>

<details>
<summary><strong>DeepSeek 不可用时还能分析吗？</strong></summary>

核心科学判断不依赖 DeepSeek。本地模式会使用规则代理；生产模式默认要求配置 DeepSeek，可通过显式设置 `ZHIGOU_REQUIRE_DEEPSEEK=false` 允许本地兜底，但应评估服务体验和合规要求。
</details>

<details>
<summary><strong>系统会自动删除异常值吗？</strong></summary>

不会。异常点保留在原始数据与分析结果中，系统只提供严重度、可能原因和复核建议。
</details>

## 参与开发

提交改动前建议遵循以下流程：

1. 基于最新代码创建独立分支；
2. 保持分析逻辑可重复，并为新增行为补充测试；
3. 不提交数据库、密钥、虚拟环境、生成报告或个人实验数据；
4. 运行完整测试并检查文档、配置和接口示例是否同步；
5. 在提交说明中写明变更目的、风险和验证结果。

版本号遵循语义化版本思路：破坏性接口变更提升主版本，兼容性功能提升次版本，兼容性修复提升补丁版本。

## 许可证

当前仓库未包含独立的 `LICENSE` 文件。使用、分发或二次开发前，请先取得仓库所有者的明确授权。

---

<div align="center">
  <strong>让模型给出答案之前，先让证据经得起追问。</strong>
</div>
