import io
from datetime import datetime

from models import Timetable, ScheduleEntry


class ExportService:
    @staticmethod
    def timetable_to_pdf_bytes(timetable_id):
        try:
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet
        except ImportError:
            raise RuntimeError('reportlab is required for PDF export')

        timetable = Timetable.query.get_or_404(timetable_id)
        entries = ScheduleEntry.query.filter_by(timetable_id=timetable_id).order_by(
            ScheduleEntry.day_of_week, ScheduleEntry.start_time
        ).all()

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f'<b>{timetable.name}</b>', styles['Title']),
            Paragraph(f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}', styles['Normal']),
            Spacer(1, 12),
        ]

        days = {1: 'Mon', 2: 'Tue', 3: 'Wed', 4: 'Thu', 5: 'Fri', 6: 'Sat', 7: 'Sun'}
        table_data = [['Day', 'Time', 'Subject', 'Faculty', 'Batch', 'Venue', 'Type']]
        for entry in entries:
            table_data.append([
                days.get(entry.day_of_week, str(entry.day_of_week)),
                f'{entry.start_time}-{entry.end_time}',
                entry.subject.code if entry.subject else '',
                entry.faculty.name if entry.faculty else '',
                entry.batch.name if entry.batch else '',
                entry.classroom.name if entry.classroom else (entry.laboratory.name if entry.laboratory else ''),
                entry.class_type,
            ])

        table = Table(table_data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f1f5f9')]),
        ]))
        elements.append(table)
        doc.build(elements)
        buffer.seek(0)
        return buffer, f'timetable_{timetable_id}.pdf'

    @staticmethod
    def timetable_to_csv_bytes(timetable_id):
        import csv
        timetable = Timetable.query.get_or_404(timetable_id)
        entries = ScheduleEntry.query.filter_by(timetable_id=timetable_id).order_by(
            ScheduleEntry.day_of_week, ScheduleEntry.start_time
        ).all()

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(['Day', 'Start', 'End', 'Subject', 'Faculty', 'Batch', 'Venue', 'Type'])
        days = {1: 'Monday', 2: 'Tuesday', 3: 'Wednesday', 4: 'Thursday', 5: 'Friday'}
        for entry in entries:
            writer.writerow([
                days.get(entry.day_of_week, entry.day_of_week),
                entry.start_time,
                entry.end_time,
                entry.subject.code if entry.subject else '',
                entry.faculty.name if entry.faculty else '',
                entry.batch.name if entry.batch else '',
                entry.classroom.name if entry.classroom else (entry.laboratory.name if entry.laboratory else ''),
                entry.class_type,
            ])
        buffer.seek(0)
        return io.BytesIO(buffer.getvalue().encode('utf-8')), f'timetable_{timetable_id}.csv'
