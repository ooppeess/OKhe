# OKhe V2

Windows 单机、内网、完全离线的资金账单分析工具。

当前状态：开发测试版，已编写网页案件管理、历史财付通 TSV 导入及前100条流水预览。仅限合成数据，未经实机验收。原版本保存在 main，基线提交 47009aa8695bf1ff6f90f80d70b1233ac0059f79。

## 交付目标：Windows x64 免安装版

最终用户不需单独安装 Python。构建人员在获准的 Windows 开发电脑运行 build_portable.bat，获得 dist/OKhe 完整文件夹；当前尚未构建或验收 EXE。详见 PORTABLE.md。以下源码运行说明仅适用于开发人员。

## 源码开发环境（尚未完成 Windows 实机验收）

建议 Python 3.11 或 3.12。由获授权人员在合规环境准备适配目标 Windows/Python/CPU 的依赖 wheel 包，经审批后复制到本机 wheelhouse/。目标电脑不联网，不在线安装依赖。当前 requirements.txt 仅固定直接依赖，完整传递依赖锁定及离线包是后续验收事项。

在项目目录运行（已安装 Python）：

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --no-index --find-links=wheelhouse -r requirements.txt
start.bat
```

打开 http://127.0.0.1:8000 。按 Ctrl+C 停止服务。端口冲突时查看报错，不自动结束其他进程。

## 测试

在测试环境使用同样的离线方式安装 requirements-dev.txt 后：

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

仅使用合成数据。健康检查只代表应用能响应，不代表业务可用或已通过安全验收。

## 文档

- AGENTS.md：开发约束
- AUDIT.md：旧版静态审计基线
- DESIGN.md：V2 当前设计和阶段范围
- CHANGELOG.md：版本变更

app/bill_cleaners.py 和 app/case_manager.py 原样保留，尚未接入运行链路，已知缺陷未修复；无需为阶段零安装其业务依赖。

## 标准流水开发进度

已增加独立的金额转换与历史财付通 TSV 解析模块（仅开发态，尚未接入工作台或数据库）。微信及支付宝暂未验证，不声明支持。测试数据均为人工合成。


开发态 BillStore 已编写财付通 TSV 原件及标准流水原子入库；尚未接入网页，新增集成测试待运行。仅使用合成数据。

## 网页测试流程（待执行验收）
启动后新建合成案件，选择 UTF-8 或 GB18030 的合成 TSV 文件，导入并检查金额，再重启验证持久化。数据位于 data/okhe.sqlite3。不得导入真实业务数据。网页仅预览前100条，不提供完整统计。
