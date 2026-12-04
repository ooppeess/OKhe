# OKhe 代码审计（AUDIT.md）

审计日期：2026-12-04。基线：main（已包含 AGENTS.md，提交 280bf5393bb5a9db7869afeaf900204eccaebe5b）。
目标：Windows 单机、内网、完全离线的资金账单分析工具。

## 范围与结论

本轮通过 GitHub 读取根目录、app/、static/js/、主要 Python、JavaScript、HTML、启动脚本及此前读取的 README/architecture。属于静态审计，未启动应用、未运行测试、未解包 ZIP、未检查账单样本内容，未验证 Windows 实机及部署配置。不得视为完整安全认证。以下行号对应审计基线，修改后可能变化。所有事项均未修复。禁止使用真实业务数据验证。

结论：现有仓库是多个演示与实现混合的原型；当前不应处理真实业务数据。优先恢复可启动、可离线、可核查的最小链路，而非继续增加功能。

## P0：阻断启动、正确性、安全或离线要求

| ID | 状态 | 证据（文件:行） | 问题与修复验收 |
|---|---|---|---|
| P0-01 | 静态确认 | app_structure.py:157,211,288–292,455 | 导入的 CleaningService 被同名类覆盖，最后一个构造器递归实例化自身。消除重复定义；干净环境导入应用并访问健康检查成功。 |
| P0-02 | 静态确认 | start_service.py:78–87; app_structure.py:578–607 | 启动器选择 app_structure:app；直接执行时另建未注册业务路由的 application；另一套 app_structure_with_api.py 并存。统一入口及启动方式，验证同一套路由。 |
| P0-03 | 静态确认（仓库树） | app_structure.py:448–476; app_structure_with_api.py:525–554 | 两个后端从 templates 读取页面，仓库根目录没有 templates；页面位于根目录。静态资源与 .html 链接也需统一。验收所有页面及本地资源返回成功。 |
| P0-04 | 静态确认 | upload-manager.js:7–10,238–258,275–365; app_structure.py:480–548; app_structure_with_api.py:556–690 | 前端上传缺少案件参数；期待 success/file_ids，后端返回 status/files；清洗参数 file_ids 与 file_id/filename 不同；分析及进度 URL 不同。确定唯一 API 契约，端到端测试且禁用模拟。 |
| P0-05 | 静态确认 | app_structure.py:345–370; app_structure_with_api.py:485–514; fund-interaction.html:527–539 | 查询返回空列表仍产生固定交互；另一后端和页面随机生成金额及交易。移除正式模式模拟结果；空数据返回零，已知交易与人工计算一致。 |
| P0-06 | 静态确认 | app/bill_cleaners.py:533–540,706,719–726,795–822; app_structure_with_api.py:242–250 | 分直接标为元，默认转换不除100。以整数分或 Decimal 统一处理，合成100分=1元，10000分=100元；覆盖正负金额。 |
| P0-07 | 静态确认 | app_structure_with_api.py:609–630; static/js/upload-manager.js:94–95,178 | 硬编码测试案件及身份字段。由真实案件/文件索引传递元数据，两个独立合成案件互不污染。 |
| P0-08 | 静态确认 | index.html:7–12; case-management.html:7–10; fund-interaction.html:7–12; data-visualization.html:7–11; real-data-analysis.html:7–10; internal-theft-report.html:7–10 | CDN、在线字体与无互联网要求冲突。本地打包依赖及许可证；完全断网无外部请求且功能正常。 |
| P0-09 | 静态确认 | app/bill_cleaners.py:416–456,763–828; app_structure_with_api.py:390,618 | TXT 调用未见定义的 _process_data_types；独立 CleaningService 调用基类校验但自身没有 REQUIRED_COLUMNS；另一后端引用未导入/定义的 CleaningService。修复后各受支持格式通过合成样本测试。 |
| P0-10 | 静态确认风险，未动态验证 | app_structure_with_api.py:412–439; app/case_manager.py:25–59,138–146,176–203 | 路径直接由输入构造、上传可能覆盖同名文件、删除递归目录。统一受控路径及文件索引，拒绝越界，禁止覆盖原始文件，删除需确认及可恢复。 |
| P0-11 | 静态确认 | case-management.html:748–859,990–1000,1237–1240; case-manager.js:5–16; mock-api.js:330–373 | 案件页面依赖示例/随机案件、模拟上传及全局 fetch 拦截。正式页面连接持久化案件服务；重启后仍能读取；演示隔离。 |
| P0-12 | 静态确认 | app/bill_cleaners.py:210–219,538,724,738–750 | 用高频昵称推断姓名；未知借贷类型默认正数；乱码修正在符号计算之后。禁止推断身份作为事实，未知方向进入待复核，先规范方向再计算。 |
| P0-13 | 静态确认配置风险 | start_service.py:81; app_structure.py:604; app_structure_with_api.py:785 | 监听全部网卡，主要路由没有应用级访问控制。单机默认仅本地监听，校验 Host/Origin、限制跨站请求并保护本地数据权限；无需默认增加 JWT。 |
| P0-14 | 静态确认 | start_service.py:26–44,71–75 | 端口被占用时强制终止其他进程，且匹配端口使用子串。不得自动杀死不属于本应用的进程；端口冲突提示或使用受控备用端口。 |

## P1：功能缺陷与可靠性

| ID | 状态 | 证据 | 问题与验收 |
|---|---|---|---|
| P1-01 | 静态确认 | app/bill_cleaners.py:126,766–772 | .xls 使用 openpyxl；CSV 未注册独立清洗入口，与文档支持范围不一致。明确格式矩阵，按格式选引擎并测试。 |
| P1-02 | 静态确认 | app/bill_cleaners.py:55–71,188–206; analyze_real_data.js:79–105 | 无效数据可能被静默丢弃、金额失败填0，缺失字符串可能变为 nan。记录拒绝原因和行号，保证输入/输出数量可对账。 |
| P1-03 | 静态确认 | app_structure.py:407–430,541–548 | 任务字典含 datetime，直接 JSONResponse(task) 存在序列化错误；任务仅内存。使用明确响应模型及任务生命周期，重启恢复或明确失败。 |
| P1-04 | 静态确认 | upload-manager.js:361–389 | 轮询无总超时，异步 setInterval 可重叠，未检查 HTTP 状态。加入有限重试、取消、终态处理及错误显示。 |
| P1-05 | 静态确认 | app/case_manager.py:25–65,104–135 | 已存在案件 ID 可能覆盖元数据，JSON 直接写入无原子替换；更新字段过宽。使用唯一约束、字段白名单及事务/原子写入。 |
| P1-06 | 静态确认 | app/bill_cleaners.py:126,510,574,583,696; analyze_real_data.js:84 | 账单读取未明确保护所有账号标识文本，JS 使用浮点金额。验证前导零、长账号及金额精度，禁止用浮点做权威汇总。 |
| P1-07 | 静态确认 | app_structure_with_api.py:693–713; generate_csv_content | 导出直接接受客户端结果，CSV 手工拼接且临时文件名按秒。由已保存分析结果导出，使用标准 CSV/Excel 库，验证转义、公式注入、并发文件名。 |
| P1-08 | 静态确认 | service_manager.py:46–53; start_service.py:156–172 | 服务管理器传递 --port/--reload，启动器实际固定 port=8000/reload=True。统一 CLI，生产默认关闭 reload，验证传参。 |
| P1-09 | 静态确认 | start_service.py:118–135; 根目录 | requirements.txt 由脚本运行时生成，仓库无固定依赖清单及离线包。依赖锁定、离线安装及干净 Windows 测试。 |
| P1-10 | 静态确认风险 | upload-manager.js:146; case-management.html:797,962; analyze_real_data.js:663 | 使用 innerHTML 生成界面，需核查所有文件名和外部字段的转义。使用安全 DOM API，合成特殊字符测试。 |
| P1-11 | 静态确认 | analyze_real_data.js:20–22,51–86 | 固定从第17行开始、按位置读取账单字段，格式变动易错。使用表头及格式版本识别，拒绝不匹配的结构。 |
| P1-12 | 静态确认 | internal-theft-analyzer.js:7,43–75; internal-theft-report.html:579–600 | 假设人员、固定关键词/阈值及页面内置分析数据。与真实业务流程隔离；仅作为可配置、可复核的提示，不作人员事实或风险定性。 |
| P1-13 | 静态确认 | upload-manager.js; static/js/upload-manager.js | 两个同名 UploadManager 使用不同 API 和数据结构。保留一个明确入口，避免重复事件绑定及行为漂移。 |
| P1-14 | 静态确认 | README.md; architecture.md; 根目录 | 文档描述完整能力、npm 部署和规划目录，但实际树不匹配；未见自动化测试目录、.gitignore。更新实际支持矩阵，补测试与数据排除规则。 |

## 待验证事项（不可宣称已确认）

- 完整账单格式矩阵、各字段映射、PDF 表格和跨页解析、编码、退款/失败/撤销、币种、时间及跨账单去重。
- 原始文件、标准化记录及分析结果的稳定追溯；SQLite/DuckDB/Parquet 是否真正集成，而非仅文档设计。
- 大文件内存峰值、并发、断电恢复、磁盘不足、导出复核、Windows 兼容性及安全权限。
- ZIP 内部代码及历史提交未审查；公开仓库样本、归档、报告是否含真实敏感信息需由授权人员在本地核查，不向外部传输内容。若确认泄露，按单位制度处置；不擅自删除或改写历史。

## 修复顺序与验收闸门

1. 独立分支：统一启动入口、路径、依赖、离线资源、本地监听及安全进程管理。验收：断网启动，页面加载，健康检查通过。
2. 案件持久化和安全文件存储；移除正式模拟模式。验收：两个合成案件隔离，重启可读，原件不覆盖。
3. 统一清洗入口和标准字段；精确金额、方向、错误报告及记录追溯。验收：合成账单逐行与人工结果一致。
4. 真实单账户统计、重复导入和双方账单去重。验收：无交易为零，已知样本精确，不确定记录标记待复核。
5. 多账户交互及可视化、导出。验收：同源数据计算一致，能复核原始记录，导出无伪造结果。
6. 离线安装包、Windows 实机回归及部署审批。未通过不得声称适合真实业务。

每个阶段先写测试或明确复现方式，再改代码，记录测试命令与结果。此次仅新增审计文档，未修复代码、未运行测试。
