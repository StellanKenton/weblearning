# Web 工作区

学 Web 后端和做 Web 项目的地方。**前端交给 AI，用户只学后端和部署**（2026-12-06 定：用户主业是嵌入式和 Linux 开发）。学习进度见 `PROGRESS.md`。Obsidian 笔记库 `/config/Desktop/Resp/NoteRepo/` 里**学习计划和知识笔记分开放**：计划和每阶段题目在 `Plan/Web学习/`（学完用户会删），知识笔记在 `Web/`（长期留）。

## 目录约定

| 目录 | 放什么 |
|---|---|
| `learn/joint-demo/` | 例子「关节监控台」：和看板同一阶段的后端知识点、不同的东西。Claude 写 |
| `learn/nexboard-ref/` | 学习项目「nexs 看板」的答案，Claude 写。用户做完或卡住才看 |
| `learn/nexboard/` | 用户自己做的看板：后端用户写（组合例子里的写法做出题目），`frontend/` 从答案复制。除非用户要求，Claude 不改这里的后端代码，只读、只答疑；用户要求时可以改前端 |
| `projects/` | 以后的正式 Web 项目，每个一个独立 git 仓库 |
| `sandbox/` | 临时试验，可随时删 |

- 工作区根目录是一个 git 仓库 `weblearning`（GitHub `StellanKenton/weblearning`，**公开**），管 `learn/` 下三个目录和本文件、`PROGRESS.md`。`projects/`（各自独立仓库）和 `sandbox/` 在 `.gitignore` 里。
- tag：`sN` = 第 N 阶段的例子 + 答案（Claude 打，例子和答案都写完后打在同一个提交上，然后 push）；`my-sN` = 用户自己做完第 N 阶段的看板（用户打）。
- 部署文件（Caddyfile、systemd unit、deploy 脚本）：看板的放 `learn/nexboard-ref/deploy/`（用户的放 `learn/nexboard/deploy/`）；正式项目放各自仓库。
- 密钥只放 `.env`，并写进 `.gitignore`，不提交。

## 技术栈（已定，不再重新比较）

- 前端（AI 写，用户不学）：先用原生 HTML/JS（不用构建，FastAPI 托管）；S5 起换 TypeScript + React + Vite + Tailwind；PWA 用 vite-plugin-pwa。
- 后端：Python FastAPI + SQLite（以后需要再换 PostgreSQL）；接口 JSON over HTTPS，统一 `/api/v1`；业务逻辑放后端，以后 Qt 客户端可以只做界面。
- 部署：VPS `nexs` 上 Caddy（自动 HTTPS）反向代理到 FastAPI；前端在本地构建，只上传静态文件。

## 学习方式

1. 每个阶段 Claude 给三样东西（例子和答案提交后打 tag `sN`）：
   - **例子**（`joint-demo`）：用到本阶段全部新概念，但内容、布局和看板不同；
   - **答案**（`nexboard-ref`）：看板这一阶段的完整代码，包括现成的前端；
   - **知识笔记** `NoteRepo/Web/<主题>.md`：按主题命名（如《本地服务器与HTTP调试》），不按阶段；概念用例子的代码讲；**不写**阶段号、题目、验收清单、进度、tag 流程，学习计划删掉后也能单独看懂。新知识优先补进已有的同主题笔记。
   - **题目** `NoteRepo/Plan/Web学习/Web-SN-题目.md`：看板的**接口约定**（路径、方法、参数、返回字段，像寄存器表）、要求、截图、2～4 个「要自己组合的地方」（例子里没有现成写法，只给提示、不给代码）和验收清单；对答案放最后；开头链到对应的知识笔记。总计划 `Plan/Web学习/Web学习计划.md`。截图放 `NoteRepo/Picture/`。
   - 笔记只讲后端、部署和 Linux；前端只讲怎么用 Network 面板和 `/docs` 排查，不讲 JS/React；不讲 git（用户已经会）。
   - 部署这类换题材意义不大的阶段，例子可以是同一套步骤配一个小服务，在笔记里说明。
2. 用户把答案的 `frontend/` 复制到 `learn/nexboard`，然后组合例子里的写法写后端：新概念自己手写，前端、配置、重复代码交给 AI；做完或卡住 30 分钟再看答案。答疑时先指向例子里的对应写法，不直接给看板代码。
3. 用户说完成后，Claude 核对验收清单，更新 `PROGRESS.md`，再开始下一阶段。用户没说完成，不提前做下一阶段。
4. 周数是上限，验收通过就进下一阶段。

## 讲解和笔记

- 讲解：用嵌入式类比（UART/Modbus、中断、状态机、烧录固件），按层次讲清楚（语言 / 运行环境 / 框架），多用表格和小图；先给最小的版本，用户问了再展开；只给一个推荐，不列一大堆选项。
- 笔记：中文、用词简单；开头先写一节能单独看懂的「概要」（一张图 + N 句话 + 易混点表），后面再写细节。
- 写完或改完笔记后运行 `/config/work/notes-sync/notes-sync.sh` 同步。它删除超过 20% 会中止，不要自己加 `--force`，先问用户。

## 服务器规则

- `nexs`（GCP 新加坡，0.6 GB 内存）是这个看板的部署目标。S3（第一次上线）之前只在本地做；在 nexs 上安装、修改配置、改 GCP 防火墙、改 Cloudflare DNS 之前都要先问用户。
- 不碰 `nexu`（美国 VPS，放笔记同步），注意 nexs 和 nexu 只差一个字母。
- nexs 上不装 Docker、Node、Postgres，也不在上面构建。
