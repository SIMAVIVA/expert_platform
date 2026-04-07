"""
修复数据库中的密码：将明文密码更新为SHA256加密值
如果数据库已经存在且密码是明文存储，运行此脚本更新密码
"""
import hashlib
import pymysql
from app.config import Config

def encrypt_password(password):
    """SHA256加密密码"""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def fix_passwords():
    """更新数据库中的密码为SHA256加密值"""
    try:
        # 连接数据库
        connection = pymysql.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB,
            port=Config.MYSQL_PORT,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        
        cursor = connection.cursor()
        
        # 更新管理员密码
        admin_encrypted = encrypt_password('admin123')
        cursor.execute(
            "UPDATE users SET password = %s WHERE username = 'admin' AND password = 'admin123'",
            (admin_encrypted,)
        )
        admin_updated = cursor.rowcount
        print(f"✓ 更新管理员密码: {admin_updated} 条记录")
        
        # 更新专家密码
        expert_encrypted = encrypt_password('expert123')
        cursor.execute(
            "UPDATE users SET password = %s WHERE username IN ('expert1', 'expert2') AND password = 'expert123'",
            (expert_encrypted,)
        )
        expert_updated = cursor.rowcount
        print(f"✓ 更新专家密码: {expert_updated} 条记录")
        
        # 提交更改
        connection.commit()
        
        # 验证更新结果
        cursor.execute("SELECT username, role, password FROM users")
        users = cursor.fetchall()
        
        print("\n当前用户密码状态：")
        for user in users:
            pwd = user['password']
            if pwd == admin_encrypted:
                status = "admin123 (已加密)"
            elif pwd == expert_encrypted:
                status = "expert123 (已加密)"
            else:
                status = "其他"
            print(f"  - {user['username']} ({user['role']}): {status}")
        
        cursor.close()
        connection.close()
        
        print("\n✓ 密码更新完成！")
        return True
        
    except Exception as e:
        print(f"✗ 错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("开始修复数据库密码...")
    print("=" * 50)
    fix_passwords()
