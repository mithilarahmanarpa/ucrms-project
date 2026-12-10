import os
from datetime import date, datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()
class Department(db.Model):
    id=db.Column(db.Integer, primary_key=True); name=db.Column(db.String(100), unique=True, nullable=False)
class User(db.Model):
    id=db.Column(db.Integer, primary_key=True); full_name=db.Column(db.String(120), nullable=False); email=db.Column(db.String(160), unique=True, nullable=False); password_hash=db.Column(db.String(255), nullable=False); role=db.Column(db.String(20), nullable=False); department_id=db.Column(db.Integer, db.ForeignKey('department.id')); active=db.Column(db.Boolean, default=True, nullable=False); department=db.relationship('Department')
    def set_password(self,p): self.password_hash=generate_password_hash(p)
    def check_password(self,p): return check_password_hash(self.password_hash,p)
class Semester(db.Model):
    id=db.Column(db.Integer, primary_key=True); name=db.Column(db.String(80), nullable=False); start_date=db.Column(db.Date, nullable=False); end_date=db.Column(db.Date, nullable=False); registration_open=db.Column(db.Boolean, default=True, nullable=False)
class Course(db.Model):
    id=db.Column(db.Integer, primary_key=True); code=db.Column(db.String(20), unique=True, nullable=False); title=db.Column(db.String(150), nullable=False); credits=db.Column(db.Integer, nullable=False, default=3); capacity=db.Column(db.Integer, nullable=False, default=40); department_id=db.Column(db.Integer, db.ForeignKey('department.id'), nullable=False); semester_id=db.Column(db.Integer, db.ForeignKey('semester.id'), nullable=False); faculty_id=db.Column(db.Integer, db.ForeignKey('user.id')); prerequisite_code=db.Column(db.String(20)); department=db.relationship('Department'); semester=db.relationship('Semester'); faculty=db.relationship('User', foreign_keys=[faculty_id]); registrations=db.relationship('Registration', back_populates='course')
class Registration(db.Model):
    id=db.Column(db.Integer, primary_key=True); student_id=db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False); course_id=db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False); registered_at=db.Column(db.DateTime, default=datetime.utcnow); status=db.Column(db.String(20), default='registered'); student=db.relationship('User'); course=db.relationship('Course', back_populates='registrations'); grade=db.relationship('Grade', back_populates='registration', uselist=False); __table_args__=(db.UniqueConstraint('student_id','course_id',name='uq_student_course'),)
class Attendance(db.Model):
    id=db.Column(db.Integer, primary_key=True); registration_id=db.Column(db.Integer, db.ForeignKey('registration.id'), nullable=False); class_date=db.Column(db.Date, nullable=False); status=db.Column(db.String(12), nullable=False); registration=db.relationship('Registration')
class Grade(db.Model):
    id=db.Column(db.Integer, primary_key=True); registration_id=db.Column(db.Integer, db.ForeignKey('registration.id'), nullable=False, unique=True); score=db.Column(db.Float, nullable=False); letter=db.Column(db.String(2), nullable=False); published=db.Column(db.Boolean, default=False); registration=db.relationship('Registration', back_populates='grade')
class AuditLog(db.Model):
    id=db.Column(db.Integer, primary_key=True); actor_id=db.Column(db.Integer, db.ForeignKey('user.id')); action=db.Column(db.String(255), nullable=False); created_at=db.Column(db.DateTime, default=datetime.utcnow)

def create_app(config=None):
    app=Flask(__name__); dburl=os.getenv('DATABASE_URL','sqlite:///ucrms.db'); dburl=dburl.replace('postgres://','postgresql://',1)
    app.config.update(SECRET_KEY=os.getenv('SECRET_KEY','dev-secret-change-before-deploy'), SQLALCHEMY_DATABASE_URI=dburl, SQLALCHEMY_TRACK_MODIFICATIONS=False)
    if config: app.config.update(config)
    db.init_app(app)
    def me(): return db.session.get(User,session.get('user_id')) if session.get('user_id') else None
    @app.context_processor
    def inject(): return {'current_user':me()}
    def login_required(fn):
        @wraps(fn)
        def w(*a,**k):
            if not me(): return redirect(url_for('login'))
            return fn(*a,**k)
        return w
    def roles(*allowed):
        def deco(fn):
            @wraps(fn)
            def w(*a,**k):
                if not me(): return redirect(url_for('login'))
                if me().role not in allowed: abort(403)
                return fn(*a,**k)
            return w
        return deco
    def log(msg): db.session.add(AuditLog(actor_id=me().id if me() else None,action=msg))
    @app.route('/')
    def index(): return render_template('index.html')
    @app.route('/login',methods=['GET','POST'])
    def login():
        if request.method=='POST':
            u=User.query.filter_by(email=request.form.get('email','').strip().lower(),active=True).first()
            if u and u.check_password(request.form.get('password','')):
                session.clear(); session['user_id']=u.id; return redirect(url_for('dashboard'))
            flash('Invalid email or password.','danger')
        return render_template('login.html')
    @app.post('/logout')
    def logout(): session.clear(); return redirect(url_for('index'))
    @app.route('/dashboard')
    @login_required
    def dashboard():
        u=me()
        if u.role=='student':
            regs=Registration.query.filter_by(student_id=u.id,status='registered').all(); courses=Course.query.join(Semester).filter(Semester.registration_open.is_(True)).all()
            return render_template('student.html',registrations=regs,courses=courses)
        if u.role=='faculty': return render_template('faculty.html',courses=Course.query.filter_by(faculty_id=u.id).all())
        return render_template('admin.html',users=User.query.all(),courses=Course.query.all(),departments=Department.query.all(),semesters=Semester.query.all())
    @app.post('/register/<int:cid>')
    @roles('student')
    def register(cid):
        c=db.session.get(Course,cid); u=me()
        if not c: abort(404)
        existing=Registration.query.filter_by(student_id=u.id,course_id=cid).first()
        if not c.semester.registration_open: flash('Registration is closed.','danger')
        elif existing and existing.status=='registered': flash('Already registered.','warning')
        elif Registration.query.filter_by(course_id=cid,status='registered').count()>=c.capacity: flash('Course is full.','danger')
        elif c.prerequisite_code and not Grade.query.join(Registration).join(Course).filter(Registration.student_id==u.id, Course.code==c.prerequisite_code, Grade.published.is_(True), Grade.score>=50).first(): flash('The required prerequisite has not been completed with a passing published grade.','danger')
        else:
            if existing: existing.status='registered'
            else: db.session.add(Registration(student_id=u.id,course_id=cid))
            log(f'{u.email} registered for {c.code}'); db.session.commit(); flash('Registration successful.','success')
        return redirect(url_for('dashboard'))
    @app.post('/drop/<int:rid>')
    @roles('student')
    def drop(rid):
        r=db.session.get(Registration,rid)
        if not r or r.student_id!=me().id: abort(404)
        if not r.course.semester.registration_open: flash('Drop period is closed.','danger')
        else: r.status='dropped'; log(f'{me().email} dropped {r.course.code}'); db.session.commit(); flash('Course dropped.','success')
        return redirect(url_for('dashboard'))
    @app.route('/faculty/course/<int:cid>',methods=['GET','POST'])
    @roles('faculty','admin')
    def faculty_course(cid):
        c=db.session.get(Course,cid)
        if not c: abort(404)
        if me().role=='faculty' and c.faculty_id!=me().id: abort(403)
        regs=Registration.query.filter_by(course_id=cid,status='registered').all()
        if request.method=='POST':
            r=db.session.get(Registration,int(request.form.get('rid',0)))
            if not r or r.course_id!=cid: abort(400)
            action=request.form.get('action')
            if action=='attendance':
                status=request.form.get('status')
                if status not in ('Present','Absent','Late'): abort(400)
                db.session.add(Attendance(registration_id=r.id,class_date=date.today(),status=status)); log(f'Attendance recorded for {r.id}')
            elif action=='grade':
                try: score=float(request.form.get('score',''))
                except ValueError: score=-1
                if not 0<=score<=100: flash('Score must be 0–100.','danger'); return redirect(url_for('faculty_course',cid=cid))
                letter='A' if score>=80 else 'B' if score>=70 else 'C' if score>=60 else 'D' if score>=50 else 'F'
                g=Grade.query.filter_by(registration_id=r.id).first()
                if not g: g=Grade(registration_id=r.id); db.session.add(g)
                g.score=score; g.letter=letter; g.published=False; log(f'Grade entered for {r.id}')
            elif action=='publish':
                if r.grade: r.grade.published=True; log(f'Grade published for {r.id}')
            db.session.commit(); flash('Update saved.','success'); return redirect(url_for('faculty_course',cid=cid))
        return render_template('faculty_course.html',course=c,registrations=regs)
    @app.route('/results')
    @roles('student')
    def results(): return render_template('results.html',registrations=Registration.query.filter_by(student_id=me().id,status='registered').all())
    @app.post('/admin/department')
    @roles('admin')
    def add_department():
        try: db.session.add(Department(name=request.form['name'].strip())); log('Department created'); db.session.commit(); flash('Department added.','success')
        except Exception: db.session.rollback(); flash('Department could not be added.','danger')
        return redirect(url_for('dashboard'))
    @app.post('/admin/semester')
    @roles('admin')
    def add_semester():
        try:
            a=datetime.strptime(request.form['start_date'],'%Y-%m-%d').date(); b=datetime.strptime(request.form['end_date'],'%Y-%m-%d').date()
            if b<a: raise ValueError()
            db.session.add(Semester(name=request.form['name'],start_date=a,end_date=b,registration_open=request.form.get('open')=='yes')); log('Semester created'); db.session.commit(); flash('Semester added.','success')
        except Exception: db.session.rollback(); flash('Invalid semester data.','danger')
        return redirect(url_for('dashboard'))
    @app.post('/admin/user')
    @roles('admin')
    def add_user():
        try:
            role=request.form['role']
            if role not in ('student','faculty','admin'): raise ValueError()
            u=User(full_name=request.form['name'],email=request.form['email'].lower(),role=role,department_id=int(request.form['department_id']) or None); u.set_password(request.form['password']); db.session.add(u); log('User created'); db.session.commit(); flash('User created.','success')
        except Exception: db.session.rollback(); flash('User could not be created. Check unique email and fields.','danger')
        return redirect(url_for('dashboard'))
    @app.post('/admin/course')
    @roles('admin')
    def add_course():
        try:
            c=Course(code=request.form['code'].upper(),title=request.form['title'],credits=int(request.form['credits']),capacity=int(request.form['capacity']),department_id=int(request.form['department_id']),semester_id=int(request.form['semester_id']),faculty_id=int(request.form['faculty_id']) or None,prerequisite_code=request.form.get('prerequisite_code') or None)
            if c.credits<1 or c.capacity<1: raise ValueError()
            db.session.add(c); log('Course created'); db.session.commit(); flash('Course created.','success')
        except Exception: db.session.rollback(); flash('Course could not be created. Check fields and unique course code.','danger')
        return redirect(url_for('dashboard'))
    @app.get('/health')
    def health(): return {'status':'ok'}
    @app.cli.command('init-db')
    def init_db():
        db.create_all()
        if not Department.query.first():
            d=Department(name='Computer Science and Engineering'); db.session.add(d); db.session.flush(); s=Semester(name='Fall 2026',start_date=date(2026,9,1),end_date=date(2027,1,15),registration_open=True); db.session.add(s); db.session.flush()
            for name,email,role in [('System Administrator','admin@ucrms.local','admin'),('Demo Student','student@ucrms.local','student'),('Demo Faculty','faculty@ucrms.local','faculty')]:
                u=User(full_name=name,email=email,role=role,department_id=d.id); u.set_password(os.getenv('SEED_PASSWORD','Demo@12345')); db.session.add(u)
            db.session.flush(); f=User.query.filter_by(role='faculty').first(); db.session.add(Course(code='CSE101',title='Introduction to Computing',credits=3,capacity=40,department_id=d.id,semester_id=s.id,faculty_id=f.id)); db.session.commit()
        print('UCRMS database initialized. Change all demo passwords before public deployment.')
    return app
app=create_app()
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT',5000)))
