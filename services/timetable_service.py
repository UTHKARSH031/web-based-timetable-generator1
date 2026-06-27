import json
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from models import Timetable, ScheduleEntry, ScheduleConflict
from scheduler_engine import AdvancedTimetableOptimizer

class TimetableService:
    @staticmethod
    def generate_timetables(semester_id, num_alternatives=1, user_id=None):
        optimizer = AdvancedTimetableOptimizer(semester_id)
        solutions = optimizer.generate_multiple_optimized_solutions(num_alternatives)
        options = []
        for i, sol_data in enumerate(solutions):
            timetable = Timetable(
                name=f"Timetable Option {i + 1}",
                semester_id=semester_id,
                status='draft',
                created_by=user_id
            )
            db.session.add(timetable)
            db.session.flush()
            for entry in sol_data['schedule']:
                db.session.add(ScheduleEntry(
                    timetable_id=timetable.id,
                    subject_id=entry['subject_id'],
                    faculty_id=entry['faculty_id'],
                    classroom_id=entry['venue_id'] if entry.get('venue_type') == 'classroom' else None,
                    laboratory_id=entry['venue_id'] if entry.get('venue_type') == 'laboratory' else None,
                    batch_id=entry['batch_id'],
                    day_of_week=TimetableService.day_to_number(entry['day']),
                    start_time=datetime.strptime(entry['start_time'], '%H:%M').time(),
                    end_time=datetime.strptime(entry['end_time'], '%H:%M').time(),
                    is_fixed=entry.get('is_fixed', False),
                    shift=entry.get('shift', 'morning')
                ))
            for conflict_data in sol_data['conflicts']:
                db.session.add(ScheduleConflict(
                    timetable_id=timetable.id,
                    conflict_type=conflict_data.get('type', 'unknown'),
                    severity='high',
                    description=json.dumps(conflict_data),
                    suggested_solution=json.dumps([])
                ))
            options.append({
                'id': timetable.id,
                'name': timetable.name,
                'status': timetable.status
            })
        db.session.commit()
        return options

    @staticmethod
    def day_to_number(day_name):
        days = {'Monday': 1, 'Tuesday': 2, 'Wednesday': 3, 'Thursday': 4, 'Friday': 5}
        return days.get(day_name, 1)