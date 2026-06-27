import random
import numpy as np
from datetime import datetime, time, timedelta
from ortools.sat.python import cp_model
from extensions import db
from models import (
    Classroom, Laboratory, Faculty, Subject, Batch, Elective,
    SpecialClass, FacultyAvailability, FacultyLeave, LabSession,
)
from config import Config
import json

class AdvancedTimetableOptimizer:
    """Advanced Timetable Optimizer addressing all PDF constraints"""
    
    def __init__(self, semester_id):
        self.semester_id = semester_id
        self.load_data()
        self.initialize_parameters()
        self.conflicts = []
        self.lab_scheduling_rules = self.load_lab_rules()
    
    def load_data(self):
        """Load all required data with lab support"""
        self.classrooms = Classroom.query.filter_by(is_available=True).all()  # PDF parameter
        self.laboratories = Laboratory.query.filter_by(is_available=True).all()
        self.faculty = Faculty.query.all()  # PDF parameter
        self.subjects = Subject.query.filter_by(semester_id=self.semester_id).all()  # PDF parameter
        self.batches = Batch.query.filter_by(semester_id=self.semester_id).all()  # PDF parameter
        self.electives = Elective.query.join(Subject).filter(Subject.semester_id == self.semester_id).all()
        self.special_classes = SpecialClass.query.join(Subject).filter(Subject.semester_id == self.semester_id).all()  # PDF fixed slots
        self.faculty_availability = FacultyAvailability.query.all()
        self.faculty_leaves = FacultyLeave.query.filter(
            FacultyLeave.start_date <= datetime.now().date(),
            FacultyLeave.end_date >= datetime.now().date(),
            FacultyLeave.is_approved == True
        ).all()  # PDF leaves constraint
        self.lab_sessions = LabSession.query.join(Subject).filter(Subject.semester_id == self.semester_id).all()
        
        # Create lookup dictionaries
        self.faculty_availability_map = {}
        for avail in self.faculty_availability:
            if avail.faculty_id not in self.faculty_availability_map:
                self.faculty_availability_map[avail.faculty_id] = []
            self.faculty_availability_map[avail.faculty_id].append(avail)
        
        self.faculty_leaves_map = {}
        for leave in self.faculty_leaves:
            if leave.faculty_id not in self.faculty_leaves_map:
                self.faculty_leaves_map[leave.faculty_id] = []
            self.faculty_leaves_map[leave.faculty_id].append(leave)
        
        self.time_slots = Config.TIME_SLOTS
        self.working_days = Config.WORKING_DAYS
    
    def load_lab_rules(self):
        """Load laboratory-specific scheduling rules"""
        return {
            'min_lab_duration': Config.DEFAULT_LAB_DURATION_MINUTES,
            'setup_buffer': Config.DEFAULT_LAB_SETUP_TIME,
            'max_consecutive_lab_hours': 4,
            'lab_group_size_limit': Config.MAX_LAB_GROUP_SIZE,
            'requires_technician_subjects': ['engineering', 'chemistry', 'physics'],
            'preferred_lab_timings': {
                'computer': ['morning', 'evening'],
                'chemistry': ['morning'],
                'physics': ['morning', 'afternoon'],
                'biology': ['morning']
            }
        }
    
    def initialize_parameters(self):
        """Initialize enhanced parameters based on PDF constraints"""
        self.population_size = Config.GA_POPULATION_SIZE
        self.generations = Config.GA_GENERATIONS
        self.mutation_rate = Config.GA_MUTATION_RATE
        self.crossover_rate = Config.GA_CROSSOVER_RATE
        
        # Use optimization weights from config
        self.weights = Config.OPTIMIZATION_WEIGHTS
    
    def create_comprehensive_schedule(self):
        """Create schedule with all PDF constraints and lab support"""
        schedule = []
        
        # Step 1: Schedule all special/fixed classes first (PDF requirement)
        print("Scheduling special/fixed classes...")
        for special in self.special_classes:
            venue = self.get_suitable_venue(special.subject, special.batch)
            if venue:
                schedule.append({
                    'subject_id': special.subject_id,
                    'batch_id': special.batch_id,
                    'faculty_id': special.subject.faculty_id,
                    'venue_id': venue['id'],
                    'venue_type': venue['type'],
                    'day': self.convert_day_number_to_name(special.day_of_week),
                    'start_time': special.start_time.strftime('%H:%M'),
                    'end_time': special.end_time.strftime('%H:%M'),
                    'is_fixed': True,  # PDF constraint
                    'shift': self.get_time_shift(special.start_time),
                    'class_type': special.class_type,
                    'priority': special.priority
                })
        
        # Step 2: Schedule laboratory sessions
        print("Scheduling laboratory sessions...")
        lab_schedule = self.schedule_lab_sessions()
        schedule.extend(lab_schedule)
        
        # Step 3: Schedule electives (synchronized across batches)
        print("Scheduling elective subjects...")
        elective_schedule = self.schedule_electives_advanced()
        schedule.extend(elective_schedule)
        
        # Step 4: Schedule regular theory classes
        print("Scheduling regular theory classes...")
        theory_schedule = self.schedule_theory_classes(schedule)
        schedule.extend(theory_schedule)
        
        # Step 5: Validate and adjust for max classes per day constraint (PDF)
        schedule = self.enforce_max_classes_per_day(schedule)
        
        return schedule
    
    def enforce_max_classes_per_day(self, schedule):
        """Enforce maximum classes per day constraint from PDF"""
        adjusted_schedule = []
        batch_daily_count = {}
        
        # Sort schedule by priority (fixed classes first)
        schedule.sort(key=lambda x: (not x.get('is_fixed', False), x.get('priority', 99)))
        
        for entry in schedule:
            batch_id = entry['batch_id']
            day = entry['day']
            
            # Initialize tracking
            if batch_id not in batch_daily_count:
                batch_daily_count[batch_id] = {}
            if day not in batch_daily_count[batch_id]:
                batch_daily_count[batch_id][day] = 0
            
            batch = next((b for b in self.batches if b.id == batch_id), None)
            max_classes = batch.max_classes_per_day if batch else Config.MAX_CLASSES_PER_DAY  # PDF constraint
            
            # Check if adding this class would exceed the limit
            if batch_daily_count[batch_id][day] < max_classes:
                adjusted_schedule.append(entry)
                batch_daily_count[batch_id][day] += 1
            elif entry.get('is_fixed', False):
                # Fixed classes must be scheduled regardless (PDF requirement)
                adjusted_schedule.append(entry)
                batch_daily_count[batch_id][day] += 1
                self.conflicts.append({
                    'type': 'max_classes_exceeded',
                    'batch_id': batch_id,
                    'day': day,
                    'count': batch_daily_count[batch_id][day],
                    'limit': max_classes,
                    'reason': 'Fixed class caused limit exceeded'
                })
            else:
                # Try to reschedule to another day
                rescheduled = self.reschedule_to_different_day(entry, batch_daily_count, max_classes)
                if rescheduled:
                    adjusted_schedule.append(rescheduled)
                    batch_daily_count[batch_id][rescheduled['day']] += 1
                else:
                    self.conflicts.append({
                        'type': 'max_classes_exceeded',
                        'subject': entry.get('subject_id'),
                        'batch_id': batch_id,
                        'day': day,
                        'reason': 'Could not reschedule within daily limit'
                    })
        
        return adjusted_schedule
    
    def calculate_comprehensive_fitness(self, schedule):
        """Enhanced fitness calculation with all PDF constraints and lab support"""
        fitness_score = 1000.0  # Start with higher base score
        
        # Hard constraints from PDF
        fitness_score -= self.check_room_conflicts(schedule) * self.weights['room_conflicts']
        fitness_score -= self.check_faculty_conflicts(schedule) * self.weights['faculty_conflicts'] 
        fitness_score -= self.check_batch_conflicts(schedule) * self.weights['batch_conflicts']
        fitness_score -= self.check_capacity_violations(schedule) * self.weights['capacity_violations']
        fitness_score -= self.check_shift_violations(schedule) * self.weights['shift_violations']
        fitness_score -= self.check_max_classes_per_day_violations(schedule) * self.weights['max_classes_per_day']
        fitness_score -= self.check_faculty_availability_violations(schedule) * self.weights['faculty_availability_violations']
        fitness_score -= self.check_special_class_violations(schedule) * self.weights['special_class_violations']
        
        # Lab-specific constraints
        fitness_score -= self.check_lab_conflicts(schedule) * self.weights['lab_conflicts']
        fitness_score -= self.check_lab_duration_violations(schedule) * self.weights['lab_duration_violations']
        
        # Elective constraints
        fitness_score -= self.check_elective_sync_violations(schedule) * self.weights['elective_sync_violations']
        
        # Optimization goals from PDF
        fitness_score += self.calculate_classroom_utilization_score(schedule) * self.weights['classroom_utilization']
        fitness_score += self.calculate_lab_utilization_score(schedule) * self.weights['lab_utilization']
        fitness_score += self.calculate_faculty_load_balance_score(schedule) * self.weights['faculty_load_balance']
        
        return max(0, fitness_score)
    
    def check_max_classes_per_day_violations(self, schedule):
        """Check violations of maximum classes per day constraint from PDF"""
        violations = 0
        batch_daily_count = {}
        
        for entry in schedule:
            batch_id = entry['batch_id']
            day = entry['day']
            
            if batch_id not in batch_daily_count:
                batch_daily_count[batch_id] = {}
            if day not in batch_daily_count[batch_id]:
                batch_daily_count[batch_id][day] = 0
            
            batch_daily_count[batch_id][day] += 1
        
        for batch_id, daily_counts in batch_daily_count.items():
            batch = next((b for b in self.batches if b.id == batch_id), None)
            max_classes = batch.max_classes_per_day if batch else Config.MAX_CLASSES_PER_DAY
            
            for day, count in daily_counts.items():
                if count > max_classes:
                    violations += (count - max_classes)
        
        return violations
    
    def calculate_classroom_utilization_score(self, schedule):
        """Calculate classroom utilization score (PDF requirement - maximize utilization)"""
        room_usage = {}
        total_slots = len(self.working_days) * len(self.time_slots)
        
        for entry in schedule:
            if entry.get('venue_type') == 'classroom':
                room_id = entry['venue_id']
                if room_id not in room_usage:
                    room_usage[room_id] = 0
                room_usage[room_id] += 1
        
        if not room_usage:
            return 0
        
        total_rooms = len(self.classrooms)
        total_possible_usage = total_rooms * total_slots
        actual_usage = sum(room_usage.values())
        utilization_rate = actual_usage / total_possible_usage if total_possible_usage > 0 else 0
        
        # Optimal utilization based on config
        min_util = Config.MIN_CLASSROOM_UTILIZATION
        max_util = Config.MAX_CLASSROOM_UTILIZATION
        
        if min_util <= utilization_rate <= max_util:
            return 20
        elif min_util * 0.8 <= utilization_rate <= max_util * 1.1:
            return 15
        else:
            return 5
    
    def calculate_faculty_load_balance_score(self, schedule):
        """Calculate faculty workload balance score (PDF requirement - minimize workload)"""
        faculty_hours = {}
        faculty_daily_hours = {}
        
        for entry in schedule:
            faculty_id = entry['faculty_id']
            day = entry['day']
            
            # Calculate session duration
            start_time = datetime.strptime(entry['start_time'], '%H:%M')
            end_time = datetime.strptime(entry['end_time'], '%H:%M')
            duration_hours = (end_time - start_time).seconds / 3600
            
            # Track total weekly hours
            if faculty_id not in faculty_hours:
                faculty_hours[faculty_id] = 0
            faculty_hours[faculty_id] += duration_hours
            
            # Track daily hours
            if faculty_id not in faculty_daily_hours:
                faculty_daily_hours[faculty_id] = {}
            if day not in faculty_daily_hours[faculty_id]:
                faculty_daily_hours[faculty_id][day] = 0
            faculty_daily_hours[faculty_id][day] += duration_hours
        
        violations = 0
        balance_score = 0
        
        for faculty_id, weekly_hours in faculty_hours.items():
            faculty = next((f for f in self.faculty if f.id == faculty_id), None)
            if not faculty:
                continue
            
            # Check weekly hour limits (PDF constraint)
            if weekly_hours > faculty.max_hours_per_week:
                violations += (weekly_hours - faculty.max_hours_per_week)
            
            # Check daily hour limits (PDF constraint)
            for day, daily_hours in faculty_daily_hours.get(faculty_id, {}).items():
                if daily_hours > faculty.max_hours_per_day:
                    violations += (daily_hours - faculty.max_hours_per_day)
        
        # Calculate balance (lower standard deviation is better)
        if faculty_hours:
            hours_list = list(faculty_hours.values())
            avg_hours = sum(hours_list) / len(hours_list)
            variance = sum((h - avg_hours) ** 2 for h in hours_list) / len(hours_list)
            std_dev = variance ** 0.5
            
            # Lower standard deviation gets higher score
            if std_dev < 2:
                balance_score = 20
            elif std_dev < 4:
                balance_score = 15
            elif std_dev < 6:
                balance_score = 10
            else:
                balance_score = 5
        
        return balance_score - violations
    
    def optimize_with_comprehensive_constraints(self):
        """Primary optimization using CP-SAT, with GA refinement fallback."""
        print(f"Starting CP-SAT optimization for semester {self.semester_id}")
        print(f"Subjects: {len(self.subjects)}, Batches: {len(self.batches)}")

        cp_schedule = self.solve_with_cp_sat()
        if cp_schedule:
            fitness = self.calculate_comprehensive_fitness(cp_schedule)
            print(f"CP-SAT schedule: {len(cp_schedule)} entries, fitness={fitness:.2f}")
            if fitness >= 700:
                return cp_schedule, fitness

        print("CP-SAT incomplete or low fitness; running greedy + GA refinement...")
        schedule = self.create_comprehensive_schedule()
        best_individual = schedule
        best_fitness = self.calculate_comprehensive_fitness(schedule)

        population = [self.create_comprehensive_schedule() for _ in range(min(self.population_size, 10))]
        population[0] = schedule

        for generation in range(min(self.generations, 20)):
            fitness_scores = [self.calculate_comprehensive_fitness(ind) for ind in population]
            current_best = max(fitness_scores) if fitness_scores else 0
            if current_best > best_fitness:
                best_fitness = current_best
                best_individual = population[fitness_scores.index(current_best)].copy()

            if generation % 5 == 0:
                print(f"GA generation {generation}: best={current_best:.2f}")

            if current_best >= 900:
                break

            new_population = []
            elite_count = max(1, len(population) // 5)
            elite_indices = np.argsort(fitness_scores)[-elite_count:]
            for idx in elite_indices:
                new_population.append(population[idx].copy())

            while len(new_population) < len(population):
                p1 = self.tournament_selection(population, fitness_scores)
                p2 = self.tournament_selection(population, fitness_scores)
                o1, o2 = self.enhanced_crossover(p1, p2)
                new_population.extend([self.comprehensive_mutation(o1), self.comprehensive_mutation(o2)])

            population = new_population[:len(population)]

        print(f"Optimization completed. Best fitness: {best_fitness:.2f}")
        return best_individual, best_fitness

    def solve_with_cp_sat(self):
        """Build a feasible schedule using OR-Tools CP-SAT."""
        if not self.subjects or not self.batches or not self.classrooms:
            return []

        model = cp_model.CpModel()
        teaching_slots = list(enumerate(self.time_slots))
        days = list(enumerate(self.working_days))

        sessions = []
        for batch in self.batches:
            for subject in self.subjects:
                hours = subject.theory_hours_per_week or 0
                if hours <= 0 or not subject.faculty_id:
                    continue
                for _ in range(hours):
                    sessions.append({'subject': subject, 'batch': batch})

        if not sessions:
            base = []
            base.extend(self._schedule_special_classes())
            base.extend(self.schedule_lab_sessions())
            return base

        occupied = self._build_occupancy_map([])
        vars_map = {}

        for s_idx, session in enumerate(sessions):
            subject = session['subject']
            batch = session['batch']
            for day_idx, day_name in days:
                for slot_idx, (start, end) in teaching_slots:
                    if not self._is_slot_feasible(subject, batch, day_name, start, end, occupied, session_type='theory'):
                        continue
                    for room in self.classrooms:
                        if room.capacity < batch.student_count:
                            continue
                        key = (s_idx, day_idx, slot_idx, room.id)
                        vars_map[key] = model.NewBoolVar(f's{s_idx}_d{day_idx}_t{slot_idx}_r{room.id}')

        if not vars_map:
            return self.create_comprehensive_schedule()

        for s_idx in range(len(sessions)):
            session_vars = [v for (si, _, _, _), v in vars_map.items() if si == s_idx]
            if session_vars:
                model.Add(sum(session_vars) == 1)
            else:
                return []

        for day_idx, _ in days:
            for slot_idx, _ in teaching_slots:
                for room in self.classrooms:
                    slot_vars = [v for (si, d, t, r), v in vars_map.items()
                                 if d == day_idx and t == slot_idx and r == room.id]
                    if slot_vars:
                        model.Add(sum(slot_vars) <= 1)

        faculty_slot_vars = {}
        for (s_idx, day_idx, slot_idx, room_id), var in vars_map.items():
            faculty_id = sessions[s_idx]['subject'].faculty_id
            fkey = (faculty_id, day_idx, slot_idx)
            faculty_slot_vars.setdefault(fkey, []).append(var)
        for fvars in faculty_slot_vars.values():
            if len(fvars) > 1:
                model.Add(sum(fvars) <= 1)

        batch_slot_vars = {}
        for (s_idx, day_idx, slot_idx, room_id), var in vars_map.items():
            batch_id = sessions[s_idx]['batch'].id
            bkey = (batch_id, day_idx, slot_idx)
            batch_slot_vars.setdefault(bkey, []).append(var)
        for bvars in batch_slot_vars.values():
            if len(bvars) > 1:
                model.Add(sum(bvars) <= 1)

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 30.0
        status = solver.Solve(model)

        schedule = self._schedule_special_classes()
        schedule.extend(self.schedule_lab_sessions())

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            schedule.extend(self.schedule_theory_classes_greedy(schedule))
            return schedule

        for (s_idx, day_idx, slot_idx, room_id), var in vars_map.items():
            if solver.Value(var) != 1:
                continue
            session = sessions[s_idx]
            subject = session['subject']
            batch = session['batch']
            day_name = self.working_days[day_idx]
            start, end = self.time_slots[slot_idx]
            schedule.append({
                'subject_id': subject.id,
                'batch_id': batch.id,
                'faculty_id': subject.faculty_id,
                'venue_id': room_id,
                'venue_type': 'classroom',
                'day': day_name,
                'start_time': start,
                'end_time': end,
                'is_fixed': False,
                'shift': self.get_time_shift_from_str(start),
                'class_type': 'theory',
                'priority': 5,
            })

        schedule.extend(self.schedule_electives_advanced())
        return self.enforce_max_classes_per_day(schedule)
    
    def generate_multiple_optimized_solutions(self, num_solutions=3):
        """Generate multiple solution alternatives as required by PDF"""
        solutions = []
        
        for i in range(num_solutions):
            print(f"\n=== Generating Solution {i+1}/{num_solutions} ===")
            
            # Vary parameters slightly for diversity
            original_mutation_rate = self.mutation_rate
            original_population_size = self.population_size
            
            # Introduce variation
            self.mutation_rate = original_mutation_rate + (i * 0.02)
            self.population_size = original_population_size + (i * 5)
            
            # Generate solution
            solution, fitness = self.optimize_with_comprehensive_constraints()
            
            # Calculate additional metrics for PDF requirements
            metrics = self.calculate_solution_metrics(solution)
            
            solutions.append({
                'schedule': solution,
                'fitness': fitness,
                'metrics': metrics,
                'conflicts': self.conflicts.copy()
            })
            
            # Reset parameters
            self.mutation_rate = original_mutation_rate
            self.population_size = original_population_size
            self.conflicts = []  # Reset conflicts for next solution
        
        # Sort solutions by fitness (best first) - PDF requirement for multiple options
        solutions.sort(key=lambda x: x['fitness'], reverse=True)
        
        return solutions
    
    def calculate_solution_metrics(self, schedule):
        """Calculate comprehensive metrics for PDF reporting"""
        metrics = {
            'total_classes_scheduled': len(schedule),
            'theory_classes': len([s for s in schedule if s.get('class_type') == 'theory']),
            'lab_classes': len([s for s in schedule if s.get('class_type') == 'lab']),
            'elective_classes': len([s for s in schedule if s.get('is_elective', False)]),
            'fixed_classes': len([s for s in schedule if s.get('is_fixed', False)]),
            'classroom_utilization': 0,
            'lab_utilization': 0,
            'faculty_load_balance': 0,
            'max_classes_per_day_violations': 0,
            'conflict_summary': {}
        }
        
        # Calculate utilization rates
        classroom_usage = len([s for s in schedule if s.get('venue_type') == 'classroom'])
        lab_usage = len([s for s in schedule if s.get('venue_type') == 'laboratory'])
        
        total_classroom_slots = len(self.classrooms) * len(self.working_days) * len(self.time_slots)
        total_lab_slots = len(self.laboratories) * len(self.working_days) * len(self.time_slots)
        
        metrics['classroom_utilization'] = (classroom_usage / total_classroom_slots * 100) if total_classroom_slots > 0 else 0
        metrics['lab_utilization'] = (lab_usage / total_lab_slots * 100) if total_lab_slots > 0 else 0
        
        # Faculty workload analysis
        faculty_hours = {}
        for entry in schedule:
            faculty_id = entry['faculty_id']
            start_time = datetime.strptime(entry['start_time'], '%H:%M')
            end_time = datetime.strptime(entry['end_time'], '%H:%M')
            duration_hours = (end_time - start_time).seconds / 3600
            
            if faculty_id not in faculty_hours:
                faculty_hours[faculty_id] = 0
            faculty_hours[faculty_id] += duration_hours
        
        if faculty_hours:
            hours_list = list(faculty_hours.values())
            avg_hours = sum(hours_list) / len(hours_list)
            variance = sum((h - avg_hours) ** 2 for h in hours_list) / len(hours_list)
            metrics['faculty_load_balance'] = variance ** 0.5  # Standard deviation
        
        # Conflict summary
        conflict_types = {}
        for conflict in self.conflicts:
            conflict_type = conflict.get('type', 'unknown')
            if conflict_type not in conflict_types:
                conflict_types[conflict_type] = 0
            conflict_types[conflict_type] += 1
        
        metrics['conflict_summary'] = conflict_types
        metrics['total_conflicts'] = len(self.conflicts)
        
        return metrics
    
    # Utility methods (need to implement missing ones)
    def tournament_selection(self, population, fitness_scores, tournament_size=3):
        """Tournament selection for genetic algorithm"""
        tournament_indices = random.sample(range(len(population)), min(tournament_size, len(population)))
        tournament_fitness = [fitness_scores[i] for i in tournament_indices]
        winner_index = tournament_indices[np.argmax(tournament_fitness)]
        return population[winner_index]
    
    def enhanced_crossover(self, parent1, parent2):
        """Enhanced crossover for schedule entries"""
        if random.random() > self.crossover_rate or len(parent1) == 0 or len(parent2) == 0:
            return parent1.copy(), parent2.copy()
        
        crossover_point = random.randint(1, min(len(parent1), len(parent2)) - 1)
        offspring1 = parent1[:crossover_point] + parent2[crossover_point:]
        offspring2 = parent2[:crossover_point] + parent1[crossover_point:]
        
        return offspring1, offspring2
    
    def comprehensive_mutation(self, individual):
        """Comprehensive mutation for schedule entries"""
        if len(individual) == 0:
            return individual
        
        for i in range(len(individual)):
            if random.random() < self.mutation_rate:
                # Skip fixed classes (PDF constraint)
                if individual[i].get('is_fixed', False):
                    continue
                
                # Random mutation type
                mutation_type = random.choice(['day', 'time', 'venue'])
                
                if mutation_type == 'day':
                    individual[i]['day'] = random.choice(self.working_days)
                elif mutation_type == 'time':
                    new_slot = random.choice(self.time_slots)
                    individual[i]['start_time'] = new_slot[0]
                    individual[i]['end_time'] = new_slot[1]
                elif mutation_type == 'venue':
                    # Find alternative venue
                    if individual[i].get('class_type') == 'lab':
                        if self.laboratories:
                            individual[i]['venue_id'] = random.choice(self.laboratories).id
                            individual[i]['venue_type'] = 'laboratory'
                    else:
                        if self.classrooms:
                            individual[i]['venue_id'] = random.choice(self.classrooms).id
                            individual[i]['venue_type'] = 'classroom'
        
        return individual
    
    # Scheduling and validation implementations
    def _schedule_special_classes(self):
        schedule = []
        for special in self.special_classes:
            venue = self.get_suitable_venue(
                special.subject, special.batch, schedule,
                self.convert_day_number_to_name(special.day_of_week),
                special.start_time.strftime('%H:%M'),
            )
            if not venue:
                continue
            schedule.append({
                'subject_id': special.subject_id,
                'batch_id': special.batch_id,
                'faculty_id': special.subject.faculty_id,
                'venue_id': venue['id'],
                'venue_type': venue['type'],
                'day': self.convert_day_number_to_name(special.day_of_week),
                'start_time': special.start_time.strftime('%H:%M'),
                'end_time': special.end_time.strftime('%H:%M'),
                'is_fixed': True,
                'shift': self.get_time_shift(special.start_time),
                'class_type': special.class_type,
                'priority': special.priority,
            })
        return schedule

    def _build_occupancy_map(self, schedule):
        occupied = {'rooms': set(), 'faculty': set(), 'batches': set()}
        for entry in schedule:
            key_room = (entry.get('venue_id'), entry['day'], entry['start_time'])
            occupied['rooms'].add(key_room)
            occupied['faculty'].add((entry['faculty_id'], entry['day'], entry['start_time']))
            occupied['batches'].add((entry['batch_id'], entry['day'], entry['start_time']))
        return occupied

    def _is_slot_feasible(self, subject, batch, day_name, start, end, occupied, session_type='theory'):
        if self._faculty_on_leave(subject.faculty_id):
            return False
        if not self._faculty_available(subject.faculty_id, day_name, start, end):
            return False
        if batch.shift == 'morning' and self.get_time_shift_from_str(start) == 'evening':
            return False
        if batch.shift == 'evening' and self.get_time_shift_from_str(start) == 'morning':
            return False
        return True

    def _faculty_on_leave(self, faculty_id):
        return faculty_id in self.faculty_leaves_map

    def _faculty_available(self, faculty_id, day_name, start, end):
        day_num = self.working_days.index(day_name) + 1 if day_name in self.working_days else 1
        avail_list = self.faculty_availability_map.get(faculty_id, [])
        if not avail_list:
            return True
        start_t = datetime.strptime(start, '%H:%M').time()
        end_t = datetime.strptime(end, '%H:%M').time()
        for avail in avail_list:
            if avail.day_of_week == day_num and avail.available_start <= start_t and avail.available_end >= end_t:
                return True
        return False

    def get_suitable_venue(self, subject, batch, existing_schedule=None, day=None, start_time=None):
        existing_schedule = existing_schedule or []
        occupied_rooms = {
            (e['venue_id'], e['day'], e['start_time'])
            for e in existing_schedule
            if day is None or (e['day'] == day and e['start_time'] == start_time)
        }
        student_count = batch.student_count if batch else subject.max_students

        if subject.lab_hours_per_week > 0 and subject.subject_type in ('lab', 'practical', 'theory+lab'):
            for lab in sorted(self.laboratories, key=lambda r: r.capacity):
                key = (lab.id, day, start_time) if day else None
                if day and key in occupied_rooms:
                    continue
                if lab.capacity >= min(student_count, lab.capacity):
                    return {'id': lab.id, 'type': 'laboratory'}

        for room in sorted(self.classrooms, key=lambda r: r.capacity):
            key = (room.id, day, start_time) if day else None
            if day and key in occupied_rooms:
                continue
            if room.capacity >= student_count:
                return {'id': room.id, 'type': 'classroom'}

        if self.classrooms:
            return {'id': self.classrooms[0].id, 'type': 'classroom'}
        if self.laboratories:
            return {'id': self.laboratories[0].id, 'type': 'laboratory'}
        return None

    def schedule_lab_sessions(self):
        schedule = []
        lab_slots = Config.LAB_TIME_SLOTS or self.time_slots[:2]
        for subject in self.subjects:
            if (subject.lab_hours_per_week or 0) <= 0:
                continue
            faculty_id = subject.lab_faculty_id or subject.faculty_id
            if not faculty_id:
                continue
            sessions_needed = max(1, subject.lab_hours_per_week // 2)
            for batch in self.batches:
                placed = 0
                for day_name in self.working_days:
                    if placed >= sessions_needed:
                        break
                    for start, end in lab_slots:
                        if placed >= sessions_needed:
                            break
                        venue = self.get_suitable_venue(subject, batch, schedule, day_name, start)
                        if not venue or venue['type'] != 'laboratory':
                            continue
                        if self._has_conflict(schedule, venue['id'], faculty_id, batch.id, day_name, start):
                            continue
                        schedule.append({
                            'subject_id': subject.id,
                            'batch_id': batch.id,
                            'faculty_id': faculty_id,
                            'venue_id': venue['id'],
                            'venue_type': 'laboratory',
                            'day': day_name,
                            'start_time': start,
                            'end_time': end,
                            'is_fixed': False,
                            'shift': self.get_time_shift_from_str(start),
                            'class_type': 'lab',
                            'priority': 3,
                            'setup_time': Config.DEFAULT_LAB_SETUP_TIME,
                        })
                        placed += 1
        return schedule

    def schedule_electives_advanced(self):
        schedule = []
        elective_groups = {}
        for elective in self.electives:
            elective_groups.setdefault(elective.subject_id, []).append(elective)

        for subject_id, group in elective_groups.items():
            subject = next((s for s in self.subjects if s.id == subject_id), None)
            if not subject or not subject.faculty_id:
                continue
            slot = self.time_slots[0]
            day_name = self.working_days[0]
            for elective in group:
                batch = elective.batch
                venue = self.get_suitable_venue(subject, batch, schedule, day_name, slot[0])
                if not venue:
                    continue
                schedule.append({
                    'subject_id': subject.id,
                    'batch_id': batch.id,
                    'faculty_id': subject.faculty_id,
                    'venue_id': venue['id'],
                    'venue_type': venue['type'],
                    'day': day_name,
                    'start_time': slot[0],
                    'end_time': slot[1],
                    'is_fixed': False,
                    'shift': self.get_time_shift_from_str(slot[0]),
                    'class_type': 'elective',
                    'is_elective': True,
                    'priority': 4,
                })
        return schedule

    def schedule_theory_classes(self, existing_schedule):
        return self.schedule_theory_classes_greedy(existing_schedule)

    def schedule_theory_classes_greedy(self, existing_schedule):
        schedule = []
        combined = list(existing_schedule) + schedule
        for batch in self.batches:
            for subject in self.subjects:
                hours = subject.theory_hours_per_week or 0
                if hours <= 0 or not subject.faculty_id:
                    continue
                placed = 0
                for day_name in self.working_days:
                    if placed >= hours:
                        break
                    for start, end in self.time_slots:
                        if placed >= hours:
                            break
                        venue = self.get_suitable_venue(subject, batch, combined, day_name, start)
                        if not venue:
                            continue
                        if self._has_conflict(combined, venue['id'], subject.faculty_id, batch.id, day_name, start):
                            continue
                        entry = {
                            'subject_id': subject.id,
                            'batch_id': batch.id,
                            'faculty_id': subject.faculty_id,
                            'venue_id': venue['id'],
                            'venue_type': venue['type'],
                            'day': day_name,
                            'start_time': start,
                            'end_time': end,
                            'is_fixed': False,
                            'shift': self.get_time_shift_from_str(start),
                            'class_type': 'theory',
                            'priority': 5,
                        }
                        schedule.append(entry)
                        combined.append(entry)
                        placed += 1
        return schedule

    def _has_conflict(self, schedule, venue_id, faculty_id, batch_id, day, start_time):
        for entry in schedule:
            if entry['day'] != day or entry['start_time'] != start_time:
                continue
            if entry.get('venue_id') == venue_id:
                return True
            if entry.get('faculty_id') == faculty_id:
                return True
            if entry.get('batch_id') == batch_id:
                return True
        return False

    def reschedule_to_different_day(self, entry, batch_daily_count, max_classes):
        for day_name in self.working_days:
            count = batch_daily_count.get(entry['batch_id'], {}).get(day_name, 0)
            if count >= max_classes:
                continue
            new_entry = entry.copy()
            new_entry['day'] = day_name
            return new_entry
        return None

    def check_room_conflicts(self, schedule):
        seen = {}
        conflicts = 0
        for entry in schedule:
            key = (entry.get('venue_id'), entry['day'], entry['start_time'])
            if key in seen:
                conflicts += 1
            else:
                seen[key] = entry
        return conflicts

    def check_faculty_conflicts(self, schedule):
        seen = {}
        conflicts = 0
        for entry in schedule:
            key = (entry.get('faculty_id'), entry['day'], entry['start_time'])
            if key in seen:
                conflicts += 1
            else:
                seen[key] = entry
        return conflicts

    def check_batch_conflicts(self, schedule):
        seen = {}
        conflicts = 0
        for entry in schedule:
            key = (entry.get('batch_id'), entry['day'], entry['start_time'])
            if key in seen:
                conflicts += 1
            else:
                seen[key] = entry
        return conflicts

    def check_capacity_violations(self, schedule):
        violations = 0
        for entry in schedule:
            batch = next((b for b in self.batches if b.id == entry['batch_id']), None)
            if not batch:
                continue
            venue_type = entry.get('venue_type')
            venue_id = entry.get('venue_id')
            if venue_type == 'classroom':
                room = next((r for r in self.classrooms if r.id == venue_id), None)
                if room and room.capacity < batch.student_count:
                    violations += 1
            elif venue_type == 'laboratory':
                lab = next((l for l in self.laboratories if l.id == venue_id), None)
                if lab and lab.capacity < min(batch.student_count, batch.lab_group_size or batch.student_count):
                    violations += 1
        return violations

    def check_shift_violations(self, schedule):
        violations = 0
        for entry in schedule:
            batch = next((b for b in self.batches if b.id == entry['batch_id']), None)
            if not batch or batch.shift == 'both':
                continue
            entry_shift = entry.get('shift') or self.get_time_shift_from_str(entry['start_time'])
            if batch.shift != entry_shift and batch.shift in ('morning', 'evening'):
                violations += 1
        return violations

    def check_faculty_availability_violations(self, schedule):
        violations = 0
        for entry in schedule:
            if not self._faculty_available(
                entry['faculty_id'], entry['day'], entry['start_time'], entry['end_time']
            ) and entry['faculty_id'] in self.faculty_availability_map:
                violations += 1
        return violations

    def check_special_class_violations(self, schedule):
        violations = 0
        fixed_entries = [e for e in schedule if e.get('is_fixed')]
        for special in self.special_classes:
            expected_day = self.convert_day_number_to_name(special.day_of_week)
            expected_start = special.start_time.strftime('%H:%M')
            match = any(
                e.get('subject_id') == special.subject_id
                and e.get('batch_id') == special.batch_id
                and e.get('day') == expected_day
                and e.get('start_time') == expected_start
                for e in fixed_entries
            )
            if not match:
                violations += 1
        return violations

    def check_lab_conflicts(self, schedule):
        return self.check_room_conflicts([e for e in schedule if e.get('venue_type') == 'laboratory'])

    def check_lab_duration_violations(self, schedule):
        violations = 0
        for entry in schedule:
            if entry.get('class_type') != 'lab':
                continue
            start = datetime.strptime(entry['start_time'], '%H:%M')
            end = datetime.strptime(entry['end_time'], '%H:%M')
            duration_min = (end - start).seconds / 60
            if duration_min < Config.DEFAULT_LAB_DURATION_MINUTES * 0.8:
                violations += 1
        return violations

    def check_elective_sync_violations(self, schedule):
        elective_times = {}
        violations = 0
        for entry in schedule:
            if not entry.get('is_elective'):
                continue
            key = entry['subject_id']
            slot = (entry['day'], entry['start_time'])
            if key in elective_times and elective_times[key] != slot:
                violations += 1
            elective_times[key] = slot
        return violations

    def calculate_lab_utilization_score(self, schedule):
        lab_usage = {}
        total_slots = len(self.working_days) * len(Config.LAB_TIME_SLOTS or self.time_slots)
        for entry in schedule:
            if entry.get('venue_type') == 'laboratory':
                room_id = entry['venue_id']
                lab_usage[room_id] = lab_usage.get(room_id, 0) + 1
        if not lab_usage or not self.laboratories:
            return 0
        total_possible = len(self.laboratories) * total_slots
        utilization = sum(lab_usage.values()) / total_possible if total_possible else 0
        if Config.MIN_LAB_UTILIZATION <= utilization <= Config.MAX_LAB_UTILIZATION:
            return 20
        return 10 if utilization > 0 else 0

    def get_time_shift_from_str(self, time_str):
        hour = int(str(time_str).split(':')[0])
        return 'morning' if hour < 14 else 'evening'
    
    def convert_day_number_to_name(self, day_number):
        days = {1: 'Monday', 2: 'Tuesday', 3: 'Wednesday', 4: 'Thursday', 5: 'Friday'}
        return days.get(day_number, 'Monday')
    
    def get_time_shift(self, time_obj):
        hour = time_obj.hour if hasattr(time_obj, 'hour') else int(str(time_obj).split(':')[0])
        return 'morning' if hour < 14 else 'evening'