from flask import render_template, request, redirect, url_for, flash, g, session
from .. import user_bp
from ..database import query_db, conn_db
from functools import wraps
import json
from datetime import datetime

# 登录装饰器
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('请先登录')
            return redirect(url_for('user.login'))
        return f(*args, **kwargs)
    return decorated_function

@user_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = query_db('SELECT * FROM users WHERE user_name = ?', 
                       (username,), one=True)
        
        if user is None:
            flash('用户名不存在')
        elif user[2] != password:  # 检查密码
            flash('密码错误')
        else:
            session.clear()
            session['user_id'] = user[0]  # 存储用户ID到session
            session['user_name'] = user[1]  # 存储用户名到session，这里也修改为user_name
            return redirect(url_for('user.index'))
            
        flash('登录失败')
    
    return render_template('user_login.html')

@user_bp.route('/logout')
def logout():
    session.clear()
    flash('已退出登录')
    return render_template('index.html')

@user_bp.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        if request.form['username'] == '':
            error = 'You must input your username'
        elif request.form['password'] == '':
            error = 'You must input the password'
        elif request.form['password'] != request.form['password1']:
            error = 'The twice passwords are not the same'
        elif query_db('''select * from users WHERE user_name=?''', [request.form['username']], True) is not None:
            error = 'The username is already taken'
        elif query_db('''select * from users WHERE phone=?''', [request.form['phone']], True) is not None:
            error = 'The phone is already taken'
        else:
            db = conn_db()
            cur = db.cursor()
            # 生成用户ID
            cur.execute("SELECT MAX(user_id) FROM users")
            user_id = cur.fetchone()[0] + 1
            cur.execute("INSERT INTO users (user_id, user_name, passwd, phone, addr, members) VALUES (?,?,?,?,?,?)",
                        [user_id, request.form['username'], request.form['password'], request.form['phone'],
                         request.form['address'], "否"])
            db.commit()
            return redirect(url_for('user.login'))
    return render_template('user_register.html', error=error)

@user_bp.route('/info')
@login_required
def info():
    try:
        # 从数据库获取用户信息
        user = query_db('''
            SELECT user_id, user_name, passwd, phone, addr 
            FROM users 
            WHERE user_id = ?
        ''', (session['user_id'],), one=True)
        
        if user is None:
            flash('未找到用户信息')
            return render_template('user_info.html', user=None)
            
        return render_template('user_info.html', user=user)
        
    except Exception as e:
        flash('获取用户信息失败')
        return render_template('user_info.html', user=None)

@user_bp.route('/modify', methods=['GET', 'POST'])
@login_required
def modify():
    """修改个人信息"""
    error = None
    # 获取用户信息
    # 返回的用户信息元组顺序：
    # user[0]: user_id
    # user[1]: user_name
    # user[2]: passwd
    # user[3]: phone
    # user[4]: addr
    # user[5]: members
    user = query_db('''select * from users WHERE user_id = ?''', [session['user_id']], one=True)
    
    if request.method == 'POST':
        # 验证密码
        if request.form['password'] and request.form['password'] != request.form['password1']:
            error = '两次输入的密码不一致'
        else:
            db = conn_db()
            cur = db.cursor()
            
            # 更新用户信息
            if request.form['password']:
                # 如果提供了新密码，更新密码
                cur.execute('''UPDATE users SET 
                            user_name=?, passwd=?, phone=?, addr=? 
                            WHERE user_id=?''',
                            [request.form['username'] or user[1],
                             request.form['password'],
                             request.form['phone'] or user[3],
                             request.form['address'] or user[4],
                             user[0]])
            else:
                # 如果没有提供新密码，保持原密码不变
                cur.execute('''UPDATE users SET 
                            user_name=?, phone=?, addr=? 
                            WHERE user_id=?''',
                            [request.form['username'] or user[1],
                             request.form['phone'] or user[3],
                             request.form['address'] or user[4],
                             user[0]])
            
            db.commit()
            flash('个人信息修改成功！')
            return redirect(url_for('user.info'))
            
    return render_template('user_modify.html', user=user, error=error)

@user_bp.route('/query', methods=['GET', 'POST'])
@login_required
def query():
    if request.method == 'POST':
        search_term = request.form.get('good_name', '')
    else:
        search_term = request.args.get('search', '')

    if search_term:
        sql = """
            SELECT * FROM goods 
            WHERE good_name LIKE ? OR type LIKE ? OR description LIKE ?
        """
        param = f'%{search_term}%'
        goods = query_db(sql, [param, param, param])
        
        if goods:
            return render_template('user_queryall.html', goods=goods, error=None)
        else:
            error = f'未找到包含"{search_term}"的商品'
            flash(error)
            return redirect(url_for('user.query_all'))
            
    return redirect(url_for('user.query_all'))

@user_bp.route('/query_all')
def query_all():
    try:
        error = None
        sql = '''SELECT bar_code, good_name, price, type, description, stock, img 
                FROM goods'''
        goods = query_db(sql)
        return render_template('user_queryall.html', goods=goods, error=error)
    except Exception as e:
        return render_template('user_queryall.html', error="获取商品数据时出错", goods=[])

@user_bp.route('/order')
@login_required
def order():
    try:
        # 从购物车表获取数据
        sql = """
            SELECT c.id, c.user_id, c.good_id, c.number, c.create_time,
                   g.good_name, g.price, g.type, g.description
            FROM cart c
            INNER JOIN goods g ON c.good_id = g.bar_code 
            WHERE c.user_id = ?
            ORDER BY c.create_time DESC
        """
        cart_items = query_db(sql, [session['user_id']], False)
        
        if cart_items:
            # 将元组转换为字典列表
            cart_items_dict = []
            for item in cart_items:
                cart_items_dict.append({
                    'id': item[0],
                    'user_id': item[1],
                    'good_id': item[2],
                    'number': item[3],
                    'create_time': item[4],
                    'good_name': item[5],
                    'price': float(item[6]),
                    'type': item[7],
                    'description': item[8]
                })
            # 计算总金额
            total_sum = sum(item['price'] * item['number'] for item in cart_items_dict)
        else:
            cart_items_dict = []
            total_sum = 0
        
        return render_template('user_order.html', 
                             cart=cart_items_dict,
                             sum=total_sum)
    except Exception as e:
        return render_template('user_order.html', 
                             cart=[],
                             sum=0,
                             error="获取购物车数据时出错")

@user_bp.route('/orders', methods=['GET', 'POST'])
@login_required
def orders():
    """订单历史"""
    error = None

    try:
        # 获取用户的所有订单
        orders = query_db('''SELECT * FROM history WHERE use_id = ? ORDER BY order_id DESC''', 
                         [session['user_id']], False)
        
        if not orders:
            flash('暂无订单记录')
            return render_template('user_orders.html', 
                                 error=None, 
                                 order_ids=[], 
                                 orders=[], 
                                 sum_list=[])

        # 获取不重复的订单ID并保持降序排序
        order_ids = sorted(list(set(order[0] for order in orders)), reverse=True)

        # 计算每个订单的总金额
        sum_dict = {}  # 使用字典存储每个订单的总金额
        for order in orders:
            order_id = order[0]  # 订单ID是第一个字段
            if order_id not in sum_dict:
                sum_dict[order_id] = 0
            # 计算单个商品的金额并累加到订单总金额
            item_total = float(order[5]) * int(order[4])  # price是第6个字段，number是第5个字段
            sum_dict[order_id] = round(sum_dict[order_id] + item_total, 2)

        # 按照order_ids的顺序生成sum_list
        sum_list = [sum_dict[order_id] for order_id in order_ids]

        return render_template('user_orders.html', 
                             error=error, 
                             order_ids=order_ids, 
                             orders=orders, 
                             sum_list=sum_list)
    except Exception as e:
        flash('获取订单信息时发生错误：' + str(e))
        return render_template('user_orders.html', 
                             error='获取订单信息时发生错误', 
                             order_ids=[], 
                             orders=[], 
                             sum_list=[])

@user_bp.route('/')
@user_bp.route('/index')
@login_required
def index():
    """用户中心首页"""
    # 获取用户信息
    user = query_db('''select * from users WHERE user_id = ?''', [session['user_id']], one=True)
    
    # 修改购物车数量查询
    cart_count = query_db('''SELECT COUNT(*) FROM cart WHERE user_id = ?''', [session['user_id']], one=True)[0]
    
    # 修改订单数量查询
    order_count = query_db('''SELECT COUNT(DISTINCT order_id) FROM history WHERE use_id = ?''', 
                          [session['user_id']], one=True)[0]
    
    return render_template('user.html', 
                         user=user, 
                         cart_count=cart_count,
                         order_count=order_count)

# 添加加入购物车的路由
@user_bp.route('/cart/add/<good_id>')
@login_required
def add_to_cart(good_id):
    try:
        # 检查商品是否存在
        good = query_db('SELECT * FROM goods WHERE bar_code = ?', [good_id], one=True)
        if not good:
            return '商品不存在', 404

        db = conn_db()
        cur = db.cursor()
        
        # 检查购物车是否已有此商品
        cart_item = query_db('SELECT * FROM cart WHERE good_id = ? AND user_id = ?', 
                           [good_id, session['user_id']], one=True)
        
        if cart_item:
            # 更新数量
            cur.execute('UPDATE cart SET number = number + 1 WHERE good_id = ? AND user_id = ?', 
                       [good_id, session['user_id']])
        else:
            # 新增商品到购物车
            cur.execute('''
                INSERT INTO cart (user_id, good_id, number) 
                VALUES (?, ?, 1)
            ''', [session['user_id'], good_id])
        
        db.commit()
        # 如果是AJAX请求，返回成功状态
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return 'success', 200
        
        flash('已添加到购物车')
        
    except Exception as e:
        # 如果是AJAX请求，返回错误状态
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return str(e), 500
        flash(f'添加失败：{str(e)}')
    
    return redirect(url_for('user.query_all'))

# 修改路由装饰器，添加 POST 方法支持
@user_bp.route('/buy/<int:good_id>', methods=['GET', 'POST'])
@login_required
def buy_now(good_id):
    if request.method == 'POST':
        try:
            quantity = int(request.form.get('quantity', 1))
            
            # 检查商品是否存在
            good = query_db('SELECT * FROM goods WHERE bar_code = ?', [good_id], one=True)
            if not good:
                return '商品不存在', 404
            
            # 检查库存是否足够
            if good[5] < quantity:
                return '库存不足', 400
            
            db = conn_db()
            cur = db.cursor()
            
            try:
                # 获取新订单ID
                cur.execute("SELECT MAX(order_id) FROM history")
                max_order_id = cur.fetchone()[0]
                order_id = (max_order_id or 0) + 1
                
                # 获取当前时间
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                # 创建订单
                cur.execute('''
                    INSERT INTO history (order_id, use_id, good_id, good_name, number, price, create_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', [order_id, session['user_id'], good_id, good[1], quantity, good[2], current_time])
                
                # 更新库存
                cur.execute('UPDATE goods SET stock = stock - ? WHERE bar_code = ?', 
                           [quantity, good_id])
                
                db.commit()
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return '购买成功', 200
                    
                flash('购买成功！')
                return redirect(url_for('user.orders'))
                
            except Exception as e:
                db.rollback()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return str(e), 500
                flash(f'购买失败：{str(e)}')
                
        except ValueError:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return '无效的购买数量', 400
            flash('无效的购买数量')
            
    return redirect(url_for('user.query_all'))

# 清空购物车
@user_bp.route('/cart/clear')
@login_required
def clear_cart():
    try:
        db = conn_db()
        cur = db.cursor()
        cur.execute('DELETE FROM cart WHERE user_id = ?', [session['user_id']])
        db.commit()
        flash('购物车已清空')
    except Exception as e:
        flash(f'清空购物车失败：{str(e)}')
    return redirect(url_for('user.order'))

# 从购物车删除商品
@user_bp.route('/cart/remove/<int:good_id>')
@login_required
def remove_from_cart(good_id):
    try:
        db = conn_db()
        cur = db.cursor()
        cur.execute('DELETE FROM cart WHERE user_id = ? AND good_id = ?', 
                   [session['user_id'], good_id])
        db.commit()
        flash('商品已从购物车中移除')
    except Exception as e:
        flash(f'移除商品失败：{str(e)}')
    return redirect(url_for('user.order'))

# 更新购物车商品数量
@user_bp.route('/cart/update/<int:good_id>', methods=['POST'])
@login_required
def update_cart_quantity(good_id):
    try:
        quantity = int(request.form['quantity'])
        if quantity < 1:
            flash('商品数量不能小于1')
            return redirect(url_for('user.order'))
            
        db = conn_db()
        cur = db.cursor()
        cur.execute('UPDATE cart SET number = ? WHERE user_id = ? AND good_id = ?',
                   [quantity, session['user_id'], good_id])
        db.commit()
        flash('商品数量已更新')
    except ValueError:
        flash('无效的商品数量')
    except Exception as e:
        flash(f'更新数量失败：{str(e)}')
    return redirect(url_for('user.order'))

# 结算购物车
@user_bp.route('/cart/checkout', methods=['POST'])
@login_required
def checkout():
    try:
        db = conn_db()
        cur = db.cursor()
        
        selected_items = request.form.get('selected_items', '[]')
        selected_ids = json.loads(selected_items)
        
        if not selected_ids:
            return '请选择要结算的商品', 400
        
        # 获取购物车中选中的商品
        placeholders = ','.join(['?' for _ in selected_ids])
        sql = f"""
            SELECT c.id, c.user_id, c.good_id, c.number, g.good_name, g.price, g.stock
            FROM cart c
            JOIN goods g ON c.good_id = g.bar_code 
            WHERE c.user_id = ? AND c.good_id IN ({placeholders})
        """
        params = [session['user_id']] + selected_ids
        cart_items = query_db(sql, params, False)  # False 表示返回多行结果
        
        if not cart_items:
            flash('购物车是空的')
            return redirect(url_for('user.order'))
        
        # 检查库存 - 使用索引而不是字典键
        for item in cart_items:
            if item[3] > item[6]:  # item[3]是数量，item[6]是库存
                flash(f'商品 "{item[4]}" 库存不足')  # item[4]是商品名称
                return redirect(url_for('user.order'))
        
        # 获取新订单ID
        order_id = query_db('SELECT max(order_id) FROM history', [], one=True)[0]
        order_id = (order_id or 0) + 1
        
        # 获取当前时间
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 创建订单并更新库存
        for item in cart_items:
            # 创建订单记录
            cur.execute('''
                INSERT INTO history (order_id, use_id, good_id, good_name, number, price, create_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', [order_id, session['user_id'], item[2], item[4], 
                 item[3], item[5], current_time])
            
            # 更新库存
            cur.execute('UPDATE goods SET stock = stock - ? WHERE bar_code = ?',
                       [item[3], item[2]])
            
            # 从购物车中删除已结算的商品
            cur.execute('DELETE FROM cart WHERE user_id = ? AND good_id = ?',
                       [session['user_id'], item[2]])
        
        db.commit()
        
        # 根据请求类型返回不同的响应
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return '结算成功', 200
        else:
            flash('订单已生成，感谢您的购买！')
            return redirect(url_for('user.orders'))
        
    except Exception as e:
        db.rollback()
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return str(e), 500
        flash(f'结算失败：{str(e)}')
        return redirect(url_for('user.order')) 
