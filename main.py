import sqlite3
from flask import Flask, url_for, render_template, request, redirect, session, flash, g
from flask_bootstrap import Bootstrap
from blueprints import admin_bp, user_bp
from blueprints.database import conn_db, query_db, close_db, get_db

# 初始化
app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev'
app.config['DATABASE'] = 'SIMS.db' 
bootstrap = Bootstrap(app)

# 注册蓝图
app.register_blueprint(admin_bp)
app.register_blueprint(user_bp)

# 注册数据库关闭函数
app.teardown_appcontext(close_db)

@app.before_request
def before_request():
    """在每次请求开始前执行的操作"""
    g.db = conn_db()

@app.teardown_request
def teardown_request(exception):
    """请求结束时执行数据库连接关闭操作"""
    if hasattr(g, 'db'):
        g.db.close()

@app.route('/')
def index():
    """网站首页"""
    try:
        search = request.args.get('search', '')
        
        if search:
            sql = """
                SELECT * FROM goods 
                WHERE good_name LIKE ? OR type LIKE ? OR description LIKE ?
            """
            param = f'%{search}%'
            goods = query_db(sql, [param, param, param])
        else:
            sql = "SELECT * FROM goods"
            goods = query_db(sql)
            
        print(f"查询到 {len(goods)} 个商品")
        if goods:
            print(f"第一个商品信息: {goods[0]}")
            
        if 'user_id' in session:
            return redirect(url_for('user.index'))
            
        return render_template('index.html', goods=goods)
        
    except Exception as e:
        print(f"Error fetching goods: {e}")
        return render_template('index.html', goods=[], error="获取商品数据时出错")

@app.route('/logout')
def logout():
    """退出登录"""
    session.clear()
    flash('您已成功退出登录')
    return redirect(url_for('index'))

# 删除商品
def delete_good(good_id):
    try:
        db = get_db()
        db.execute("DELETE FROM goods WHERE id = ?", [good_id])
        db.commit()
        return True
    except Exception as e:
        print(f"删除商品失败: {e}")
        return False

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
