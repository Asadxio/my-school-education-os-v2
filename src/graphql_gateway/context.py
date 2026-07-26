import strawberry
from fastapi import Depends
from typing import Optional, List, Any
from strawberry.fastapi import BaseContext
from strawberry.dataloader import DataLoader

from src.graphql_gateway.resolvers.students import load_students_by_ids, load_invoices_by_student_ids
from src.graphql_gateway.resolvers.courses import load_courses_by_ids, load_attendance_by_course_ids
from src.graphql_gateway.resolvers.books import load_books_by_ids, load_checkouts_by_book_ids
from src.graphql_gateway.resolvers.employees import load_employees_by_ids, load_courses_by_instructor_ids

class CustomContext(BaseContext):
    def __init__(self):
        super().__init__()
        self.student_loader = DataLoader(load_fn=load_students_by_ids)
        self.invoice_loader = DataLoader(load_fn=load_invoices_by_student_ids)
        
        self.course_loader = DataLoader(load_fn=load_courses_by_ids)
        self.attendance_loader = DataLoader(load_fn=load_attendance_by_course_ids)
        
        self.book_loader = DataLoader(load_fn=load_books_by_ids)
        self.checkout_loader = DataLoader(load_fn=load_checkouts_by_book_ids)
        
        self.employee_loader = DataLoader(load_fn=load_employees_by_ids)
        self.courses_taught_loader = DataLoader(load_fn=load_courses_by_instructor_ids)

def get_context() -> CustomContext:
    return CustomContext()
