"""
数据库初始化脚本
用于在空白数据库中执行完整的数据库结构创建
"""
import os
import sys
import pymysql

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from app.config import Config


def split_sql_statements(sql_content):
    """
    将SQL文本安全拆分为语句列表：
    - 先移除整行注释（-- ...）
    - 再按分号分句（忽略字符串内部的分号）
    """
    cleaned_lines = []
    for line in sql_content.splitlines():
        stripped = line.strip()
        # 跳过空行与整行注释
        if not stripped or stripped.startswith('--'):
            continue
        cleaned_lines.append(line)

    cleaned_sql = "\n".join(cleaned_lines)

    statements = []
    current = []
    in_string = False
    string_char = None
    i = 0
    length = len(cleaned_sql)

    while i < length:
        ch = cleaned_sql[i]

        if ch in ("'", '"'):
            prev = cleaned_sql[i - 1] if i > 0 else ''
            if prev != '\\':
                if not in_string:
                    in_string = True
                    string_char = ch
                elif ch == string_char:
                    in_string = False
                    string_char = None
            current.append(ch)
        elif ch == ';' and not in_string:
            stmt = "".join(current).strip()
            if stmt:
                statements.append(stmt)
            current = []
        else:
            current.append(ch)
        i += 1

    tail = "".join(current).strip()
    if tail:
        statements.append(tail)

    return statements

def init_database():
    """初始化数据库"""
    print("=" * 60)
    print("专家决策智能辅助系统 - 数据库初始化")
    print("=" * 60)
    print()
    
    # 数据库配置
    db_config = {
        'host': Config.MYSQL_HOST,
        'user': Config.MYSQL_USER,
        'password': Config.MYSQL_PASSWORD,
        'charset': 'utf8mb4'
    }
    
    try:
        # 连接MySQL（不指定数据库，因为数据库可能不存在）
        print(f"正在连接到MySQL服务器 ({db_config['host']})...")
        connection = pymysql.connect(**db_config, cursorclass=pymysql.cursors.DictCursor)
        print("✓ MySQL连接成功")
        print()
        
        # 读取SQL文件
        script_dir = os.path.dirname(os.path.abspath(__file__))
        sql_file = os.path.join(script_dir, 'init_db_complete.sql')
        
        if not os.path.exists(sql_file):
            print(f"✗ 错误：SQL文件不存在：{sql_file}")
            return False
        
        print(f"正在读取SQL文件：{sql_file}")
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        print("✓ SQL文件读取成功")
        print()
        
        # 执行SQL语句
        print("正在执行SQL语句...")
        print("-" * 60)
        
        with connection.cursor() as cursor:
            # 分割SQL语句（先去除注释，再按分号分割）
            statements = split_sql_statements(sql_content)
            
            # 执行每个SQL语句
            success_count = 0
            skip_count = 0
            error_count = 0
            
            for i, statement in enumerate(statements, 1):
                if not statement or statement.strip().startswith('--'):
                    continue
                
                try:
                    # 显示进度
                    preview = statement[:60].replace('\n', ' ').strip()
                    if len(statement) > 60:
                        preview += '...'
                    print(f"[{i}/{len(statements)}] 执行: {preview}")
                    
                    cursor.execute(statement)
                    success_count += 1
                except Exception as e:
                    error_msg = str(e).lower()
                    # 检查是否是"已存在"的错误（可以忽略）
                    if 'already exists' in error_msg or 'duplicate' in error_msg:
                        print(f"  ⚠ 跳过（已存在）: {str(e)[:100]}")
                        skip_count += 1
                    else:
                        print(f"  ✗ 错误: {str(e)[:200]}")
                        error_count += 1
                        # 对于严重错误，可以选择继续或停止
                        if 'syntax error' in error_msg or 'unknown' in error_msg:
                            print(f"  ⚠ 严重错误，但继续执行...")
        
        # 提交事务
        connection.commit()
        print("-" * 60)
        print()
        print("=" * 60)
        print("数据库初始化完成！")
        print("=" * 60)
        print(f"✓ 成功执行: {success_count} 条语句")
        if skip_count > 0:
            print(f"⚠ 跳过: {skip_count} 条语句（已存在）")
        if error_count > 0:
            print(f"✗ 错误: {error_count} 条语句")
        print()
        print("数据库结构已创建完成，可以开始使用系统了！")
        print()
        print("默认测试账号：")
        print("  管理员: admin / admin123")
        print("  专家1: expert1 / expert123")
        print("  专家2: expert2 / expert123")
        print()
        
        return True
        
    except pymysql.Error as e:
        print(f"✗ MySQL错误: {str(e)}")
        return False
    except Exception as e:
        print(f"✗ 错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        if 'connection' in locals() and connection:
            connection.close()
            print("数据库连接已关闭")

if __name__ == '__main__':
    success = init_database()
    sys.exit(0 if success else 1)
