import os
import sys
import uuid
import datetime

# Ensure src is in the path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

db_path = "./platform_phase2.db"
# Delete the database file if it exists to ensure a fresh, correct schema
if os.path.exists(db_path):
    print(f"Deleting existing database file {db_path} to recreate with fresh schema...")
    try:
        os.remove(db_path)
    except Exception as e:
        print(f"Error deleting file: {e}")

# Set DATABASE_URL if not set, defaulting to SQLite platform_phase2.db
if "DATABASE_URL" not in os.environ:
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"

from sqlalchemy import create_engine, text
from src.shared.events.outbox import Base, engine

def seed_data():
    print(f"Connecting to database: {engine.url}")
    
    # Import all domain models so they register with metadata
    import src.domain.students.infrastructure.models
    import src.domain.academics.infrastructure.models
    import src.domain.finance.infrastructure.models
    import src.domain.admissions.infrastructure.models
    import src.domain.communication.infrastructure.models
    import src.domain.analytics.infrastructure.models
    import src.domain.crm.infrastructure.models
    import src.domain.attendance.infrastructure.models
    import src.domain.hr.infrastructure.models
    import src.domain.library.infrastructure.models
    import src.domain.inventory.infrastructure.models
    import src.domain.ai.infrastructure.models
    import src.domain.lms.domain.models
    import src.domain.transport.domain.models
    import src.domain.hostel.infrastructure.models
    import src.domain.timetable.infrastructure.models
    import src.domain.onboarding.infrastructure.models
    import src.domain.billing.infrastructure.models
    import src.domain.super_admin.infrastructure.models
    import src.domain.examination.infrastructure.models
    
    # Create all tables with fresh, correct schema
    Base.metadata.create_all(engine)
    
    with engine.begin() as conn:
        print("Inserting seed data...")
        
        # 1. Superadmin Tenant Registry
        conn.execute(text(
            "INSERT INTO superadmin_tenant_registry (id, tenant_id, legal_name, domain, status, maintenance_mode, is_locked, created_at, updated_at) "
            "VALUES ('tenant_1', 'default', 'Oakridge International School', 'portal.oakridge.edu', 'ACTIVE', False, False, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # 2. Brand Theme Versions
        conn.execute(text(
            "INSERT INTO brand_theme_versions (id, tenant_id, theme_version, status, primary_color, secondary_color, created_at, updated_at) "
            "VALUES ('theme_1', 'default', 1, 'published', '#4F46E5', '#06B6D4', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # 3. Tenant Custom Domains
        conn.execute(text(
            "INSERT INTO tenant_custom_domains (id, tenant_id, domain, is_subdomain, is_primary, ssl_status, verification_status, created_at, updated_at) "
            "VALUES ('domain_1', 'default', 'portal.oakridge.edu', False, True, 'ACTIVE', 'VERIFIED', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # 4. Academics - Campuses
        conn.execute(text(
            "INSERT INTO academics_campuses (id, tenant_id, name, created_at, updated_at) "
            "VALUES ('campus_1', 'default', 'Main Campus', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # 5. Academics - Academic Years
        conn.execute(text(
            "INSERT INTO academics_years (id, tenant_id, name, start_date, end_date, is_active, created_at, updated_at) "
            "VALUES ('ay_1', 'default', '2026-2027', '2026-06-01 00:00:00', '2027-05-31 00:00:00', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # 6. Academics - Academic Sessions
        conn.execute(text(
            "INSERT INTO academics_sessions (id, tenant_id, name, academic_year_id, start_date, end_date, created_at, updated_at) "
            "VALUES ('session_1', 'default', 'Morning', 'ay_1', '2026-06-01 00:00:00', '2027-05-31 00:00:00', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # 7. Academics - Classes
        conn.execute(text(
            "INSERT INTO academics_classes (id, tenant_id, name, campus_id, created_at, updated_at) "
            "VALUES ('class_1', 'default', 'Grade 10', 'campus_1', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # 8. Academics - Sections
        conn.execute(text(
            "INSERT INTO academics_sections (id, tenant_id, name, academic_class_id, capacity, created_at, updated_at) "
            "VALUES ('section_1', 'default', 'Section A', 'class_1', 40, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # 9. Academics - Subjects
        subjects_data = [
            ('subj_1', 'Mathematics', 'MATH10', 'Core Grade 10 Mathematics'),
            ('subj_2', 'English Literature', 'ENG10', 'English Language and Literature'),
            ('subj_3', 'General Science', 'SCI10', 'Physics, Chemistry, and Biology overview'),
            ('subj_4', 'World History', 'HIST10', 'Modern world history and geography')
        ]
        for sid, name, code, desc in subjects_data:
            conn.execute(text(
                "INSERT INTO academics_subjects (id, tenant_id, name, code, description, created_at, updated_at) "
                "VALUES (:id, 'default', :name, :code, :desc, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ), {"id": sid, "name": name, "code": code, "desc": desc})

        # 10. HR - Employees (including Teachers and Principal)
        employees_data = [
            ('emp_1', 'Jane', 'Miller', 'jane.miller@school.edu', 'Academics', 'Teacher', 'active'),
            ('emp_2', 'Robert', 'Taylor', 'robert.taylor@school.edu', 'Academics', 'Teacher', 'active'),
            ('emp_3', 'Alice', 'Smith', 'alice.smith@school.edu', 'Administration', 'Principal', 'active'),
            ('emp_4', 'David', 'Accountant', 'david.acc@school.edu', 'Finance', 'Accountant', 'active')
        ]
        for eid, fn, ln, em, dept, des, st in employees_data:
            conn.execute(text(
                "INSERT INTO hr_employees (id, tenant_id, first_name, last_name, email, department, designation, status, created_at, updated_at) "
                "VALUES (:id, 'default', :fn, :ln, :em, :dept, :des, :st, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ), {"id": eid, "fn": fn, "ln": ln, "em": em, "dept": dept, "des": des, "st": st})

        # 11. Students - Enrollment
        students_data = [
            ('student_1', 'student_1', 'ADM2026001', '1', 'John', 'Doe', 'MALE'),
            ('student_2', 'student_2', 'ADM2026002', '2', 'Jane', 'Smith', 'FEMALE'),
            ('student_3', 'student_3', 'ADM2026003', '3', 'Emma', 'Brown', 'FEMALE'),
            ('student_4', 'student_4', 'ADM2026004', '4', 'Lucas', 'Davis', 'MALE'),
            ('student_5', 'student_5', 'ADM2026005', '5', 'Mia', 'Wilson', 'FEMALE')
        ]
        for sid, uid_val, adm, roll, fn, ln, gen in students_data:
            conn.execute(text(
                "INSERT INTO students_enrollment (id, tenant_id, user_id, admission_number, roll_number, first_name, last_name, gender, section_id, status, version, created_at, updated_at) "
                "VALUES (:id, 'default', :uid, :adm, :roll, :fn, :ln, :gen, 'section_1', 'ACTIVE', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ), {"id": sid, "uid": uid_val, "adm": adm, "roll": roll, "fn": fn, "ln": ln, "gen": gen})

        # 12. Parents / Guardians
        conn.execute(text(
            "INSERT INTO guardians (id, tenant_id, user_id, first_name, last_name, version, created_at, updated_at) "
            "VALUES ('parent_1', 'default', 'parent_1', 'Arthur', 'Doe', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO guardian_contacts (id, tenant_id, guardian_id, phone, email, version, created_at, updated_at) "
            "VALUES ('contact_p1', 'default', 'parent_1', '555-1234', 'arthur.doe@guardian.local', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO guardian_students (id, tenant_id, student_id, guardian_id, relationship, is_primary, version, created_at, updated_at) "
            "VALUES ('gs_1', 'default', 'student_1', 'parent_1', 'FATHER', True, 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 13. Admissions - Applicants
        conn.execute(text(
            "INSERT INTO admissions_applicants (id, tenant_id, first_name, last_name, email, phone, target_grade, status, version, created_at, updated_at) "
            "VALUES ('app_1', 'default', 'Timmy', 'Turner', 'timmy@turner.local', '555-4321', 'Grade 9', 'SUBMITTED', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO admissions_applicants (id, tenant_id, first_name, last_name, email, phone, target_grade, status, version, created_at, updated_at) "
            "VALUES ('app_2', 'default', 'Vicky', 'Cruel', 'vicky@cruel.local', '555-9999', 'Grade 10', 'APPROVED', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 14. Attendance Records & Leave Requests
        # Seeding attendance records for the past 5 days for students
        today = datetime.date(2026, 7, 29)
        for i in range(5):
            d = today - datetime.timedelta(days=i)
            # Make student_1 present, student_2 present, student_3 sometimes absent
            for idx, stud_id in enumerate(['student_1', 'student_2', 'student_3', 'student_4', 'student_5']):
                status_val = 'PRESENT'
                if stud_id == 'student_3' and i == 2:
                    status_val = 'ABSENT'
                if stud_id == 'student_5' and i == 4:
                    status_val = 'LATE'
                
                conn.execute(text(
                    "INSERT INTO attendance_records (id, tenant_id, person_id, person_type, date, status, remarks, attendance_type, approval_status, campus_id, class_id, section_id, version, created_at, updated_at) "
                    "VALUES (:id, 'default', :stud_id, 'STUDENT', :date, :status, 'Seeded daily record', 'DAILY', 'APPROVED', 'campus_1', 'class_1', 'section_1', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
                ), {"id": f"att_{stud_id}_{i}", "stud_id": stud_id, "date": str(d), "status": status_val})
        
        # Teacher leave requests
        conn.execute(text(
            "INSERT INTO leave_requests (id, tenant_id, person_id, person_type, start_date, end_date, status, reason, version, created_at, updated_at) "
            "VALUES ('leave_1', 'default', 'emp_1', 'EMPLOYEE', '2026-08-01', '2026-08-03', 'APPROVED', 'Family emergency', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO leave_requests (id, tenant_id, person_id, person_type, start_date, end_date, status, reason, version, created_at, updated_at) "
            "VALUES ('leave_2', 'default', 'emp_2', 'EMPLOYEE', '2026-08-10', '2026-08-11', 'SUBMITTED', 'Medical checkup', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 15. LMS - Courses, Lessons, Topics & Assignments
        conn.execute(text(
            "INSERT INTO lms_courses (id, tenant_id, title, description, created_at, updated_at) "
            "VALUES ('lms_c1', 'default', 'Grade 10 Mathematics Course', 'Online resource for Grade 10 math', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO lms_lessons (id, tenant_id, course_id, title, \"order\", created_at, updated_at) "
            "VALUES ('lms_l1', 'default', 'lms_c1', 'Unit 1: Algebra', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO lms_topics (id, tenant_id, lesson_id, title, created_at, updated_at) "
            "VALUES ('lms_t1', 'default', 'lms_l1', 'Chapter 1: Algebra', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO lms_assignments (id, tenant_id, topic_id, title, due_date, created_at, updated_at) "
            "VALUES ('assign_1', 'default', 'lms_t1', 'Quadratic Equations Exercise', '2026-08-15 18:00:00', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO lms_assignments (id, tenant_id, topic_id, title, due_date, created_at, updated_at) "
            "VALUES ('assign_2', 'default', 'lms_t1', 'Linear Inequalities Worksheet', '2026-08-20 18:00:00', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 16. Library - Books, Copies & Loans
        conn.execute(text(
            "INSERT INTO library_books (id, tenant_id, isbn, title, author, category, campus_id, language, donation_flag, created_at, updated_at) "
            "VALUES ('book_1', 'default', '978-0131103627', 'The C Programming Language', 'Brian W. Kernighan, Dennis M. Ritchie', 'Computer Science', 'campus_1', 'English', False, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO library_books (id, tenant_id, isbn, title, author, category, campus_id, language, donation_flag, created_at, updated_at) "
            "VALUES ('book_2', 'default', '978-0201633610', 'Design Patterns', 'Erich Gamma, Richard Helm', 'Computer Science', 'campus_1', 'English', False, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO library_book_copies (id, tenant_id, book_id, accession_number, barcode, status, condition, created_at, updated_at) "
            "VALUES ('copy_1', 'default', 'book_1', 'ACC-2026-001', 'BAR-2026-001', 'AVAILABLE', 'GOOD', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO library_book_copies (id, tenant_id, book_id, accession_number, barcode, status, condition, created_at, updated_at) "
            "VALUES ('copy_2', 'default', 'book_2', 'ACC-2026-002', 'BAR-2026-002', 'AVAILABLE', 'GOOD', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO library_loans (id, tenant_id, campus_id, copy_id, borrower_id, borrower_role, issued_at, due_date, returned_at, status, condition_before_issue, renewals_count, created_at, updated_at) "
            "VALUES ('loan_1', 'default', 'campus_1', 'copy_1', 'student_1', 'STUDENT', '2026-07-20 10:00:00', '2026-08-04', NULL, 'ISSUED', 'GOOD', 0, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 17. Transport
        conn.execute(text(
            "INSERT INTO transport_vehicles (id, tenant_id, license_plate, capacity, created_at, updated_at) "
            "VALUES ('veh_1', 'default', 'MH-12-AB-1234', 30, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO transport_drivers (id, tenant_id, name, contact_number, created_at, updated_at) "
            "VALUES ('drv_1', 'default', 'John Driver', '123-456-7890', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO transport_routes (id, tenant_id, name, vehicle_id, driver_id, created_at, updated_at) "
            "VALUES ('route_1', 'default', 'Route North-1', 'veh_1', 'drv_1', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO transport_stops (id, tenant_id, route_id, name, \"order\", created_at, updated_at) "
            "VALUES ('stop_1', 'default', 'route_1', 'Terminal Stop A', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO transport_student_allocations (id, tenant_id, student_id, route_id, stop_id, created_at, updated_at) "
            "VALUES ('alloc_t1', 'default', 'student_1', 'route_1', 'stop_1', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 18. Hostel
        conn.execute(text(
            "INSERT INTO hostel_buildings "
            "(id, tenant_id, building_code, name, gender_type, total_floors, total_capacity, is_active, created_at, updated_at) "
            "VALUES ('bldg_1', 'default', 'BLK-A', 'Block A - Boys Hostel', 'MALE', 3, 120, True, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO hostel_rooms (id, tenant_id, building_id, room_number, floor, occupancy_limit, current_occupancy, is_active, monthly_fee, created_at, updated_at) "
            "VALUES ('room_1', 'default', 'bldg_1', '101-A', 1, 4, 1, True, 2500.00, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO hostel_beds (id, tenant_id, room_id, bed_number, status, is_active, created_at) "
            "VALUES ('bed_1', 'default', 'room_1', 'Bed 1', 'OCCUPIED', True, '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO hostel_messes (id, tenant_id, building_id, name, capacity, is_active, created_at) "
            "VALUES ('mess_1', 'default', 'bldg_1', 'North Mess', 120, True, '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO hostel_allocations (id, tenant_id, student_id, bed_id, mess_id, academic_session, status, allocated_at, created_at) "
            "VALUES ('halloc_1', 'default', 'student_2', 'bed_1', 'mess_1', '2026-2027', 'ACTIVE', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 19. Communication - Announcements & Notifications
        conn.execute(text(
            "INSERT INTO announcements (id, tenant_id, campus_id, title, content, author_id, target_type, priority, status, version, created_at, updated_at) "
            "VALUES ('ann_1', 'default', 'campus_1', 'Annual Sports Meet', 'The annual sports meet is scheduled from Aug 10-12.', 'emp_3', 'SCHOOL', 'NORMAL', 'PUBLISHED', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO announcements (id, tenant_id, campus_id, title, content, author_id, target_type, priority, status, version, created_at, updated_at) "
            "VALUES ('ann_2', 'default', 'campus_1', 'Independence Day Holiday', 'Independence Day Holiday is scheduled for Aug 15.', 'emp_3', 'SCHOOL', 'NORMAL', 'PUBLISHED', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        notifications_data = [
            ('notif_1', 'student_1', 'STUDENT', 'Assignment Released', 'Quadratic Equations Exercise has been released.'),
            ('notif_2', 'parent_1', 'PARENT', 'Fee Outstanding Notice', 'Tuition Fee invoice is pending payment.'),
            ('notif_3', 'emp_1', 'TEACHER', 'Leave Approved', 'Your leave request for Aug 1-3 has been approved.')
        ]
        for nid, recipient_id_val, recipient_role_val, title, body in notifications_data:
            conn.execute(text(
                "INSERT INTO notifications (id, tenant_id, recipient_id, recipient_role, channel, title, body, status, retry_count, queued_at, created_at, updated_at) "
                "VALUES (:id, 'default', :rec_id, :rec_role, 'IN_APP', :title, :body, 'QUEUED', 0, '2026-07-25 00:00:00', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ), {"id": nid, "rec_id": recipient_id_val, "rec_role": recipient_role_val, "title": title, "body": body})

        # 20. Finance - Fiscal Years, Periods, Invoices & Payments
        conn.execute(text(
            "INSERT INTO finance_fiscal_years (id, tenant_id, name, start_date, end_date, is_active, is_closed) "
            "VALUES ('fy_2026', 'default', 'FY 2026', '2026-01-01', '2026-12-31', True, False)"
        ))
        conn.execute(text(
            "INSERT INTO finance_fiscal_periods (id, tenant_id, fiscal_year_id, name, period_number, start_date, end_date, status) "
            "VALUES ('fp_7', 'default', 'fy_2026', 'Period 7', 7, '2026-07-01', '2026-07-31', 'OPEN')"
        ))
        conn.execute(text(
            "INSERT INTO finance_chart_of_accounts (id, tenant_id, account_code, name, account_type, account_nature, current_balance, is_active) "
            "VALUES ('coa_debit', 'default', '1001-CASH', 'Cash Account', 'ASSET', 'DEBIT', 100000.0, True)"
        ))
        conn.execute(text(
            "INSERT INTO finance_chart_of_accounts (id, tenant_id, account_code, name, account_type, account_nature, current_balance, is_active) "
            "VALUES ('coa_credit', 'default', '4001-REV', 'Revenue Account', 'INCOME', 'CREDIT', 0.0, True)"
        ))
        conn.execute(text(
            "INSERT INTO finance_fee_categories (id, tenant_id, name, description, created_at, updated_at) "
            "VALUES ('cat_tuition', 'default', 'Tuition Fee', 'Tuition Fee Category', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO finance_fee_plans (id, tenant_id, name, description, total_amount, created_at, updated_at) "
            "VALUES ('fp_g10', 'default', 'Standard Grade 10 Plan', 'Standard plan for grade 10', 15000.00, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO finance_fee_plan_items (id, tenant_id, fee_plan_id, fee_category_id, amount, due_date, created_at, updated_at) "
            "VALUES ('fpi_1', 'default', 'fp_g10', 'cat_tuition', 15000.00, '2026-08-01 00:00:00', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # Student Fee Invoices
        conn.execute(text(
            "INSERT INTO finance_invoices (id, tenant_id, student_id, amount, reason, generated_at, created_at, updated_at) "
            "VALUES ('inv_1', 'default', 'student_1', 15000.00, 'Tuition Fee - Term 1', '2026-07-20 00:00:00', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO finance_invoices (id, tenant_id, student_id, amount, reason, generated_at, created_at, updated_at) "
            "VALUES ('inv_2', 'default', 'student_2', 15000.00, 'Tuition Fee - Term 1', '2026-07-20 00:00:00', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # Invoice Payments
        conn.execute(text(
            "INSERT INTO finance_payments (id, tenant_id, invoice_id, amount, received_at, created_at, updated_at) "
            "VALUES ('pay_1', 'default', 'inv_1', 15000.00, '2026-07-21 11:30:00', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # Finance Student Accounts
        conn.execute(text(
            "INSERT INTO finance_student_accounts (id, tenant_id, student_id, balance, created_at, updated_at) "
            "VALUES ('fsa_s1', 'default', 'student_1', 0.00, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO finance_student_accounts (id, tenant_id, student_id, balance, created_at, updated_at) "
            "VALUES ('fsa_s2', 'default', 'student_2', 15000.00, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 21. Examinations
        conn.execute(text(
            "INSERT INTO exam_sessions (id, tenant_id, campus_id, academic_year, term, name, session_type, start_date, end_date, ranking_policy, status, created_at, updated_at) "
            "VALUES ('es_midterm', 'default', 'campus_1', '2026-2027', 'Term 1', 'Mid-Term Exam', 'MIDTERM', '2026-07-25', '2026-07-29', 'COMPETITION', 'PUBLISHED', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO subject_exams (id, tenant_id, exam_session_id, subject_id, subject_name, class_id, section_id, credit_hours, credit_source, is_mandatory, exam_date, created_at, updated_at) "
            "VALUES ('se_math', 'default', 'es_midterm', 'subj_1', 'Mathematics', 'class_1', 'section_1', 1.0, 'MANUAL', True, '2026-07-28', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO subject_exams (id, tenant_id, exam_session_id, subject_id, subject_name, class_id, section_id, credit_hours, credit_source, is_mandatory, exam_date, created_at, updated_at) "
            "VALUES ('se_eng', 'default', 'es_midterm', 'subj_2', 'English Literature', 'class_1', 'section_1', 1.0, 'MANUAL', True, '2026-07-29', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # Student Exam Marks
        conn.execute(text(
            "INSERT INTO marks_entries (id, tenant_id, exam_session_id, subject_exam_id, student_id, total_marks_obtained, is_absent, is_exempted, entry_status, entered_by, created_at, updated_at) "
            "VALUES ('me_s1_math', 'default', 'es_midterm', 'se_math', 'student_1', 88.5, False, False, 'FINALIZED', 'emp_1', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO marks_entries (id, tenant_id, exam_session_id, subject_exam_id, student_id, total_marks_obtained, is_absent, is_exempted, entry_status, entered_by, created_at, updated_at) "
            "VALUES ('me_s1_eng', 'default', 'es_midterm', 'se_eng', 'student_1', 91.0, False, False, 'FINALIZED', 'emp_1', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO marks_entries (id, tenant_id, exam_session_id, subject_exam_id, student_id, total_marks_obtained, is_absent, is_exempted, entry_status, entered_by, created_at, updated_at) "
            "VALUES ('me_s2_math', 'default', 'es_midterm', 'se_math', 'student_2', 74.0, False, False, 'FINALIZED', 'emp_1', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # Student Results
        conn.execute(text(
            "INSERT INTO student_results (id, tenant_id, exam_session_id, student_id, class_id, section_id, result_version, total_marks_obtained, total_marks_possible, percentage, gpa, grade, rank_in_section, rank_in_class, result_status, remarks, computed_at, created_at, updated_at) "
            "VALUES ('res_s1', 'default', 'es_midterm', 'student_1', 'class_1', 'section_1', 1, 179.5, 200.0, 89.75, 4.0, 'A', 1, 1, 'PASS', 'Outstanding academic achievement', '2026-07-29 16:00:00', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        
        # Report Cards
        conn.execute(text(
            "INSERT INTO report_cards (id, tenant_id, exam_session_id, student_id, version, generated_from_result_version, generated_at, data_snapshot, is_published, published_at) "
            "VALUES ('rc_s1', 'default', 'es_midterm', 'student_1', 1, 1, '2026-07-29 16:00:00', '{}', True, '2026-07-29 16:00:00')"
        ))

        # 22. Timetable - Bell Schedule, slots
        conn.execute(text(
            "INSERT INTO bell_schedules (id, tenant_id, campus_id, name, description, is_active, created_at, updated_at) "
            "VALUES ('bell_morning', 'default', 'campus_1', 'Morning Shift Schedule', 'Daily morning timetable', True, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO timetable_time_slots (id, tenant_id, bell_schedule_id, period_number, name, start_time, end_time, period_type, is_break, created_at, updated_at) "
            "VALUES ('slot_p1', 'default', 'bell_morning', 1, 'Period 1', '08:30:00', '09:15:00', 'ACADEMIC', False, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO timetable_time_slots (id, tenant_id, bell_schedule_id, period_number, name, start_time, end_time, period_type, is_break, created_at, updated_at) "
            "VALUES ('slot_p2', 'default', 'bell_morning', 2, 'Period 2', '09:15:00', '10:00:00', 'ACADEMIC', False, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO classrooms (id, tenant_id, campus_id, name, code, capacity, room_type, is_accessible, created_at, updated_at) "
            "VALUES ('room_101', 'default', 'campus_1', 'Room 101', 'R101', 40, 'CLASSROOM', True, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO timetable_headers (id, tenant_id, campus_id, academic_year_id, term_id, class_id, section_id, bell_schedule_id, name, version, effective_from, status, created_at, updated_at) "
            "VALUES ('tt_head_1', 'default', 'campus_1', 'ay_1', 'es_midterm', 'class_1', 'section_1', 'bell_morning', 'Grade 10 Timetable', 1, '2026-06-01', 'PUBLISHED', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO timetable_slots (id, tenant_id, timetable_id, day_of_week, time_slot_id, subject_id, teacher_id, room_id, is_double_period, created_at, updated_at) "
            "VALUES ('tt_slot_1', 'default', 'tt_head_1', 'MONDAY', 'slot_p1', 'subj_1', 'emp_1', 'room_101', False, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO timetable_slots (id, tenant_id, timetable_id, day_of_week, time_slot_id, subject_id, teacher_id, room_id, is_double_period, created_at, updated_at) "
            "VALUES ('tt_slot_2', 'default', 'tt_head_1', 'MONDAY', 'slot_p2', 'subj_2', 'emp_2', 'room_101', False, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 23. CRM Leads & Enquiries
        conn.execute(text(
            "INSERT INTO crm_leads (id, tenant_id, first_name, last_name, email, source, status, score, created_at, updated_at) "
            "VALUES ('lead_1', 'default', 'Bobby', 'Lead', 'bobby@lead.local', 'organic', 'new', 0, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO crm_leads (id, tenant_id, first_name, last_name, email, source, status, score, created_at, updated_at) "
            "VALUES ('lead_2', 'default', 'Priya', 'Patel', 'priya.patel@enquiry.local', 'referral', 'new', 20, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        # 24. Finance - Payroll Runs & Payslips
        conn.execute(text(
            "INSERT INTO finance_payroll_runs "
            "(id, tenant_id, run_number, fiscal_period_id, pay_period_start, pay_period_end, payment_date, status, total_gross, total_deductions, total_net, total_employer_pf, created_at, updated_at) "
            "VALUES ('pr_jul2026', 'default', 'PR-2026-07', 'fp_7', '2026-07-01', '2026-07-31', '2026-07-31', 'DISBURSED', 280000.00, 28000.00, 252000.00, 16800.00, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        payslips_data = [
            ('ps_emp1', 'emp_1', 'Jane Miller',    60000, 6000, 3000, 4000, 73000, 7200, 7200, 1800, 1460, 1500, 11960, 61040, 'BANK_TRANSFER'),
            ('ps_emp2', 'emp_2', 'Robert Taylor',  55000, 5500, 2750, 3500, 66750, 6600, 6600, 1650, 1335, 1500, 10935, 55815, 'BANK_TRANSFER'),
            ('ps_emp3', 'emp_3', 'Alice Smith',    80000, 8000, 4000, 6000, 98000, 9600, 9600, 2400, 1960, 2000, 15960, 82040, 'BANK_TRANSFER'),
            ('ps_emp4', 'emp_4', 'David Accountant',50000, 5000, 2500, 3000, 60500, 6000, 6000, 1500, 1210, 1500, 9710, 50790, 'BANK_TRANSFER'),
        ]
        for ps_id, staff_id, staff_name, basic, hra, da, spec, gross, pf_emp, pf_er, esi, tds, other, total_ded, net, method in payslips_data:
            conn.execute(text(
                "INSERT INTO finance_payslips "
                "(id, tenant_id, payroll_run_id, staff_id, staff_name, basic_salary, hra, da, special_allowance, gross_salary, "
                "pf_employee, pf_employer, esi_employee, tds, other_deductions, total_deductions, net_salary, payment_method, created_at) "
                "VALUES (:id, 'default', 'pr_jul2026', :staff_id, :staff_name, :basic, :hra, :da, :spec, :gross, "
                ":pf_emp, :pf_er, :esi, :tds, :other, :total_ded, :net, :method, '2026-07-25 00:00:00')"
            ), {"id": ps_id, "staff_id": staff_id, "staff_name": staff_name,
                "basic": basic, "hra": hra, "da": da, "spec": spec, "gross": gross,
                "pf_emp": pf_emp, "pf_er": pf_er, "esi": esi, "tds": tds,
                "other": other, "total_ded": total_ded, "net": net, "method": method})

        # 25. Inventory - Vendors, Stores, Items & Purchase Orders
        conn.execute(text(
            "INSERT INTO inventory_vendors "
            "(id, tenant_id, vendor_code, name, contact_person, email, phone, payment_terms_days, rating, is_active, blacklisted, created_at, updated_at) "
            "VALUES ('ven_1', 'default', 'VEN-001', 'EduSupplies Pvt Ltd', 'Raj Kumar', 'raj@edusupplies.local', '022-1234-5678', 30, 4.5, True, False, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO inventory_stores "
            "(id, tenant_id, store_code, name, location, is_active, created_at) "
            "VALUES ('store_1', 'default', 'STR-001', 'Main Stationery Store', 'Ground Floor, Admin Block', True, '2026-07-25 00:00:00')"
        ))
        items_data = [
            ('item_1', 'ITM-001', 'Whiteboard Marker (Box)', 'CONSUMABLE', 'Stationery', 'PCS', 120.00),
            ('item_2', 'ITM-002', 'A4 Printer Paper (Ream)', 'CONSUMABLE', 'Stationery', 'PCS', 350.00),
            ('item_3', 'ITM-003', 'Scientific Calculator', 'ASSET', 'Equipment', 'PCS', 1200.00),
            ('item_4', 'ITM-004', 'Projector Screen', 'ASSET', 'AV Equipment', 'PCS', 8500.00),
        ]
        for itm_id, code, name, itype, cat, uom, cost in items_data:
            conn.execute(text(
                "INSERT INTO inventory_items "
                "(id, tenant_id, item_code, name, item_type, category, unit_of_measure, standard_cost, reorder_level, reorder_quantity, minimum_stock, status, created_at, updated_at) "
                "VALUES (:id, 'default', :code, :name, :itype, :cat, :uom, :cost, 10, 50, 5, 'ACTIVE', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ), {"id": itm_id, "code": code, "name": name, "itype": itype, "cat": cat, "uom": uom, "cost": cost})

        conn.execute(text(
            "INSERT INTO inventory_purchase_orders "
            "(id, tenant_id, po_number, vendor_id, store_id, status, order_date, expected_delivery_date, total_amount, tax_amount, discount_amount, grand_total, payment_terms_days, created_at, updated_at) "
            "VALUES ('po_1', 'default', 'PO-2026-001', 'ven_1', 'store_1', 'APPROVED', '2026-07-20', '2026-07-30', 5000.00, 900.00, 0.00, 5900.00, 30, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
        ))

        print("Done seeding all realistic production data successfully!")

if __name__ == "__main__":
    seed_data()
