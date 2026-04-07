@echo off
echo 开始执行数据库初始化...
echo.
echo 将执行：scripts/database/init_database.py
echo 该过程会基于 init_db_complete.sql 重建数据库结构并写入初始数据。
echo.
python scripts/database/init_database.py
echo.
echo 数据库初始化流程结束。
pause