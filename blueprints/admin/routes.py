from flask import Blueprint, render_template, request, redirect, url_for, flash, g, session, jsonify
from blueprints.database import get_db, query_db, conn_db
from functools import wraps
import sqlite3
from .. import admin_bp


def is_xhr():
    """检查是否是AJAX请求"""
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'

@admin_bp.before_request
def before_request():
    request.is_xhr = is_xhr()

# 首先定义装饰器
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash('请先登录')
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username != 'admin' or password != '1234':
            flash('用户名或密码错误')
            return render_template('admin_login.html')

        session.clear()
        session['admin_id'] = 1
        session['admin_name'] = username
        return redirect(url_for('admin.index'))

    return render_template('admin_login.html')

@admin_bp.route('/logout')
def logout():
    session.clear()
    flash('已退出登录')
    return render_template('index.html')

@admin_bp.route('/query_all')
@admin_required
def goods():
    try:
        goods = query_db("SELECT * FROM goods ORDER BY bar_code")
        return render_template('admin_queryall.html', goods=goods)
    except Exception as e:
        flash(f'获取商品数据失败：{str(e)}')
        return render_template('admin_queryall.html', goods=[])

@admin_bp.route('/orders')
@admin_required
def orders():
    try:
        orders = query_db('''
            SELECT order_id, use_id, good_id, good_name, 
                   number, price, create_time
            FROM history
            ORDER BY create_time DESC
        ''')
        return render_template('admin_orders.html', orders=orders)
    except Exception as e:
        flash(f'获取订单数据失败：{str(e)}')
        return render_template('admin_orders.html', orders=[])

@admin_bp.route('/add_good', methods=['GET', 'POST'])
@admin_required
def add_good():
    if request.method == 'POST':
        required_fields = ['bar_code', 'good_name', 'price', 'type']
        for field in required_fields:
            if not request.form.get(field):
                flash(f'请输入{field}')
                return render_template('admin_add_good.html')

        try:
            db = get_db()
            db.execute("""
                INSERT INTO goods (bar_code, good_name, price, type, description, stock, img)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, [
                request.form['bar_code'],
                request.form['good_name'],
                request.form['price'],
                request.form['type'],
                request.form.get('description', ''),
                request.form.get('stock', 0),
                request.form.get('img', 'images/default_product.jpg')
            ])
            db.commit()
            flash('商品添加成功！')
            return redirect(url_for('admin.goods'))
        except sqlite3.IntegrityError:
            flash('商品编号或名称已存在')
        except Exception as e:
            flash(f'添加商品失败：{str(e)}')

    return render_template('admin_add_good.html')

@admin_bp.route('/modify_good/<bar_code>', methods=['GET', 'POST'])
@admin_required
def modify_good(bar_code):
    if request.method == 'POST':
        try:
            db = get_db()
            db.execute('''
                UPDATE goods 
                SET good_name=?, price=?, stock=?, type=?, description=?, img=?
                WHERE bar_code=?
            ''', [
                request.form['good_name'],
                float(request.form['price']),
                int(request.form['stock']),
                request.form['type'],
                request.form.get('description', ''),
                request.form.get('img', 'images/default_product.jpg'),
                bar_code
            ])
            db.commit()
            flash('商品修改成功')
            return redirect(url_for('admin.goods'))
        except Exception as e:
            flash(f'商品修改失败：{str(e)}')

    good = query_db('SELECT * FROM goods WHERE bar_code = ?', [bar_code], one=True)
    if not good:
        flash('商品不存在')
        return redirect(url_for('admin.goods'))
    return render_template('admin_modify_good.html', good=good)

@admin_bp.route('/query_good', methods=['GET', 'POST'])
@admin_required
def query_good():
    if request.method == 'POST':
        good_name = request.form['good_name']
        try:
            sql = """
                SELECT * FROM goods 
                WHERE good_name LIKE ? OR type LIKE ? OR description LIKE ?
            """
            param = f'%{good_name}%'
            goods = query_db(sql, [param, param, param])
            
            if not goods:
                flash('未找到相关商品')
            elif len(goods) == 1:
                return redirect(url_for('admin.modify_good', bar_code=goods[0][0]))
            
            return render_template('admin_query_good.html', goods=goods)
        except Exception as e:
            flash(f'查询失败：{str(e)}')

    return render_template('admin_query_good.html')

@admin_bp.route('/users', methods=['GET', 'POST'])
@admin_required
def users():
    try:
        error = None
        users = query_db('''SElECT * From users''', [], False)
        return render_template('admin_users.html', error=error, users=users)
    except Exception as e:
        flash(f'获取用户数据失败：{str(e)}')
        return render_template('admin_users.html', error=error, users=[])

@admin_bp.route('/')
@admin_required
def index():
    try:
        stats = {
            'goods_count': query_db('SELECT COUNT(*) FROM goods', one=True)[0],
            'users_count': query_db('SELECT COUNT(*) FROM users', one=True)[0],
            'orders_count': query_db('SELECT COUNT(DISTINCT order_id) FROM history', one=True)[0],
            'total_sales': query_db('''
                SELECT COALESCE(SUM(number * price), 0)
                FROM history
            ''', one=True)[0]
        }
        return render_template('admin.html', stats=stats)
    except Exception as e:
        flash(f'获取统计数据失败：{str(e)}')
        return render_template('admin.html', stats={
            'goods_count': 0,
            'users_count': 0,
            'orders_count': 0,
            'total_sales': 0.0
        })

@admin_bp.route('/update_stock/<id>', methods=['POST'])
@admin_required
def update_stock(id):
    """更新商品库存"""
    try:
        stock = int(request.form['stock'])
        if stock < 0:
            flash('库存不能为负数')
            return redirect(url_for('admin.goods'))
            
        db = conn_db()
        cur = db.cursor()
        cur.execute('UPDATE goods SET stock = ? WHERE bar_code = ?', [stock, id])
        db.commit()
        flash('库存更新成功')
    except Exception as e:
        flash('库存更新失败：' + str(e))
    
    return redirect(url_for('admin.goods'))

@admin_bp.route('/delete_user/<id>', methods=['GET', 'POST'])
@admin_required
def delete_user(id):
    """删除用户"""
    try:
        db = get_db()
        # 检查用户是否存在
        user = query_db('SELECT * FROM users WHERE user_id = ?', [id], one=True)
        if not user:
            if request.is_xhr:  # AJAX请求
                return jsonify({'success': False, 'message': '用户不存在'})
            flash('用户不存在')
            return redirect(url_for('admin.users'))

        # 执行删除操作
        db.execute('DELETE FROM users WHERE user_id = ?', [id])
        db.commit()

        if request.is_xhr:  # AJAX请求
            return jsonify({'success': True})
        
        flash('用户已成功拉黑')
        return redirect(url_for('admin.users'))

    except Exception as e:
        if request.is_xhr:  # AJAX请求
            return jsonify({'success': False, 'message': f'操作失败：{str(e)}'})
        
        flash(f'操作失败：{str(e)}')
        return redirect(url_for('admin.users'))

@admin_bp.route('/delete_good/<bar_code>')
@admin_required
def delete_good(bar_code):
    try:
        db = get_db()
        db.execute('DELETE FROM goods WHERE bar_code = ?', [bar_code])
        db.commit()
        flash('商品删除成功')
    except Exception as e:
        flash(f'商品删除失败：{str(e)}')
    return redirect(url_for('admin.goods')) 