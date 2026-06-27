import pytest
from datetime import datetime


@pytest.fixture
def sample_schedule():
    return [
        {
            'subject_id': 1, 'batch_id': 1, 'faculty_id': 1,
            'venue_id': 1, 'venue_type': 'classroom',
            'day': 'Monday', 'start_time': '09:00', 'end_time': '10:00',
            'shift': 'morning', 'class_type': 'theory',
        },
        {
            'subject_id': 2, 'batch_id': 2, 'faculty_id': 2,
            'venue_id': 2, 'venue_type': 'classroom',
            'day': 'Monday', 'start_time': '09:00', 'end_time': '10:00',
            'shift': 'morning', 'class_type': 'theory',
        },
    ]


def test_no_room_conflicts_clean(sample_schedule):
    from scheduler_engine import AdvancedTimetableOptimizer
    optimizer = AdvancedTimetableOptimizer.__new__(AdvancedTimetableOptimizer)
    optimizer.batches = []
    optimizer.classrooms = []
    optimizer.laboratories = []
    assert optimizer.check_room_conflicts(sample_schedule) == 0


def test_room_conflict_detected(sample_schedule):
    from scheduler_engine import AdvancedTimetableOptimizer
    optimizer = AdvancedTimetableOptimizer.__new__(AdvancedTimetableOptimizer)
    optimizer.batches = []
    optimizer.classrooms = []
    optimizer.laboratories = []
    conflict_schedule = sample_schedule + [{
        'subject_id': 3, 'batch_id': 3, 'faculty_id': 3,
        'venue_id': 1, 'venue_type': 'classroom',
        'day': 'Monday', 'start_time': '09:00', 'end_time': '10:00',
    }]
    assert optimizer.check_room_conflicts(conflict_schedule) == 1


def test_faculty_conflict_detected():
    from scheduler_engine import AdvancedTimetableOptimizer
    optimizer = AdvancedTimetableOptimizer.__new__(AdvancedTimetableOptimizer)
    schedule = [
        {'faculty_id': 1, 'batch_id': 1, 'venue_id': 1, 'day': 'Tuesday', 'start_time': '10:00'},
        {'faculty_id': 1, 'batch_id': 2, 'venue_id': 2, 'day': 'Tuesday', 'start_time': '10:00'},
    ]
    assert optimizer.check_faculty_conflicts(schedule) == 1
