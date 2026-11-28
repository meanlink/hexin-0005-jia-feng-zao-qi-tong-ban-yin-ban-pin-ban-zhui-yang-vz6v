# 甲缝 · 铜版印版拼版追样

棘墨版画合作社共有 8 人。留样员使用压深表、排针规和手写卡跟踪装版，早晚班按纸盒标签对照。相同铜版在不同纸材上的压痕被散放，同一版常被两人重复留样，污损手压也会混进下一班的版式。甲缝把实测压痕留样变成带密度依据的拼版册，下一班照册取版并复刻装版位置。

| 角色 | 演示账号 | 任务 |
|---|---|---|
| 查阅 | viewer@demo.test | 查原始压痕、辨识结果和已签发交接册 |
| 留样 | operator@demo.test | 登记铜版、留样及聚类，编辑册页和撤换代表压痕 |
| 出册 | admin@demo.test | 可执行留样工作并检查版次，签发交接册 |

密码均为 `Demo2026!`。

## 一天的工作

1. 08:10，以压印机边的 `铜柜2-上_纸盒卡.pdf` 取出 C-14 铜版雨廊，核对 186 × 143 mm。
2. 08:28，早班记录棉纸 A-03 的 220 μm 压深、−0.52 mm 横移和 0.15 mm 排针偏差。
3. 08:40，到密度描线选择 C-14，检查约 220 μm 和 334 μm 两组压痕，选中 A-03 对照纸样和针位。
4. 09:02，在 B-26 浅墨交接册先排除 740 μm 的 NOISE-01，再给 C-14 挑一枚棉纸代表。
5. 09:10，新压一枚 A-06，录入后旧代表显示版次过期。先重聚类，再撤换该条册页。
6. 09:20，出册员检查每块铜版都是当前测量版次后签发。
7. 10:00，下一班打开签发册，根据交接说明和架位复刻排针，一键打印工位版。

## 运行与本地调试

```bash
cp .env.example .env
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

| 服务 | 本地连接 | 技术 |
|---|---|---|
| 前端 | [127.0.0.1:18344](http://127.0.0.1:18344) | 原生 HTML/CSS/JS + Nginx |
| API | [127.0.0.1:19344/docs](http://127.0.0.1:19344/docs) | Python 3.11、FastAPI、JWT |
| 数据库 | 127.0.0.1:17844 | PostgreSQL 16 |
| 模型队列 | Compose 网络内部 | Redis 7 与 Python Worker |

编辑后端后可运行 `docker compose up -d --build backend worker`。前端使用 `docker compose up -d --build frontend`。用 `docker compose logs -f backend worker` 追踪请求或计算，`docker compose down` 停止且保留命名卷。三卷分别存放 PostgreSQL、Redis 和服务共享产物。

`backend/platework/` 负责压痕采集、密度、拼版以及演示种子。实体约束在 `backend/migrations/10_press.sql`。页面、几何视图与册页组件在 `frontend/press/`。域状态 `PaperKind` 和 `BinderState` 见 `backend/platework/models.py`、数据库迁移、`frontend/press/labels.js`；角色和任务状态位于 `backend/infra/roles.py` 和 `frontend/session.js`。

| 环境 | 用途 |
|---|---|
| `FRONTEND_PORT`、`BACKEND_PORT`、`DB_PORT` | 宿主机映射 |
| `COMPOSE_PROJECT_NAME` | 容器名称前缀 |
| `DB_PASSWORD`、`JWT_SECRET` | 本地数据库密码和 JWT 签名 |
| `SEED_DEMO`、`DEMO_PASSWORD` | 自动演示种子与密码 |

## 压痕辨识和入册规则

模型按留样编号排序，以压深 60 μm、横移 0.48 mm、针位 0.36 mm 的公差把三个实测量缩放。scikit-learn OPTICS 构造可达顺序，最小样本数及最小簇为 3、最大无量纲距离为 0.8，使用 xi=0.05 提取密度谷。缺少三枚压痕时返回可修复的拒绝。根可达距离在 JSON 中为 null，离群标签为 −1。相同版次、参数与数据可复现结果。散点图为压深和横移投影，排针偏差保留在点的读数和拟合中。

每次取样使印版测量版次递增。拼版册内一版只收一枚当前非离群压痕，保留所基于的样号和版次。旧代表片可撤下，过期代表片会阻止出册。签发后册页及关联样本历史固定，可打印。页面使用合成留样数据，不处理扫描照片。

压痕记错铜版时，出册员在留样采集页把这一枚整笔改归到另一块版。改归把原版扣掉、目标版补上，两版测量版次同时递增，两版此前算好的分簇当场作废并按各自留样重算；重算后不足三枚的版只留原始读数，不能选样入册。目标版已有同号压痕时整笔退回。提交可带请求编号，网络重试只记一次，也不会碰后来重新算好的分簇。已签发册页按签发时的快照显示样号、读数与分簇，不受改归影响。

许可证见 [LICENSE](LICENSE)。
