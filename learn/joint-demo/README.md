# joint-demo：关节监控台（学习用例子）

和 nexs 看板**用同样的知识点、做不同的东西**。每个阶段一个 tag（`s0`、`s1` …，打在整个 weblearning 仓库上）。

- 怎么用：读懂、拆开、随便改；然后把学到的写法组合起来，在 `learn/nexboard` 里写看板的后端（题目在 `NoteRepo/Plan/Web学习/`）。
- 看板的答案在 `learn/nexboard-ref`，自己做完或卡住超过 30 分钟再看。
- 看两个阶段之间改了什么：`git diff s1 s2 -- learn/joint-demo`。

## 目录

```
backend/
  main.py          接口：Pydantic 模型 + 路径（FastAPI）
  arm.py           拿数据：读 /proc、模拟关节、事件列表（和 FastAPI 无关）
  requirements.txt
frontend/          AI 写的页面，由 FastAPI 托管
```

## 运行（S2 起）

```bash
cd learn/joint-demo
python3 -m venv .venv                       # 第一次：建虚拟环境
.venv/bin/pip install -r backend/requirements.txt
cd backend
../.venv/bin/uvicorn main:app --reload --port 8001
```

- 页面：http://localhost:8001
- 接口文档：http://localhost:8001/docs
- 命令行：`curl -s localhost:8001/api/v1/joints/3`
