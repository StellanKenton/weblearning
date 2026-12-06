# joint-demo：关节监控台（学习用例子）

和 nexs 看板**用同样的知识点、做不同的东西**。每个阶段一个 tag（`s0`、`s1` …，打在整个 weblearning 仓库上）。

- 怎么用：读懂、拆开、随便改；然后把学到的写法组合起来，在 `learn/nexboard` 里做看板（题目在笔记里）。
- 看板的答案在 `learn/nexboard-ref`，自己做完或卡住超过 30 分钟再看。
- 看两个阶段之间改了什么：`git diff s1 s2 -- learn/joint-demo`；看某个阶段的整个仓库：`git checkout s1`，回到最新：`git checkout main`（切换前先提交自己的改动）。
- 运行：`cd frontend && python3 -m http.server 8001`，浏览器打开 http://localhost:8001
