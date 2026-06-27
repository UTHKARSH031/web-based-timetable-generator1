# app.py - Main Flask Application for Smart Timetable Scheduler

from flask import Flask, jsonify
from flask_cors import CORS
import os
from datetime import datetime

from config import get_config_by_name
from extensions import db, jwt, migrate, limiter


def create_app(config_name='development'):
    # Dynamically resolve static folder if needed, using the workspace directory as standard
    base_dir = os.path.dirname(os.path.abspath(__file__))
    static_folder = os.path.join(base_dir, 'frontend', 'src', 'static')
    
    app = Flask(__name__, static_folder=static_folder)
    config_class = get_config_by_name(config_name)
    app.config.from_object(config_class)

    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)

    CORS(app, resources={
        r"/api/*": {
            "origins": [
                "http://localhost:3000",
                "http://127.0.0.1:3000",
                "http://localhost:5173",
                "http://127.0.0.1:5173",
            ],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
        }
    })

    from models import User, Department, Semester

    from routes import api
    app.register_blueprint(api, url_prefix='/api')

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'success': False, 'message': 'Token has expired'}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({'success': False, 'message': 'Invalid token'}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({'success': False, 'message': 'Authorization token required'}), 401

    def initialize_database():
        with app.app_context():
            db.create_all()
            if User.query.count() == 0:
                default_admin = User(
                    username='admin',
                    email='admin@timetable-scheduler.edu',
                    role='admin',
                )
                default_password = os.environ.get('DEFAULT_ADMIN_PASSWORD', 'admin123')
                default_admin.set_password(default_password)
                db.session.add(default_admin)

                if Department.query.count() == 0:
                    db.session.add(Department(
                        name='Computer Science and Engineering',
                        code='CSE',
                        shift_preference='both',
                        max_classes_per_day=8,
                    ))

                if Semester.query.count() == 0:
                    db.session.add(Semester(
                        name='Fall 2025',
                        year=2025,
                        is_active=True,
                        program_type='UG',
                    ))

                db.session.commit()

    initialize_database()

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'success': False, 'message': 'Endpoint not found'}), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({'success': False, 'message': 'Internal server error'}), 500

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'success': False, 'message': 'Bad request'}), 400

    @app.route('/health')
    def health_check():
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'version': '2.1.0',
            'app_name': 'Smart Timetable Scheduler',
        })

    @app.route('/')
    def index():
        return jsonify({
            'message': 'Smart Timetable Scheduler API - SIH 2025',
            'version': '2.1.0',
            'api_base': '/api',
            'health_check': '/health',
            'frontend': 'http://localhost:5173',
        })

    @app.cli.command('init-db')
    def init_db_command():
        db.create_all()
        print('Database initialized.')

    @app.cli.command('reset-db')
    def reset_db_command():
        db.drop_all()
        db.create_all()
        print('Database reset completed.')

    @app.cli.command('seed-demo')
    def seed_demo_command():
        """Seed demo faculty, classrooms, subjects, and batches for testing."""
        from models import Faculty, Classroom, Subject, Batch, Department, Semester
        dept = Department.query.filter_by(code='CSE').first()
        sem = Semester.query.filter_by(is_active=True).first()
        if not dept or not sem:
            print('Run init-db first.')
            return

        if Faculty.query.count() == 0:
            for i, name in enumerate(['Dr. Sharma', 'Prof. Patel', 'Dr. Kumar'], 1):
                db.session.add(Faculty(
                    name=name, email=f'faculty{i}@edu.in', department_id=dept.id,
                    max_hours_per_day=6, max_hours_per_week=24,
                ))

        if Classroom.query.count() == 0:
            for i, cap in enumerate([60, 80, 100], 1):
                db.session.add(Classroom(
                    name=f'Room-{i}', capacity=cap, department_id=dept.id, is_available=True,
                ))

        db.session.flush()
        faculty_list = Faculty.query.all()
        if Subject.query.filter_by(semester_id=sem.id).count() == 0 and faculty_list:
            subjects_data = [
                ('Data Structures', 'CS201', 3, 0),
                ('Database Systems', 'CS301', 3, 0),
                ('Operating Systems', 'CS401', 4, 0),
            ]
            for idx, (name, code, hrs, lab) in enumerate(subjects_data):
                db.session.add(Subject(
                    name=name, code=code, semester_id=sem.id,
                    theory_hours_per_week=hrs, lab_hours_per_week=lab,
                    faculty_id=faculty_list[idx % len(faculty_list)].id,
                ))

        if Batch.query.filter_by(semester_id=sem.id).count() == 0:
            db.session.add(Batch(name='CSE-A', student_count=60, semester_id=sem.id, department_id=dept.id))
            db.session.add(Batch(name='CSE-B', student_count=55, semester_id=sem.id, department_id=dept.id))

        db.session.commit()
        print('Demo data seeded successfully.')

    return app


app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5500))
    debug = os.environ.get('FLASK_ENV', 'development') == 'development'
    print(f'Starting Smart Timetable Scheduler on http://127.0.0.1:{port}')
    app.run(host='0.0.0.0', port=port, debug=debug, threaded=True)
