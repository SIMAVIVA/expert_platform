"""
执行数据库迁移：为模板和决策表添加文件字段
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from app import mysql
from app import create_app
from app.config import Config

def execute_migration():
    """执行数据库迁移"""
    app = create_app(Config)
    
    with app.app_context():
        try:
            cur = mysql.connection.cursor()
            
            # 读取SQL文件
            sql_file = os.path.join(os.path.dirname(__file__), '../../migrations/add_template_and_decision_file_fields.sql')
            
            with open(sql_file, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            # 分割SQL语句（按分号分割，但要注意注释）
            statements = []
            current_statement = ''
            for line in sql_content.split('\n'):
                # 跳过注释行
                if line.strip().startswith('--'):
                    continue
                # 跳过空行
                if not line.strip():
                    continue
                
                current_statement += line + '\n'
                # 如果行以分号结尾，说明是一个完整的语句
                if line.strip().endswith(';'):
                    statements.append(current_statement.strip())
                    current_statement = ''
            
            # 执行每个SQL语句
            for i, statement in enumerate(statements, 1):
                if not statement:
                    continue
                
                try:
                    print(f"执行SQL语句 {i}/{len(statements)}: {statement[:50]}...")
                    cur.execute(statement)
                    mysql.connection.commit()
                    print(f"✓ SQL语句 {i} 执行成功")
                except Exception as e:
                    # 检查是否是"字段已存在"的错误
                    error_msg = str(e).lower()
                    if 'duplicate column' in error_msg or 'already exists' in error_msg:
                        print(f"⚠ SQL语句 {i} 跳过（字段已存在）: {str(e)}")
                        mysql.connection.rollback()
                    else:
                        print(f"✗ SQL语句 {i} 执行失败: {str(e)}")
                        mysql.connection.rollback()
                        raise
            
            cur.close()
            print("\n✓ 数据库迁移完成！")
            
        except Exception as e:
            print(f"\n✗ 数据库迁移失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    return True

if __name__ == '__main__':
    print("=" * 60)
    print("执行数据库迁移：添加模板和决策文件字段")
    print("=" * 60)
    print()
    
    success = execute_migration()
    
    if success:
        print("\n迁移成功完成！")
        sys.exit(0)
    else:
        print("\n迁移失败，请检查错误信息。")
        sys.exit(1)
