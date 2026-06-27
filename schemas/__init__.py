from marshmallow import Schema, fields, validate, ValidationError


class LoginSchema(Schema):
    username = fields.Str(required=True, validate=validate.Length(min=2, max=80))
    password = fields.Str(required=True, validate=validate.Length(min=4, max=128))


class DepartmentSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    code = fields.Str(required=True, validate=validate.Length(min=2, max=10))
    shift_preference = fields.Str(load_default='both')
    max_classes_per_day = fields.Int(load_default=8, validate=validate.Range(min=1, max=12))
    lab_duration_multiplier = fields.Float(load_default=2.0)


class SemesterSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=2, max=50))
    year = fields.Int(required=True, validate=validate.Range(min=2000, max=2100))
    is_active = fields.Bool(load_default=True)
    program_type = fields.Str(load_default='UG')
    start_date = fields.Date(allow_none=True)
    end_date = fields.Date(allow_none=True)


class FacultySchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    email = fields.Email(allow_none=True)
    employee_id = fields.Str(allow_none=True)
    department_id = fields.Int(allow_none=True)
    designation = fields.Str(load_default='Assistant Professor')
    max_hours_per_day = fields.Int(load_default=6, validate=validate.Range(min=1, max=12))
    max_hours_per_week = fields.Int(load_default=30, validate=validate.Range(min=1, max=60))
    preferred_shift = fields.Str(load_default='both')
    specialization = fields.Str(allow_none=True)
    is_visiting = fields.Bool(load_default=False)
    can_teach_labs = fields.Bool(load_default=True)


class ClassroomSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    capacity = fields.Int(required=True, validate=validate.Range(min=1, max=500))
    room_type = fields.Str(load_default='lecture')
    department_id = fields.Int(allow_none=True)
    shift_availability = fields.Str(load_default='both')
    is_available = fields.Bool(load_default=True)


class SubjectSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    code = fields.Str(required=True, validate=validate.Length(min=2, max=20))
    semester_id = fields.Int(required=True)
    theory_hours_per_week = fields.Int(load_default=3, validate=validate.Range(min=0, max=20))
    lab_hours_per_week = fields.Int(load_default=0, validate=validate.Range(min=0, max=20))
    faculty_id = fields.Int(allow_none=True)
    subject_type = fields.Str(load_default='theory')


class BatchSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    student_count = fields.Int(required=True, validate=validate.Range(min=1, max=500))
    semester_id = fields.Int(required=True)
    department_id = fields.Int(allow_none=True)
    shift = fields.Str(load_default='morning')
    max_classes_per_day = fields.Int(load_default=6, validate=validate.Range(min=1, max=12))


class GenerateTimetableSchema(Schema):
    semester_id = fields.Int(required=True)
    num_alternatives = fields.Int(load_default=1, validate=validate.Range(min=1, max=5))
    use_cp_sat = fields.Bool(load_default=True)


def validate_request(schema_class, data):
    schema = schema_class()
    try:
        return schema.load(data or {})
    except ValidationError as err:
        raise ValueError(err.messages)
