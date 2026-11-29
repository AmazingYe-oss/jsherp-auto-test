# jshERP 测试练习

这是我在本地 Docker 里搭的 jshERP（开源管伊佳）测试练习，主要练接口自动化、MySQL 落库核对、JMeter 压测和 Fiddler 抓包。

现在有 12 条接口用例、5 条 UI 用例，另外配了 JMeter 压测脚本和 Postman 集合：
- 接口测试：登录鉴权（无 token、错 token、主动登出失效）、商品增删改查、异常输入与多明细事务回滚（直查 MySQL 主表与扩展表确认无残留）、采购入库与删单冲销、销售出库与超卖拦截流程
- UI 测试：Playwright 登录、商品名称/单位必填提示、新增查询与编辑规格
- 压测与工具：JMeter 无 GUI 命令行阶梯并发压测（10/30/50 并发 + `docker stats` 观察资源）、Postman 集合（动态 MD5 + token 提取 + CLI 运行）、Fiddler 请求前断点改包与弱网限速测试

## 核心目录说明

- `tests/test_interface_*.py`：接口自动化用例（登录鉴权、商品增删改查与异常回滚、采购入库与销售出库超卖拦截）
- `tests/test_login.py` / `tests/test_material_validation.py`：Playwright UI 用例
- `conftest.py`：读取 `.env` 配置、登录 fixture、商品自动清理 `material_cleaner` 和 MySQL 连接 `db_conn`
- `perf/material_list.jmx`：JMeter 5.6.3 参数化压测脚本（`${__P(...)}` 传参、`Once Only 控制器` 隔离登录、JSON 提取 token、`$.code == 200` 断言）
- `postman/`：Postman 6 接口集合（v3 YAML 与 v2.1 JSON）及脱敏环境模板
- `material_add_cases.xlsx`：商品新增 20 条测试用例（等价类、边界值、组合、错误推测）
- `BUGS.md`：实测过程中挖出并验证的 5 条缺陷记录（`ERP-001` ~ `ERP-005`）
- `.github/workflows/api-tests.yml`：GitHub Actions 检查（依赖安装、语法编译与用例收集）

*(其余接口字段备忘和用例追溯表见 `API_REFERENCE.md`、`API_TRACEABILITY.md`。)*

## 环境配置与运行

本地先起好 jshERP 服务（默认 `http://127.0.0.1:18090`），Python 3.12+ 环境：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

编辑 `.env` 填好账号密码和本地测试库 `DB_*` 连接信息（密码和 token 不写进代码和文档）。

运行全量接口测试并生成 Allure 结果：

```bash
pytest -v \
  tests/test_interface_login.py \
  tests/test_interface_material.py \
  tests/test_interface_auth.py \
  tests/test_interface_material_negative.py \
  tests/test_interface_purchase_flow.py \
  tests/test_interface_sales_flow.py \
  --alluredir=reports/allure-results --clean-alluredir

allure generate reports/allure-results -o reports/allure-report --clean
allure open reports/allure-report
```

运行 Playwright UI 测试（需要先 `python -m playwright install chromium`）：

```bash
pytest -v tests/test_login.py tests/test_material_validation.py
```

运行 JMeter 无 GUI 压测（参数从 `.env` 注入，不落盘明文密码）：

```bash
set -a; source <(tr -d '\r' < .env); set +a
PASS_MD5=$(printf '%s' "$ERP_PASSWORD" | md5sum | awk '{print $1}')

jmeter -n -t perf/material_list.jmx \
  -Jthreads=50 -Jrampup=5 -Jduration=30 \
  -JloginName="${ERP_USERNAME}" -JpasswordMd5="${PASS_MD5}" \
  -l reports/perf/pure_50.jtl -e -o reports/perf/pure_html_50
```

运行 Postman CLI 集合（加 2 秒请求间隔避开同秒频控）：

```bash
postman collection run ./postman/collections/jshERP-API-Core \
  -e ./postman/environments/jshERP-local.environment.yaml \
  --env-var "baseUrl=${ERP_BASE_URL}" \
  --env-var "loginName=${ERP_USERNAME}" \
  --env-var "password=${ERP_PASSWORD}" \
  --delay-request 2000 --no-report-events
```

## 踩坑与实现细节

1. **同秒频控清会话（`ERP-001`）**：jshERP 后端同一秒内连续写/删会清掉登录 session，导致下一个请求报 500 或跳回登录页，所以写/删操作之间统一加了 `time.sleep(2)`（Postman CLI 用 `--delay-request 2000`）。
2. **MySQL 查不到新写入的数据**：`db_conn` 开着 `autocommit=True`，不然同一个长连接里受默认隔离级别影响，查不到接口刚写进库的新数据。
3. **业务流清理顺序**：单据关联商品、供应商和客户，先删商品会被后端拦截，所以 `finally` 里按「销售出库单 → 采购入库单 → 客户 / 供应商」逆序删，最后由 `material_cleaner` fixture 删商品，保证用例报错也能清干净。
4. **已知限制**：被测 jshERP 跑在本机 Docker 里，GitHub Actions 云端连不到本地端口，所以 CI 只跑语法检查和 `pytest --collect-only`；JMeter 发压端和被测容器也在同一台机器上，压测数据只做本地对比参考，不等同于生产环境容量。
