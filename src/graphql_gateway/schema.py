import strawberry
from src.graphql_gateway.resolvers.students import Student, get_student
from src.graphql_gateway.resolvers.courses import Course, get_course
from src.graphql_gateway.resolvers.books import Book, get_book
from src.graphql_gateway.resolvers.employees import Employee, get_employee

@strawberry.type
class Query:
    @strawberry.field
    async def student(self, id: str) -> Student:
        student = await get_student(id)
        if not student:
            raise Exception("Student not found")
        return student

    @strawberry.field
    async def course(self, id: str) -> Course:
        course = await get_course(id)
        if not course:
            raise Exception("Course not found")
        return course

    @strawberry.field
    async def book(self, id: str) -> Book:
        book = await get_book(id)
        if not book:
            raise Exception("Book not found")
        return book

    @strawberry.field
    async def employee(self, id: str) -> Employee:
        employee = await get_employee(id)
        if not employee:
            raise Exception("Employee not found")
        return employee

schema = strawberry.Schema(query=Query)
