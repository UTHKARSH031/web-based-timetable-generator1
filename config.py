import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _require_env(key, default=None, required_in_production=True):
    value = os.environ.get(key, default)
    if required_in_production and os.environ.get('FLASK_ENV') == 'production' and not value:
        raise RuntimeError(f'{key} environment variable must be set in production')
    return value


class Config:
    SECRET_KEY = _require_env('SECRET_KEY', 'dev-only-change-me-in-production')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///timetable_scheduler.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False

    JWT_SECRET_KEY = _require_env('JWT_SECRET_KEY', 'dev-jwt-change-me-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=int(os.environ.get('JWT_EXPIRE_HOURS', 8)))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=int(os.environ.get('JWT_REFRESH_DAYS', 30)))
    JWT_ALGORITHM = 'HS256'

    DEBUG = os.environ.get('DEBUG', 'False').lower() == 'true'
    TESTING = False

    GA_POPULATION_SIZE = int(os.environ.get('GA_POPULATION_SIZE', 20))
    GA_GENERATIONS = int(os.environ.get('GA_GENERATIONS', 30))
    GA_MUTATION_RATE = float(os.environ.get('GA_MUTATION_RATE', 0.1))
    GA_CROSSOVER_RATE = float(os.environ.get('GA_CROSSOVER_RATE', 0.8))
    GA_TOURNAMENT_SIZE = int(os.environ.get('GA_TOURNAMENT_SIZE', 3))
    GA_ELITE_SIZE = int(os.environ.get('GA_ELITE_SIZE', 5))

    WORKING_DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']

    TIME_SLOTS = [
        ('09:00', '10:00'),
        ('10:00', '11:00'),
        ('11:00', '12:00'),
        ('14:00', '15:00'),
        ('15:00', '16:00'),
        ('16:00', '17:00'),
        ('17:00', '18:00'),
    ]

    LAB_TIME_SLOTS = [
        ('09:00', '12:00'),
        ('10:00', '12:00'),
        ('14:00', '17:00'),
        ('15:00', '17:00'),
        ('09:00', '11:00'),
        ('14:00', '16:00'),
    ]

    MAX_CLASSES_PER_DAY = int(os.environ.get('MAX_CLASSES_PER_DAY', 8))
    MAX_CONTINUOUS_CLASSES = int(os.environ.get('MAX_CONTINUOUS_CLASSES', 3))
    MIN_BREAK_BETWEEN_CLASSES = int(os.environ.get('MIN_BREAK_BETWEEN_CLASSES', 0))

    DEFAULT_MAX_FACULTY_HOURS_PER_DAY = int(os.environ.get('DEFAULT_MAX_FACULTY_HOURS_PER_DAY', 6))
    DEFAULT_MAX_FACULTY_HOURS_PER_WEEK = int(os.environ.get('DEFAULT_MAX_FACULTY_HOURS_PER_WEEK', 30))
    DEFAULT_FACULTY_LEAVES_PER_MONTH = float(os.environ.get('DEFAULT_FACULTY_LEAVES_PER_MONTH', 2.0))

    MIN_CLASSROOM_UTILIZATION = float(os.environ.get('MIN_CLASSROOM_UTILIZATION', 0.6))
    MAX_CLASSROOM_UTILIZATION = float(os.environ.get('MAX_CLASSROOM_UTILIZATION', 0.85))
    MIN_LAB_UTILIZATION = float(os.environ.get('MIN_LAB_UTILIZATION', 0.5))
    MAX_LAB_UTILIZATION = float(os.environ.get('MAX_LAB_UTILIZATION', 0.75))

    DEFAULT_LAB_DURATION_MINUTES = int(os.environ.get('DEFAULT_LAB_DURATION_MINUTES', 120))
    DEFAULT_LAB_SETUP_TIME = int(os.environ.get('DEFAULT_LAB_SETUP_TIME', 15))
    DEFAULT_LAB_CLEANUP_TIME = int(os.environ.get('DEFAULT_LAB_CLEANUP_TIME', 15))
    MAX_LAB_GROUP_SIZE = int(os.environ.get('MAX_LAB_GROUP_SIZE', 25))

    MORNING_SHIFT_START = '09:00'
    MORNING_SHIFT_END = '14:00'
    EVENING_SHIFT_START = '14:00'
    EVENING_SHIFT_END = '18:00'

    OPTIMIZATION_WEIGHTS = {
        'room_conflicts': 200,
        'faculty_conflicts': 200,
        'batch_conflicts': 200,
        'lab_conflicts': 180,
        'capacity_violations': 160,
        'shift_violations': 140,
        'max_classes_per_day': 120,
        'faculty_availability_violations': 150,
        'special_class_violations': 300,
        'lab_duration_violations': 100,
        'lab_equipment_conflicts': 120,
        'lab_safety_violations': 140,
        'technician_availability': 80,
        'classroom_utilization': 50,
        'lab_utilization': 60,
        'faculty_load_balance': 40,
        'elective_sync_violations': 70,
        'interdisciplinary_bonus': 30,
        'continuous_slot_bonus': 20,
    }

    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@timetable-scheduler.edu')

    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = False


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = _require_env('DATABASE_URL')


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}


def get_config_by_name(config_name):
    return config.get(config_name, config['default'])
