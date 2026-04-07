"""
Flask应用启动文件
"""
from app import create_app
from app.config import config
import os

# 获取环境变量，默认为development
env = os.environ.get('FLASK_ENV', 'development')

# 创建应用实例
app = create_app(config.get(env, config['default']))

if __name__ == '__main__':
    debug = os.environ.get('FLASK_DEBUG', 'true').lower() in ('1', 'true', 'yes')
    app.run(
        debug=debug,
        host=os.environ.get('FLASK_HOST', '0.0.0.0'),
        port=int(os.environ.get('FLASK_PORT', 5000))
    )
