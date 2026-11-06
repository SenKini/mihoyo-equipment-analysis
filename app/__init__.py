"""词条台账的后端包。

分层：api（请求层） → service（编排） → core（纯函数）/ db（持久化）。
core 与 db 互不依赖，方向由 import-linter 在 check 里强制。
"""
