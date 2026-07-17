"""
数科职场租赁管理系统 - Render 云部署版
数据持久化：Render PostgreSQL（云端）/ 本地 SQLite（开发）
所有用户共享同一数据库，7×24 运行
"""

import os
import re
from datetime import datetime, date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'sk-lease-2026-secure-key')

# ─── 数据库配置：Render 用 PostgreSQL，本地开发用 SQLite ───
DATABASE_URL = os.environ.get('DATABASE_URL')

if DATABASE_URL:
    # Render 提供的 URL 是 postgres://，SQLAlchemy 需要 postgresql://
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
else:
    # 本地开发用 SQLite
    DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lease.db')
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'), exist_ok=True)
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_PATH}'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ─── 数据模型 ───

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='admin')

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)


class Workplace(db.Model):
    """职场租赁记录 - 扁平结构，每条记录包含所有信息"""
    id = db.Column(db.Integer, primary_key=True)
    city = db.Column(db.String(32), nullable=False)
    business_line = db.Column(db.String(32), default='')
    area_type = db.Column(db.String(32), default='')
    area_district = db.Column(db.String(64), default='')
    building_name = db.Column(db.String(128), default='')
    address = db.Column(db.String(256), default='')
    area = db.Column(db.Float, default=0)
    workstation_count = db.Column(db.Integer, default=0)
    monthly_rent = db.Column(db.Float, default=0)
    deposit = db.Column(db.Float, default=0)
    rent_payment = db.Column(db.String(32), default='')
    rent_paid_to = db.Column(db.Date, default=None)
    property_fee = db.Column(db.Float, default=0)
    property_paid_to = db.Column(db.Date, default=None)
    start_date = db.Column(db.Date, default=None)
    end_date = db.Column(db.Date, default=None)
    contract_party = db.Column(db.String(128), default='')
    key_keeper = db.Column(db.String(64), default='')
    landlord_name = db.Column(db.String(128), default='')
    landlord_contact = db.Column(db.String(128), default='')
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ─── 登录验证 ───

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('请先登录', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ─── 初始化数据 ───

def init_db():
    db.create_all()
    if User.query.count() == 0:
        admin = User(username='admin', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('[INIT] 管理员账号已创建: admin / admin123')

    if Workplace.query.count() == 0:
        records = [
            Workplace(city='拉萨', business_line='保险', area_type='单独租赁', area_district='柳梧新区', building_name='双子楼1号楼', address='西藏自治区拉萨市柳梧新区柳南大道15号双子楼1号楼A座8层808号', area=50, monthly_rent=2600, deposit=5000, rent_payment='一次性付款', rent_paid_to=date(2026,12,31), start_date=date(2026,4,1), end_date=date(2026,12,31), contract_party='帮帮保险销售有限公司西藏分公司', landlord_name='西藏星火科技企业加速器有限公司', key_keeper='张柏'),
            Workplace(city='北京', business_line='金融', area_type='单独租赁', area_district='朝阳区', building_name='国贸大厦', address='北京市朝阳区建国门外大街1号国贸大厦A座', area=604, monthly_rent=33842, deposit=72520, rent_payment='季付', rent_paid_to=date(2026,9,30), property_fee=2417, property_paid_to=date(2026,9,30), start_date=date(2025,7,3), end_date=date(2027,7,2), contract_party='数科金融服务有限公司', landlord_name='国贸物业管理有限公司', landlord_contact='010-65051234', key_keeper='谭秀'),
            Workplace(city='上海', business_line='金融', area_type='单独租赁', area_district='浦东新区', building_name='陆家嘴金融中心', address='上海市浦东新区陆家嘴环路1088号', area=320, monthly_rent=18200, deposit=36400, rent_payment='季付', rent_paid_to=date(2026,8,31), property_fee=1256, property_paid_to=date(2026,8,31), start_date=date(2025,12,1), end_date=date(2027,11,30), contract_party='数科金融科技有限公司', landlord_name='陆家嘴物业集团', landlord_contact='021-58321987', key_keeper='安晓郁'),
            Workplace(city='深圳', business_line='金融', area_type='集团合并办公', area_district='南山区', building_name='华润置地大厦', address='深圳市南山区粤海街道海德一道88号', area=180, workstation_count=25, monthly_rent=9800, deposit=19600, rent_payment='季付', start_date=date(2026,1,1), end_date=date(2027,12,31), contract_party='数科科技有限公司', key_keeper='刘明'),
            Workplace(city='深圳', business_line='保险', area_type='集团合并办公', area_district='罗湖区', building_name='HALO广场四期', address='深圳市罗湖区深南东路', area=69, workstation_count=1, monthly_rent=5600, rent_payment='季付', start_date=date(2025,2,28), end_date=date(2027,7,7), key_keeper='廖凝'),
            Workplace(city='广州', business_line='金融', area_type='单独租赁', area_district='天河区', building_name='中泰国际', address='广州市天河区林和西路9号中泰国际广场', area=250, monthly_rent=15600, deposit=31200, rent_payment='季付', rent_paid_to=date(2026,8,15), property_fee=980, property_paid_to=date(2026,8,15), start_date=date(2025,6,1), end_date=date(2027,5,31), contract_party='数科金融广州分公司', landlord_name='中泰国际物业管理公司', landlord_contact='020-38881234', key_keeper='赵阳'),
            Workplace(city='广州', business_line='保险', area_type='集团合并办公', area_district='天河区', building_name='中泰国际', workstation_count=1, monthly_rent=1071, rent_payment='季付', start_date=date(2026,1,1), end_date=date(2027,11,30), key_keeper='袁明飞'),
            Workplace(city='成都', business_line='金融', area_type='单独租赁', area_district='高新区', building_name='天府国际金融中心', area=450, monthly_rent=12000, deposit=24000, rent_payment='季付', rent_paid_to=date(2026,6,30), property_fee=1800, start_date=date(2025,7,1), end_date=date(2027,6,30), contract_party='数科金融成都分公司', landlord_name='天府国际金融中心物业', key_keeper='王强'),
            Workplace(city='武汉', business_line='金融', area_type='单独租赁', area_district='武昌区', building_name='光谷国际广场', area=200, monthly_rent=8000, deposit=16000, rent_payment='季付', start_date=date(2026,3,1), end_date=date(2028,2,28), contract_party='数科金融武汉分公司', key_keeper='李华'),
            Workplace(city='杭州', business_line='金融', area_type='集团合并办公', area_district='西湖区', building_name='黄龙万科中心', area=150, workstation_count=18, monthly_rent=7500, rent_payment='季付', start_date=date(2026,2,1), end_date=date(2027,1,31), key_keeper='陈伟'),
            Workplace(city='南京', business_line='保险', area_type='集团合并办公', area_district='建邺区', building_name='新城科技园创新综合体B5幢', workstation_count=2, monthly_rent=1277, rent_payment='季付', start_date=date(2026,4,1), end_date=date(2028,3,31), key_keeper='郝思琦'),
            Workplace(city='重庆', business_line='保险', area_type='集团合并办公', area_district='渝中区', building_name='企业天地6号楼', area=70, monthly_rent=2655, rent_payment='季付', start_date=date(2026,1,1), end_date=date(2028,12,31), key_keeper='陈勤'),
            Workplace(city='天津', business_line='保险', area_type='集团合并办公', area_district='高新区', building_name='普天创新园东塔', area=20, monthly_rent=1492, rent_payment='季付', start_date=date(2026,3,1), end_date=date(2028,2,29), key_keeper='王悦'),
            Workplace(city='西安', business_line='保险', area_type='单独租赁', area_district='高新区', building_name='绿地蓝海大厦', area=172, monthly_rent=14000, deposit=31842, rent_payment='季付', rent_paid_to=date(2026,8,31), property_fee=1256, property_paid_to=date(2026,8,31), start_date=date(2025,12,1), end_date=date(2027,11,30), key_keeper='安晓郁'),
            Workplace(city='合肥', business_line='保险', area_type='集团合并办公', area_district='蜀山区', building_name='新华国际广场A座', area=21, monthly_rent=1995, rent_payment='季付', start_date=date(2026,5,1), end_date=date(2027,4,30), key_keeper='褚良慧'),
            Workplace(city='石家庄', business_line='保险', area_type='集团合并办公', area_district='长安区', building_name='开元金融中心', area=16, monthly_rent=2153, rent_payment='季付', start_date=date(2025,12,11), end_date=date(2027,12,10), key_keeper='张静阳'),
            Workplace(city='长春', business_line='保险', area_type='集团合并办公', area_district='朝阳区', building_name='融大天玺', workstation_count=1, monthly_rent=700, rent_payment='季付', start_date=date(2026,2,1), end_date=date(2028,1,31), key_keeper='郐宾'),
            Workplace(city='长沙', business_line='金融', area_type='单独租赁', area_district='芙蓉区', building_name='五一广场CBD', area=160, monthly_rent=8500, deposit=17000, rent_payment='季付', start_date=date(2026,1,1), end_date=date(2027,12,31), key_keeper='周明'),
            Workplace(city='厦门', business_line='保险', area_type='集团合并办公', area_district='思明区', building_name='软件园二期', area=35, workstation_count=5, monthly_rent=2200, rent_payment='季付', start_date=date(2026,3,1), end_date=date(2027,2,28), key_keeper='林芳'),
            Workplace(city='大连', business_line='金融', area_type='单独租赁', area_district='中山区', building_name='星海广场金融中心', area=120, monthly_rent=6500, deposit=13000, rent_payment='季付', start_date=date(2026,6,1), end_date=date(2027,5,31), key_keeper='韩磊'),
            Workplace(city='郑州', business_line='金融', area_type='集团合并办公', area_district='金水区', building_name='绿地中心', area=90, workstation_count=12, monthly_rent=5200, rent_payment='季付', start_date=date(2026,5,1), end_date=date(2027,4,30), key_keeper='杨军'),
            Workplace(city='青岛', business_line='金融', area_type='单独租赁', area_district='崂山区', building_name='海尔全球创新中心', area=140, monthly_rent=7200, deposit=14400, rent_payment='季付', start_date=date(2026,4,1), end_date=date(2027,3,31), key_keeper='马超'),
            Workplace(city='苏州', business_line='保险', area_type='集团合并办公', area_district='工业园区', building_name='苏州中心广场', area=45, workstation_count=6, monthly_rent=2800, rent_payment='季付', start_date=date(2026,6,1), end_date=date(2027,5,31), key_keeper='吴刚'),
            Workplace(city='宁波', business_line='金融', area_type='单独租赁', area_district='鄞州区', building_name='宁波国际金融中心', area=110, monthly_rent=5800, deposit=11600, rent_payment='季付', start_date=date(2026,3,1), end_date=date(2027,2,28), key_keeper='钱涛'),
            Workplace(city='昆明', business_line='保险', area_type='集团合并办公', area_district='盘龙区', building_name='昆明同德广场', area=38, workstation_count=4, monthly_rent=1800, rent_payment='季付', start_date=date(2026,5,1), end_date=date(2027,4,30), key_keeper='黄敏'),
            Workplace(city='福州', business_line='金融', area_type='单独租赁', area_district='鼓楼区', building_name='福州国际金融中心', area=95, monthly_rent=4500, deposit=9000, rent_payment='季付', start_date=date(2026,2,1), end_date=date(2027,1,31), key_keeper='郑新'),
            Workplace(city='沈阳', business_line='保险', area_type='集团合并办公', area_district='和平区', building_name='沈阳金融中心', area=55, workstation_count=8, monthly_rent=3200, rent_payment='季付', start_date=date(2026,1,1), end_date=date(2027,12,31), key_keeper='白雪'),
            Workplace(city='哈尔滨', business_line='金融', area_type='单独租赁', area_district='南岗区', building_name='哈尔滨科技创新城', area=130, monthly_rent=4800, deposit=9600, rent_payment='季付', start_date=date(2026,7,1), end_date=date(2027,6,30), key_keeper='赵丹'),
            Workplace(city='乌鲁木齐', business_line='保险', area_type='集团合并办公', area_district='天山区', building_name='乌鲁木齐CBD', area=25, workstation_count=3, monthly_rent=1500, rent_payment='季付', start_date=date(2026,4,1), end_date=date(2027,3,31), key_keeper='马丽'),
        ]
        db.session.add_all(records)
        db.session.commit()
        print('[INIT] 示例数据已插入')


# ─── 路由 ───

@app.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = 20

    keyword = request.args.get('keyword', '')
    city = request.args.get('city', '')
    business_line = request.args.get('business_line', '')
    area_type = request.args.get('area_type', '')
    rent_payment = request.args.get('rent_payment', '')

    query = Workplace.query
    if keyword:
        query = query.filter(db.or_(
            Workplace.city.contains(keyword),
            Workplace.building_name.contains(keyword),
            Workplace.address.contains(keyword),
            Workplace.area_district.contains(keyword),
            Workplace.contract_party.contains(keyword),
            Workplace.landlord_name.contains(keyword),
            Workplace.key_keeper.contains(keyword),
        ))
    if city:
        query = query.filter_by(city=city)
    if business_line:
        query = query.filter_by(business_line=business_line)
    if area_type:
        query = query.filter_by(area_type=area_type)
    if rent_payment:
        query = query.filter_by(rent_payment=rent_payment)

    total = query.count()
    pagination = query.order_by(Workplace.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    records = pagination.items

    all_records = Workplace.query.all()
    total_count = len(all_records)
    total_rent = sum(r.monthly_rent for r in all_records)
    total_area = sum(r.area for r in all_records)
    total_ws = sum(r.workstation_count for r in all_records)

    fin_records = [r for r in all_records if r.business_line == '金融']
    ins_records = [r for r in all_records if r.business_line == '保险']
    fin_rent = sum(r.monthly_rent for r in fin_records)
    fin_area = sum(r.area for r in fin_records)
    fin_ws = sum(r.workstation_count for r in fin_records)
    ins_rent = sum(r.monthly_rent for r in ins_records)
    ins_area = sum(r.area for r in ins_records)
    ins_ws = sum(r.workstation_count for r in ins_records)

    today = date.today()
    overdue_items = Workplace.query.filter(
        Workplace.rent_paid_to != None,
        Workplace.rent_paid_to < today
    ).all()

    cities = sorted(set(r.city for r in all_records))

    return render_template('index.html',
        records=records, pagination=pagination, total=total,
        keyword=keyword, city=city, business_line=business_line,
        area_type=area_type, rent_payment=rent_payment,
        cities=cities, today=today,
        total_count=total_count, total_rent=total_rent,
        total_area=total_area, total_ws=total_ws,
        fin_rent=fin_rent, fin_area=fin_area, fin_ws=fin_ws,
        ins_rent=ins_rent, ins_area=ins_area, ins_ws=ins_ws,
        overdue_items=overdue_items,
    )


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash('登录成功', 'success')
            return redirect(url_for('index'))
        flash('用户名或密码错误', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('已退出登录', 'success')
    return redirect(url_for('login'))


@app.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        old_pw = request.form.get('old_password', '')
        new_pw = request.form.get('new_password', '')
        user = User.query.filter_by(username=session['username']).first()
        if user and user.check_password(old_pw):
            user.set_password(new_pw)
            db.session.commit()
            flash('密码修改成功', 'success')
            return redirect(url_for('index'))
        flash('原密码不正确', 'error')
    return render_template('change_password.html')


@app.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        r = Workplace(
            city=request.form['city'],
            business_line=request.form.get('business_line', ''),
            area_type=request.form.get('area_type', ''),
            area_district=request.form.get('area_district', ''),
            building_name=request.form.get('building_name', ''),
            address=request.form.get('address', ''),
            area=float(request.form.get('area', 0) or 0),
            workstation_count=int(request.form.get('workstation_count', 0) or 0),
            monthly_rent=float(request.form.get('monthly_rent', 0) or 0),
            deposit=float(request.form.get('deposit', 0) or 0),
            rent_payment=request.form.get('rent_payment', ''),
            rent_paid_to=date.fromisoformat(request.form['rent_paid_to']) if request.form.get('rent_paid_to') else None,
            property_fee=float(request.form.get('property_fee', 0) or 0),
            property_paid_to=date.fromisoformat(request.form['property_paid_to']) if request.form.get('property_paid_to') else None,
            start_date=date.fromisoformat(request.form['start_date']) if request.form.get('start_date') else None,
            end_date=date.fromisoformat(request.form['end_date']) if request.form.get('end_date') else None,
            contract_party=request.form.get('contract_party', ''),
            key_keeper=request.form.get('key_keeper', ''),
            landlord_name=request.form.get('landlord_name', ''),
            landlord_contact=request.form.get('landlord_contact', ''),
            notes=request.form.get('notes', ''),
        )
        db.session.add(r)
        db.session.commit()
        flash('职场记录添加成功', 'success')
        return redirect(url_for('index'))
    return render_template('add.html')


@app.route('/detail/<int:id>')
@login_required
def detail(id):
    r = Workplace.query.get_or_404(id)
    return render_template('detail.html', record=r, today=date.today())


@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    r = Workplace.query.get_or_404(id)
    if request.method == 'POST':
        r.city = request.form['city']
        r.business_line = request.form.get('business_line', '')
        r.area_type = request.form.get('area_type', '')
        r.area_district = request.form.get('area_district', '')
        r.building_name = request.form.get('building_name', '')
        r.address = request.form.get('address', '')
        r.area = float(request.form.get('area', 0) or 0)
        r.workstation_count = int(request.form.get('workstation_count', 0) or 0)
        r.monthly_rent = float(request.form.get('monthly_rent', 0) or 0)
        r.deposit = float(request.form.get('deposit', 0) or 0)
        r.rent_payment = request.form.get('rent_payment', '')
        r.rent_paid_to = date.fromisoformat(request.form['rent_paid_to']) if request.form.get('rent_paid_to') else None
        r.property_fee = float(request.form.get('property_fee', 0) or 0)
        r.property_paid_to = date.fromisoformat(request.form['property_paid_to']) if request.form.get('property_paid_to') else None
        r.start_date = date.fromisoformat(request.form['start_date']) if request.form.get('start_date') else None
        r.end_date = date.fromisoformat(request.form['end_date']) if request.form.get('end_date') else None
        r.contract_party = request.form.get('contract_party', '')
        r.key_keeper = request.form.get('key_keeper', '')
        r.landlord_name = request.form.get('landlord_name', '')
        r.landlord_contact = request.form.get('landlord_contact', '')
        r.notes = request.form.get('notes', '')
        db.session.commit()
        flash('职场记录更新成功', 'success')
        return redirect(url_for('index'))
    return render_template('edit.html', record=r)


@app.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    r = Workplace.query.get_or_404(id)
    db.session.delete(r)
    db.session.commit()
    flash('职场记录已删除', 'success')
    return redirect(url_for('index'))


# ─── 启动 ───

if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=True)
