# 购物商城系统

这是一个基于Flask框架开发的简单购物商城系统，提供用户和管理员两种角色，支持商品浏览、搜索、购买等基本功能。

## 功能特性

- 用户功能
  - 用户注册和登录
  - 商品浏览和搜索
  - 购物车管理
  - 订单管理

- 管理员功能
  - 商品管理（添加、编辑、删除）
  - 用户管理
  - 订单管理

## 技术栈

- 后端框架：Flask 3.0.0
- 前端框架：Bootstrap 3.3.7
- 数据库：SQLite
- 容器化：Docker

## 项目结构

```
shopping_mall/
├── blueprints/          # 蓝图模块
│   ├── admin/          # 管理员相关功能
│   ├── user/           # 用户相关功能
│   └── database.py     # 数据库操作
├── static/             # 静态资源
├── templates/          # HTML模板
├── main.py            # 主程序入口
├── requirements.txt   # 项目依赖
└── SIMS.db           # SQLite数据库文件
```

## 安装说明

1. 克隆项目
```bash
git clone [项目地址]
cd shopping_mall
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 运行项目
```bash
python main.py
```

或者使用Docker运行：
```bash
docker build -t shopping-mall .
docker run -p 5000:5000 shopping-mall
```

## 使用说明

1. 访问 http://localhost:5000 进入商城首页
2. 未登录用户可以浏览商品
3. 注册/登录后可以：
   - 将商品加入购物车
   - 查看和管理购物车
   - 提交订单
4. 管理员可以：
   - 管理商品信息
   - 管理用户信息
   - 处理订单

## 注意事项

- 默认管理员账号密码请参考数据库配置
- 开发环境使用SQLite数据库，生产环境建议使用MySQL或PostgreSQL
- 请确保在生产环境中修改SECRET_KEY配置

## 贡献指南

欢迎提交Issue和Pull Request来帮助改进项目。

## 许可证

MIT License
