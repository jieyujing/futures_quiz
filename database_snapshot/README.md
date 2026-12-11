# 题库恢复快照

`quiz.db` 是从 miniFNOS 在线 SQLite 使用 SQLite Backup API 制作的一致性快照，用于 GitHub 版本化恢复，**不是应用运行时的数据库路径**。

快照数据：3,956 道题目、84 道质量隔离记录、0 条 FSRS 学习记录、0 条答题历史。生成日期：2026-12-11。已通过 `PRAGMA integrity_check` 和 `PRAGMA foreign_key_check`。

恢复时应先停止后端写入，并保护当前线上 `backend/data/quiz.db`，再由管理员将经过校验的此快照复制到 miniFNOS 的 `/home/link/apps/futures_quiz/backend/data/quiz.db`。恢复快照会覆盖当前在线学习进度，切勿在已有新进度时自动覆盖。

数据库快照不会自动与在线库同步。请勿将包含个人答题历史或敏感信息的数据库直接提交至公开仓库。
