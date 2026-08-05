import re
from datetime import datetime
from typing import Dict, List, Tuple, Any

class OnboardingValidationRegistry:
    
    @staticmethod
    def validate_email(email: str) -> bool:
        if not email or not isinstance(email, str):
            return False
        return bool(re.match(r"^[^@]+@[^@]+\.[^@]+$", email))

    @staticmethod
    def validate_phone(phone: str) -> bool:
        if not phone or not isinstance(phone, str):
            return False
        return bool(re.match(r"^\+?[0-9\s\-()]{7,20}$", phone))

    @classmethod
    def validate_school_profile(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        required_fields = [
            "school_name", "display_name", "school_type", "board", 
            "medium", "email", "phone", "address", "timezone", 
            "country", "state", "city"
        ]
        
        for field in required_fields:
            if not data.get(field):
                errors.append({
                    "field": field,
                    "code": "REQUIRED",
                    "message": f"Field '{field}' is required."
                })
        
        if "email" in data and data["email"] and not cls.validate_email(data["email"]):
            errors.append({
                "field": "email",
                "code": "INVALID_EMAIL",
                "message": "Invalid email address format."
            })
            
        if "phone" in data and data["phone"] and not cls.validate_phone(data["phone"]):
            errors.append({
                "field": "phone",
                "code": "INVALID_PHONE",
                "message": "Invalid phone number format."
            })
            
        # Validate timezone format
        tz = data.get("timezone")
        if tz and not isinstance(tz, str):
            errors.append({
                "field": "timezone",
                "code": "INVALID_TIMEZONE",
                "message": "Timezone must be a string."
            })
            
        return len(errors) == 0, errors

    @classmethod
    def validate_academics(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        years = data.get("years", [])
        if not years:
            errors.append({
                "field": "years",
                "code": "REQUIRED",
                "message": "At least one academic year configuration is required."
            })
            
        for idx, year in enumerate(years):
            name = year.get("name")
            if not name:
                errors.append({
                    "field": f"years[{idx}].name",
                    "code": "REQUIRED",
                    "message": f"Academic year {idx} name is required."
                })
            
            try:
                start_date = year.get("start_date")
                end_date = year.get("end_date")
                if not start_date or not end_date:
                    errors.append({
                        "field": f"years[{idx}].dates",
                        "code": "REQUIRED",
                        "message": "Start and end dates are required."
                    })
                else:
                    start_dt = datetime.fromisoformat(start_date) if isinstance(start_date, str) else start_date
                    end_dt = datetime.fromisoformat(end_date) if isinstance(end_date, str) else end_date
                    if start_dt >= end_dt:
                        errors.append({
                            "field": f"years[{idx}].end_date",
                            "code": "INVALID_DATE_ORDER",
                            "message": "Academic year end date must be after start date."
                        })
            except Exception:
                errors.append({
                    "field": f"years[{idx}].dates",
                    "code": "INVALID_FORMAT",
                    "message": "Invalid date format."
                })
                
            terms = year.get("terms", [])
            for tidx, term in enumerate(terms):
                if not term.get("name"):
                    errors.append({
                        "field": f"years[{idx}].terms[{tidx}].name",
                        "code": "REQUIRED",
                        "message": "Term name is required."
                    })
                
        return len(errors) == 0, errors

    @classmethod
    def validate_campuses(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        campuses = data.get("campuses", [])
        if not campuses:
            errors.append({
                "field": "campuses",
                "code": "REQUIRED",
                "message": "At least one campus location is required."
            })
            
        for c_idx, campus in enumerate(campuses):
            if not campus.get("name"):
                errors.append({
                    "field": f"campuses[{c_idx}].name",
                    "code": "REQUIRED",
                    "message": "Campus name is required."
                })
            if not campus.get("address"):
                errors.append({
                    "field": f"campuses[{c_idx}].address",
                    "code": "REQUIRED",
                    "message": "Campus address is required."
                })
                
        return len(errors) == 0, errors

    @classmethod
    def validate_classes(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        classes = data.get("classes", [])
        if not classes:
            errors.append({
                "field": "classes",
                "code": "REQUIRED",
                "message": "At least one class grade is required."
            })
            
        for cl_idx, cl in enumerate(classes):
            name = cl.get("name")
            if not name:
                errors.append({
                    "field": f"classes[{cl_idx}].name",
                    "code": "REQUIRED",
                    "message": "Class grade name is required."
                })
            
            sections = cl.get("sections", [])
            if not sections:
                errors.append({
                    "field": f"classes[{cl_idx}].sections",
                    "code": "REQUIRED",
                    "message": f"Class '{name}' must have at least one section."
                })
            seen_sections = set()
            for s_idx, sec in enumerate(sections):
                sname = sec.get("name")
                if not sname:
                    errors.append({
                        "field": f"classes[{cl_idx}].sections[{s_idx}].name",
                        "code": "REQUIRED",
                        "message": "Section name is required."
                    })
                elif sname in seen_sections:
                    errors.append({
                        "field": f"classes[{cl_idx}].sections[{s_idx}].name",
                        "code": "DUPLICATE_SECTION",
                        "message": f"Duplicate section name '{sname}' in class '{name}'."
                    })
                seen_sections.add(sname)
                
        return len(errors) == 0, errors

    @classmethod
    def validate_subjects(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        subjects = data.get("subjects", [])
        if not subjects:
            errors.append({
                "field": "subjects",
                "code": "REQUIRED",
                "message": "At least one academic subject is required."
            })
            
        seen_codes = set()
        for idx, subj in enumerate(subjects):
            name = subj.get("name")
            code = subj.get("code")
            if not name:
                errors.append({
                    "field": f"subjects[{idx}].name",
                    "code": "REQUIRED",
                    "message": "Subject name is required."
                })
            if not code:
                errors.append({
                    "field": f"subjects[{idx}].code",
                    "code": "REQUIRED",
                    "message": "Subject code is required."
                })
            elif code in seen_codes:
                errors.append({
                    "field": f"subjects[{idx}].code",
                    "code": "DUPLICATE_CODE",
                    "message": f"Duplicate subject code '{code}'."
                })
            seen_codes.add(code)
            
        return len(errors) == 0, errors

    @classmethod
    def validate_principal(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        required_fields = ["name", "email", "phone", "password"]
        for field in required_fields:
            if not data.get(field):
                errors.append({
                    "field": field,
                    "code": "REQUIRED",
                    "message": f"Field '{field}' is required."
                })
                
        if "email" in data and data["email"] and not cls.validate_email(data["email"]):
            errors.append({
                "field": "email",
                "code": "INVALID_EMAIL",
                "message": "Invalid email address format."
            })
            
        if "phone" in data and data["phone"] and not cls.validate_phone(data["phone"]):
            errors.append({
                "field": "phone",
                "code": "INVALID_PHONE",
                "message": "Invalid phone number format."
            })
            
        if "password" in data and data["password"] and len(str(data["password"])) < 8:
            errors.append({
                "field": "password",
                "code": "WEAK_PASSWORD",
                "message": "Password must be at least 8 characters long."
            })
            
        return len(errors) == 0, errors

    @classmethod
    def validate_teachers(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        teachers = data.get("teachers", [])
        if not teachers:
            errors.append({
                "field": "teachers",
                "code": "REQUIRED",
                "message": "At least one teacher configuration is required."
            })
            
        seen_emails = set()
        for idx, teacher in enumerate(teachers):
            email = teacher.get("email")
            if not teacher.get("first_name") or not teacher.get("last_name"):
                errors.append({
                    "field": f"teachers[{idx}].name",
                    "code": "REQUIRED",
                    "message": "Teacher first name and last name are required."
                })
            if not email:
                errors.append({
                    "field": f"teachers[{idx}].email",
                    "code": "REQUIRED",
                    "message": "Teacher email is required."
                })
            elif not cls.validate_email(email):
                errors.append({
                    "field": f"teachers[{idx}].email",
                    "code": "INVALID_EMAIL",
                    "message": f"Invalid email format: '{email}'."
                })
            elif email in seen_emails:
                errors.append({
                    "field": f"teachers[{idx}].email",
                    "code": "DUPLICATE_EMAIL",
                    "message": f"Duplicate teacher email: '{email}'."
                })
            seen_emails.add(email)
            
        return len(errors) == 0, errors

    @classmethod
    def validate_students(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        students = data.get("students", [])
        
        for idx, student in enumerate(students):
            if not student.get("first_name") or not student.get("last_name"):
                errors.append({
                    "field": f"students[{idx}].name",
                    "code": "REQUIRED",
                    "message": "Student first name and last name are required."
                })
            if not student.get("class_name") or not student.get("section_name"):
                errors.append({
                    "field": f"students[{idx}].class_section",
                    "code": "REQUIRED",
                    "message": "Student class name and section name are required."
                })
                
        return len(errors) == 0, errors

    @classmethod
    def validate_parents(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        parents = data.get("parents", [])
        if not parents:
            errors.append({
                "field": "parents",
                "code": "REQUIRED",
                "message": "At least one parent entry is required."
            })
            
        has_primary = False
        for idx, parent in enumerate(parents):
            if parent.get("is_primary"):
                has_primary = True
            if not parent.get("first_name") or not parent.get("last_name"):
                errors.append({
                    "field": f"parents[{idx}].name",
                    "code": "REQUIRED",
                    "message": "Parent first and last name are required."
                })
            # Support student link checks
                
        if not has_primary and parents:
            errors.append({
                "field": "parents",
                "code": "PRIMARY_CONTACT_REQUIRED",
                "message": "At least one parent must be marked as primary contact."
            })
            
        return len(errors) == 0, errors

    @classmethod
    def validate_fees(cls, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        errors = []
        categories = data.get("categories", [])
        if not categories:
            errors.append({
                "field": "categories",
                "code": "REQUIRED",
                "message": "At least one fee category is required."
            })
            
        for idx, cat in enumerate(categories):
            if not cat.get("name"):
                errors.append({
                    "field": f"categories[{idx}].name",
                    "code": "REQUIRED",
                    "message": "Fee category name is required."
                })
                
        plans = data.get("plans", [])
        for p_idx, plan in enumerate(plans):
            if not plan.get("name"):
                errors.append({
                    "field": f"plans[{p_idx}].name",
                    "code": "REQUIRED",
                    "message": "Fee plan template name is required."
                })
            
            items = plan.get("items", [])
            for i_idx, item in enumerate(items):
                if item.get("amount") is None or float(item.get("amount")) < 0:
                    errors.append({
                        "field": f"plans[{p_idx}].items[{i_idx}].amount",
                        "code": "INVALID_AMOUNT",
                        "message": "Fee plan item amount must be a positive number."
                    })
                if not item.get("due_date"):
                    errors.append({
                        "field": f"plans[{p_idx}].items[{i_idx}].due_date",
                        "code": "REQUIRED",
                        "message": "Fee plan item due date is required."
                    })
                    
        return len(errors) == 0, errors
