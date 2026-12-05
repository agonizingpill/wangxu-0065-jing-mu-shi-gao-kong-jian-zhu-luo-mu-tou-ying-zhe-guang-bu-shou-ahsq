# 净幕时 · 高空建筑落幕投影遮光布收卷同签

榆台展映队在撤演后回收遮光布卷。外包标签偶尔串卷，潮卷和干卷并柜会影响下次借出，报表上的直径或长度有时来自另一种织物。系统登记撤场任务、原标签和落垫，按实际卷幅、卷径与干湿分出可合柜簇，现场扫描卷标后出封柜单。所有屋面任务和读数均为模拟记录。

```sh
cp .env.example .env
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
curl http://127.0.0.1:18644/health
docker compose down -v --remove-orphans
```

网关 18644、FastAPI 19644、PostgreSQL 18144，契约 `/openapi.json`。Python 3.11、FastAPI、scikit-learn、PostgreSQL、Redis 和 Nginx。SQL 队列派工，Redis 持有健康心跳。可在 `backend` 安装 requirements，配置 `DATABASE_URL`、`REDIS_URL`、`JWT_SECRET`、`PROJECT_ID`，运行 API 与 `python -m core.queue_worker`。示例账户 admin、operator、viewer 口令分别为 admin-wangxu-demo、operator-wangxu-demo、viewer-wangxu-demo，管理员补历史与签封柜，操作员登记工件和实物检查，三角色读取。

1. 16:30 查撤场 `CALL-ELM` 和转运落垫 `PAD-07`。
2. 17:00 查卷 `ROLL-A` 和 `ROLL-B` 对应原标签，登记宽度和重量。
3. 17:10 潮卷聚类外点不能入柜，单独通风并换实测凭号。
4. 17:25 两卷实测与历史卷标准化后落同簇，较粗的第三卷仍另放。
5. 17:35 确认 `CAB-07` 重量和净幅，领柜人与复签人不同。
6. 17:45 扫两张原卷签，复核指定干垫位置，签封 `SEAL-700`。

针对同布材历史用标准化 DBSCAN。至少 18 条样本，两个有效簇，半径 0.47，核心点至少 4 邻居。实际卷只能纳入最近核心样本的簇。当前读数、干燥状态、实物幅重和柜体容量同步核对；旧读数与已有合柜结果不得重用。状态与枚举见迁移 010/020/030 和 `domain/fit_policy.py`，许可证见 LICENSE。


## 串签认卷

撤场时外包残签可能串卷。`POST /calls/{strike}/field-rolls` 登记现场实物（材质、新幅径读数、残签），`PUT /rolls/{code}/old-readings` 补原卷旧幅径。系统把每个实物与同场原卷按「材质相同 + 新旧幅径在容差内」做一对一配对，列出全部可行配法及其可能性；残签只作证据，读不到的旧读数降低该配法权重。只有所有可行配法都指向同一原卷的实物才在 `recognition_bookings` 入账，其余挂起为 `pending`。

`GET /calls/{strike}/inner-tag-recommendation` 给出拆卷建议：列出每个仍有歧义的实物，拆开后可能读到的内签及其概率，并报该实物「最少能认回几卷」和「平均能认回多少米」。排序先比最少认回卷数，再比平均米数；若另一卷两项都不差且至少一项更好，则改荐该卷。

`POST /inner-tags` 登记晚到内签，场地取自实物自身所属撤场任务而非提交路径，按读到的标签固定该实物的归属并重算本场全部配法。`receipt` 为幂等键，同回执重试只返回原记录，不重复入账；同实物同标签用新回执号重试也不重复入账；与既有内签矛盾的回执返回 409。`GET /calls/{strike}/bookings` 只列出入账与挂起结果，`POST /calls/{strike}/recognition/settle` 可幂等重算。
