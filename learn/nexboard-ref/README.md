# nexboard-ref

nexs 看板的**答案**（Claude 写）。每个学习阶段一个 tag（打在整个 weblearning 仓库上）：`git checkout s2` 看 S2 的代码，`git checkout main` 回来。

先看例子 `learn/joint-demo` 自己做；做完或卡住超过 30 分钟再来看这里。

- 工作区：/config/Desktop/code/web（进度见 PROGRESS.md）
- 学习计划和题目：`NoteRepo/Plan/Web学习/`；知识笔记：`NoteRepo/Web/`

## 目录

```
backend/
  main.py          接口约定：Pydantic 模型 + 路径
  sysinfo.py       读 /proc 和磁盘（和 FastAPI 无关）
  requirements.txt
frontend/          现成前端（AI 写），复制到 learn/nexboard/frontend 直接用
```

## 运行（S2 起）

```bash
cd learn/nexboard-ref
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd backend
../.venv/bin/uvicorn main:app --reload --port 8000
```

页面 http://localhost:8000，接口文档 http://localhost:8000/docs。
