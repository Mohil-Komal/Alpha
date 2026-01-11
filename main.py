from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv
from enum import Enum
from datetime import datetime, date, timedelta

load_dotenv()

app = FastAPI(
    title="Keka HR Assistant API",
    description="AI-powered HR assistant with intent detection for timesheet, leave, projects, and team management",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Intent(str, Enum):
    VIEW_OWN_TIMESHEET = "view_own_timesheet"
    VIEW_TEAM_TIMESHEET = "view_team_timesheet"
    LOG_TIME = "log_time"
    SUBMIT_TIMESHEET = "submit_timesheet"
    
    VIEW_LEAVE_BALANCE = "view_leave_balance"
    APPLY_LEAVE = "apply_leave"
    VIEW_LEAVE_HISTORY = "view_leave_history"
    CANCEL_LEAVE = "cancel_leave"
    VIEW_TEAM_LEAVES = "view_team_leaves"
    APPROVE_LEAVE = "approve_leave"
    
    VIEW_PROJECTS = "view_projects"
    VIEW_PROJECT_DETAILS = "view_project_details"
    VIEW_PROJECT_TEAM = "view_project_team"
    
    LIST_TEAM = "list_team"
    VIEW_TEAM_MEMBER_PROFILE = "view_team_member_profile"
    VIEW_ORG_CHART = "view_org_chart"
    
    CHECK_IN = "check_in"
    CHECK_OUT = "check_out"
    VIEW_ATTENDANCE = "view_attendance"
    
    
    VIEW_PAYSLIP = "view_payslip"
    VIEW_TAX_DETAILS = "view_tax_details"
    
    VIEW_PROFILE = "view_profile"
    UPDATE_PROFILE = "update_profile"
    
   
    VIEW_HOLIDAYS = "view_holidays"
    VIEW_UPCOMING_HOLIDAYS = "view_upcoming_holidays"
    
    HELP = "help"
    GENERAL = "general"


class ChatRequest(BaseModel):
    user_id: int
    message: str
    
    class Config:
        json_schema_extra = {
            "examples": [
                {"user_id": 1, "message": "Show my timesheet"},
                {"user_id": 2, "message": "What's my leave balance?"},
                {"user_id": 3, "message": "Show timesheet of Rahul"},
            ]
        }


class TimesheetEntry(BaseModel):
    date: str
    project: str
    hours: float
    description: str
    status: str


class TimesheetData(BaseModel):
    weekStart: str
    weekEnd: str
    totalHours: float
    entries: List[TimesheetEntry]
    status: str


class LeaveBalance(BaseModel):
    casual: int
    sick: int
    earned: int
    compensatory: int


class LeaveRequest(BaseModel):
    id: int
    type: str
    start_date: str
    end_date: str
    days: int
    status: str
    reason: str


class ProjectInfo(BaseModel):
    id: int
    name: str
    client: str
    role: str
    allocation_percentage: int
    start_date: str
    end_date: Optional[str]


class TeamMember(BaseModel):
    id: int
    name: str
    designation: str
    email: str
    department: str


class AttendanceRecord(BaseModel):
    date: str
    check_in: Optional[str]
    check_out: Optional[str]
    total_hours: Optional[float]
    status: str


class PayslipSummary(BaseModel):
    month: str
    gross: float
    deductions: float
    net: float
    paid_on: str


class Holiday(BaseModel):
    date: str
    name: str
    type: str


class ChatResponse(BaseModel):
    response: str
    intent: str
    timesheetData: Optional[TimesheetData] = None
    leaveBalance: Optional[LeaveBalance] = None
    leaveHistory: Optional[List[LeaveRequest]] = None
    projects: Optional[List[ProjectInfo]] = None
    teamMembers: Optional[List[TeamMember]] = None
    attendance: Optional[List[AttendanceRecord]] = None
    payslip: Optional[PayslipSummary] = None
    holidays: Optional[List[Holiday]] = None
    suggestions: Optional[List[str]] = None


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        database=os.getenv("DB_NAME", "keka_hr"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
        cursor_factory=RealDictCursor
    )



def get_employee(user_id: int) -> Optional[dict]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM employees WHERE id = %s", (user_id,))
        result = cur.fetchone()
        cur.close()
        conn.close()
        return dict(result) if result else None
    except Exception as e:
        print(f"DB Error: {e}")
        # Return dummy data for testing
        return DUMMY_EMPLOYEES.get(user_id)


def get_timesheet(user_id: int, week_offset: int = 0) -> Optional[TimesheetData]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        today = date.today()
        week_start = today - timedelta(days=today.weekday() + (week_offset * 7))
        week_end = week_start + timedelta(days=6)
        
        cur.execute("""
            SELECT t.*, p.name as project_name 
            FROM timesheets t 
            JOIN projects p ON t.project_id = p.id
            WHERE t.employee_id = %s 
            AND t.date BETWEEN %s AND %s
            ORDER BY t.date
        """, (user_id, week_start, week_end))
        
        entries = cur.fetchall()
        cur.close()
        conn.close()
        
        if not entries:
            return None
            
        return TimesheetData(
            weekStart=str(week_start),
            weekEnd=str(week_end),
            totalHours=sum(e['hours'] for e in entries),
            entries=[TimesheetEntry(
                date=str(e['date']),
                project=e['project_name'],
                hours=e['hours'],
                description=e['description'],
                status=e['status']
            ) for e in entries],
            status="submitted" if all(e['status'] == 'submitted' for e in entries) else "draft"
        )
    except Exception as e:
        print(f"DB Error: {e}")
        return DUMMY_TIMESHEETS.get(user_id)


def get_leave_balance(user_id: int) -> Optional[LeaveBalance]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM leave_balances WHERE employee_id = %s", (user_id,))
        result = cur.fetchone()
        cur.close()
        conn.close()
        
        if result:
            return LeaveBalance(**result)
        return None
    except Exception as e:
        print(f"DB Error: {e}")
        return DUMMY_LEAVE_BALANCE.get(user_id)


def get_leave_history(user_id: int) -> List[LeaveRequest]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT * FROM leave_requests 
            WHERE employee_id = %s 
            ORDER BY start_date DESC 
            LIMIT 10
        """, (user_id,))
        results = cur.fetchall()
        cur.close()
        conn.close()
        return [LeaveRequest(**r) for r in results]
    except Exception as e:
        print(f"DB Error: {e}")
        return DUMMY_LEAVE_HISTORY.get(user_id, [])


def get_projects(user_id: int) -> List[ProjectInfo]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.*, pa.role, pa.allocation_percentage, pa.start_date as alloc_start, pa.end_date as alloc_end
            FROM projects p
            JOIN project_allocations pa ON p.id = pa.project_id
            WHERE pa.employee_id = %s AND pa.is_active = true
        """, (user_id,))
        results = cur.fetchall()
        cur.close()
        conn.close()
        return [ProjectInfo(
            id=r['id'],
            name=r['name'],
            client=r['client'],
            role=r['role'],
            allocation_percentage=r['allocation_percentage'],
            start_date=str(r['alloc_start']),
            end_date=str(r['alloc_end']) if r['alloc_end'] else None
        ) for r in results]
    except Exception as e:
        print(f"DB Error: {e}")
        return DUMMY_PROJECTS.get(user_id, [])


def get_team_members(manager_id: int) -> List[TeamMember]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, name, designation, email, department 
            FROM employees 
            WHERE manager_id = %s
        """, (manager_id,))
        results = cur.fetchall()
        cur.close()
        conn.close()
        return [TeamMember(**r) for r in results]
    except Exception as e:
        print(f"DB Error: {e}")
        return DUMMY_TEAM_MEMBERS.get(manager_id, [])


def get_team_leaves(manager_id: int) -> List[dict]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT lr.*, e.name as employee_name
            FROM leave_requests lr
            JOIN employees e ON lr.employee_id = e.id
            WHERE e.manager_id = %s 
            AND lr.status = 'pending'
            ORDER BY lr.start_date
        """, (manager_id,))
        results = cur.fetchall()
        cur.close()
        conn.close()
        return [dict(r) for r in results]
    except Exception as e:
        print(f"DB Error: {e}")
        return DUMMY_TEAM_LEAVES.get(manager_id, [])


def get_attendance(user_id: int, days: int = 7) -> List[AttendanceRecord]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT * FROM attendance 
            WHERE employee_id = %s 
            ORDER BY date DESC 
            LIMIT %s
        """, (user_id, days))
        results = cur.fetchall()
        cur.close()
        conn.close()
        return [AttendanceRecord(**r) for r in results]
    except Exception as e:
        print(f"DB Error: {e}")
        return DUMMY_ATTENDANCE.get(user_id, [])


def get_payslip(user_id: int, month: Optional[str] = None) -> Optional[PayslipSummary]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        if month:
            cur.execute("SELECT * FROM payslips WHERE employee_id = %s AND month = %s", (user_id, month))
        else:
            cur.execute("SELECT * FROM payslips WHERE employee_id = %s ORDER BY month DESC LIMIT 1", (user_id,))
        result = cur.fetchone()
        cur.close()
        conn.close()
        
        if result:
            return PayslipSummary(**result)
        return None
    except Exception as e:
        print(f"DB Error: {e}")
        return DUMMY_PAYSLIPS.get(user_id)


def get_holidays(upcoming_only: bool = False) -> List[Holiday]:
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        if upcoming_only:
            cur.execute("SELECT * FROM holidays WHERE date >= CURRENT_DATE ORDER BY date LIMIT 5")
        else:
            cur.execute("SELECT * FROM holidays WHERE EXTRACT(YEAR FROM date) = EXTRACT(YEAR FROM CURRENT_DATE) ORDER BY date")
        results = cur.fetchall()
        cur.close()
        conn.close()
        return [Holiday(**r) for r in results]
    except Exception as e:
        print(f"DB Error: {e}")
        return DUMMY_HOLIDAYS



def detect_intent(message: str, user_role: str) -> tuple[Intent, Optional[str], dict]:
    msg = message.lower().strip()
    params = {}
    
    # Help
    if any(kw in msg for kw in ["help", "what can you do", "commands", "options"]):
        return Intent.HELP, None, params
    
    # Timesheet intents
    if any(kw in msg for kw in ["my timesheet", "my hours", "show timesheet", "timesheet for today", "this week timesheet"]):
        return Intent.VIEW_OWN_TIMESHEET, None, params
    
    if any(kw in msg for kw in ["log time", "add hours", "record time", "enter hours"]):
        return Intent.LOG_TIME, None, params
    
    if any(kw in msg for kw in ["submit timesheet", "submit my timesheet", "send timesheet"]):
        return Intent.SUBMIT_TIMESHEET, None, params
    
    # Team timesheet (manager only)
    if any(kw in msg for kw in ["timesheet of", "hours of", "attendance of"]):
        if user_role not in ['team_lead', 'manager', 'hr']:
            return Intent.GENERAL, "unauthorized", params
        # Extract name
        for pattern in ["timesheet of ", "hours of ", "attendance of "]:
            if pattern in msg:
                name = msg.split(pattern)[1].split()[0] if pattern in msg else None
                if name:
                    params['member_name'] = name
                    return Intent.VIEW_TEAM_TIMESHEET, name, params
        return Intent.LIST_TEAM, None, params
    
    # Leave intents
    if any(kw in msg for kw in ["leave balance", "leaves left", "remaining leaves", "how many leaves"]):
        return Intent.VIEW_LEAVE_BALANCE, None, params
    
    if any(kw in msg for kw in ["apply leave", "request leave", "take leave", "book leave", "apply for leave"]):
        return Intent.APPLY_LEAVE, None, params
    
    if any(kw in msg for kw in ["leave history", "past leaves", "my leaves", "leave requests"]):
        return Intent.VIEW_LEAVE_HISTORY, None, params
    
    if any(kw in msg for kw in ["cancel leave", "withdraw leave", "delete leave request"]):
        return Intent.CANCEL_LEAVE, None, params
    
    if any(kw in msg for kw in ["team leaves", "pending leaves", "leaves to approve", "team leave requests"]):
        if user_role not in ['team_lead', 'manager', 'hr']:
            return Intent.GENERAL, "unauthorized", params
        return Intent.VIEW_TEAM_LEAVES, None, params
    
    if any(kw in msg for kw in ["approve leave", "reject leave"]):
        if user_role not in ['team_lead', 'manager', 'hr']:
            return Intent.GENERAL, "unauthorized", params
        return Intent.APPROVE_LEAVE, None, params
    
    # Project intents
    if any(kw in msg for kw in ["my projects", "assigned projects", "project list", "what projects"]):
        return Intent.VIEW_PROJECTS, None, params
    
    if "project details" in msg or "about project" in msg:
        return Intent.VIEW_PROJECT_DETAILS, None, params
    
    if any(kw in msg for kw in ["project team", "who is working on", "project members"]):
        return Intent.VIEW_PROJECT_TEAM, None, params
    
    # Team intents
    if any(kw in msg for kw in ["my team", "team members", "who reports to me", "direct reports"]):
        if user_role not in ['team_lead', 'manager', 'hr']:
            return Intent.GENERAL, "unauthorized", params
        return Intent.LIST_TEAM, None, params
    
    if any(kw in msg for kw in ["profile of", "details of", "info about"]):
        for pattern in ["profile of ", "details of ", "info about "]:
            if pattern in msg:
                name = msg.split(pattern)[1].split()[0] if pattern in msg else None
                if name:
                    params['member_name'] = name
                    return Intent.VIEW_TEAM_MEMBER_PROFILE, name, params
        return Intent.LIST_TEAM, None, params
    
    if any(kw in msg for kw in ["org chart", "organization chart", "reporting structure", "hierarchy"]):
        return Intent.VIEW_ORG_CHART, None, params
    
    # Attendance intents
    if any(kw in msg for kw in ["check in", "punch in", "clock in", "start work"]):
        return Intent.CHECK_IN, None, params
    
    if any(kw in msg for kw in ["check out", "punch out", "clock out", "end work"]):
        return Intent.CHECK_OUT, None, params
    
    if any(kw in msg for kw in ["my attendance", "attendance record", "attendance history"]):
        return Intent.VIEW_ATTENDANCE, None, params
    
    # Payroll intents
    if any(kw in msg for kw in ["payslip", "salary slip", "pay statement", "my salary"]):
        return Intent.VIEW_PAYSLIP, None, params
    
    if any(kw in msg for kw in ["tax details", "tax deductions", "form 16", "tds"]):
        return Intent.VIEW_TAX_DETAILS, None, params
    
    # Profile intents
    if any(kw in msg for kw in ["my profile", "my details", "my info", "about me"]):
        return Intent.VIEW_PROFILE, None, params
    
    if any(kw in msg for kw in ["update profile", "change details", "edit profile"]):
        return Intent.UPDATE_PROFILE, None, params
    
    # Holiday intents
    if any(kw in msg for kw in ["upcoming holidays", "next holiday", "holidays coming up"]):
        return Intent.VIEW_UPCOMING_HOLIDAYS, None, params
    
    if any(kw in msg for kw in ["holidays", "holiday list", "all holidays", "holiday calendar"]):
        return Intent.VIEW_HOLIDAYS, None, params
    
    return Intent.GENERAL, None, params


# ==================== AI RESPONSE ====================

def get_ai_response(message: str, user: dict, context: str = "") -> str:
    system_prompt = f"""
    You are an HR assistant for Keka HRMS.
    User: {user['name']} ({user['designation']}, Role: {user['role']}, Department: {user['department']})
    {context}
    Be concise, professional, and helpful. If you can't help with something, suggest what the user can do instead.
    """
    
    # Try OpenAI first
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        try:
            import openai
            openai.api_key = openai_key
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                max_tokens=500
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"OpenAI error: {e}")
    
    # Fallback to Google GenAI
    genai_key = os.getenv("GOOGLE_API_KEY")
    if genai_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=genai_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(f"{system_prompt}\n\nUser: {message}")
            return response.text
        except Exception as e:
            print(f"GenAI error: {e}")
    
    return "I understand you're asking about: " + message + ". However, AI service is currently unavailable. Please try specific commands like 'show my timesheet', 'leave balance', or 'my projects'."


# ==================== DUMMY DATA ====================

DUMMY_EMPLOYEES = {
    1: {"id": 1, "name": "Priya Sharma", "email": "priya.sharma@company.com", "designation": "Senior Developer", "role": "team_lead", "department": "Engineering", "manager_id": None, "joining_date": "2021-03-15"},
    2: {"id": 2, "name": "Rahul Verma", "email": "rahul.verma@company.com", "designation": "Software Developer", "role": "employee", "department": "Engineering", "manager_id": 1, "joining_date": "2022-06-01"},
    3: {"id": 3, "name": "Anita Desai", "email": "anita.desai@company.com", "designation": "QA Engineer", "role": "employee", "department": "Engineering", "manager_id": 1, "joining_date": "2022-08-15"},
    4: {"id": 4, "name": "Vikram Singh", "email": "vikram.singh@company.com", "designation": "Engineering Manager", "role": "manager", "department": "Engineering", "manager_id": None, "joining_date": "2020-01-10"},
    5: {"id": 5, "name": "Meera Patel", "email": "meera.patel@company.com", "designation": "HR Manager", "role": "hr", "department": "Human Resources", "manager_id": None, "joining_date": "2019-11-20"},
}

DUMMY_TIMESHEETS = {
    1: TimesheetData(
        weekStart="2025-01-06",
        weekEnd="2025-01-12",
        totalHours=42.5,
        entries=[
            TimesheetEntry(date="2025-01-06", project="Project Alpha", hours=8.5, description="Feature development - user auth module", status="submitted"),
            TimesheetEntry(date="2025-01-07", project="Project Alpha", hours=8.0, description="Code review and bug fixes", status="submitted"),
            TimesheetEntry(date="2025-01-08", project="Project Beta", hours=9.0, description="API integration", status="submitted"),
            TimesheetEntry(date="2025-01-09", project="Project Alpha", hours=8.0, description="Sprint planning and documentation", status="submitted"),
            TimesheetEntry(date="2025-01-10", project="Project Beta", hours=9.0, description="Testing and deployment", status="submitted"),
        ],
        status="submitted"
    ),
    2: TimesheetData(
        weekStart="2025-01-06",
        weekEnd="2025-01-12",
        totalHours=38.0,
        entries=[
            TimesheetEntry(date="2025-01-06", project="Project Alpha", hours=8.0, description="Frontend development", status="draft"),
            TimesheetEntry(date="2025-01-07", project="Project Alpha", hours=7.5, description="UI components", status="draft"),
            TimesheetEntry(date="2025-01-08", project="Project Alpha", hours=8.0, description="Bug fixes", status="draft"),
            TimesheetEntry(date="2025-01-09", project="Project Gamma", hours=7.0, description="Research and POC", status="draft"),
            TimesheetEntry(date="2025-01-10", project="Project Gamma", hours=7.5, description="Implementation", status="draft"),
        ],
        status="draft"
    ),
    3: TimesheetData(
        weekStart="2025-01-06",
        weekEnd="2025-01-12",
        totalHours=40.0,
        entries=[
            TimesheetEntry(date="2025-01-06", project="Project Alpha", hours=8.0, description="Test case development", status="submitted"),
            TimesheetEntry(date="2025-01-07", project="Project Alpha", hours=8.0, description="Regression testing", status="submitted"),
            TimesheetEntry(date="2025-01-08", project="Project Beta", hours=8.0, description="Integration testing", status="submitted"),
            TimesheetEntry(date="2025-01-09", project="Project Beta", hours=8.0, description="Bug verification", status="submitted"),
            TimesheetEntry(date="2025-01-10", project="Project Alpha", hours=8.0, description="UAT support", status="submitted"),
        ],
        status="submitted"
    ),
}

DUMMY_LEAVE_BALANCE = {
    1: LeaveBalance(casual=8, sick=5, earned=12, compensatory=2),
    2: LeaveBalance(casual=6, sick=7, earned=8, compensatory=0),
    3: LeaveBalance(casual=4, sick=6, earned=10, compensatory=1),
    4: LeaveBalance(casual=10, sick=7, earned=15, compensatory=3),
    5: LeaveBalance(casual=12, sick=7, earned=18, compensatory=0),
}

DUMMY_LEAVE_HISTORY = {
    1: [
        LeaveRequest(id=101, type="casual", start_date="2024-12-24", end_date="2024-12-26", days=3, status="approved", reason="Christmas vacation"),
        LeaveRequest(id=102, type="sick", start_date="2024-11-15", end_date="2024-11-15", days=1, status="approved", reason="Not feeling well"),
    ],
    2: [
        LeaveRequest(id=201, type="earned", start_date="2024-12-30", end_date="2025-01-01", days=3, status="approved", reason="New Year celebration"),
        LeaveRequest(id=202, type="casual", start_date="2025-01-20", end_date="2025-01-21", days=2, status="pending", reason="Personal work"),
    ],
    3: [
        LeaveRequest(id=301, type="sick", start_date="2024-12-10", end_date="2024-12-11", days=2, status="approved", reason="Fever"),
    ],
}

DUMMY_PROJECTS = {
    1: [
        ProjectInfo(id=1, name="Project Alpha", client="TechCorp Inc.", role="Tech Lead", allocation_percentage=60, start_date="2024-01-15", end_date=None),
        ProjectInfo(id=2, name="Project Beta", client="FinanceHub", role="Developer", allocation_percentage=40, start_date="2024-06-01", end_date="2025-03-31"),
    ],
    2: [
        ProjectInfo(id=1, name="Project Alpha", client="TechCorp Inc.", role="Frontend Developer", allocation_percentage=80, start_date="2024-03-01", end_date=None),
        ProjectInfo(id=3, name="Project Gamma", client="RetailMax", role="Developer", allocation_percentage=20, start_date="2024-10-01", end_date="2025-02-28"),
    ],
    3: [
        ProjectInfo(id=1, name="Project Alpha", client="TechCorp Inc.", role="QA Lead", allocation_percentage=50, start_date="2024-02-01", end_date=None),
        ProjectInfo(id=2, name="Project Beta", client="FinanceHub", role="QA Engineer", allocation_percentage=50, start_date="2024-06-01", end_date="2025-03-31"),
    ],
}

DUMMY_TEAM_MEMBERS = {
    1: [
        TeamMember(id=2, name="Rahul Verma", designation="Software Developer", email="rahul.verma@company.com", department="Engineering"),
        TeamMember(id=3, name="Anita Desai", designation="QA Engineer", email="anita.desai@company.com", department="Engineering"),
    ],
    4: [
        TeamMember(id=1, name="Priya Sharma", designation="Senior Developer", email="priya.sharma@company.com", department="Engineering"),
        TeamMember(id=2, name="Rahul Verma", designation="Software Developer", email="rahul.verma@company.com", department="Engineering"),
        TeamMember(id=3, name="Anita Desai", designation="QA Engineer", email="anita.desai@company.com", department="Engineering"),
    ],
}

DUMMY_TEAM_LEAVES = {
    1: [
        {"id": 202, "employee_id": 2, "employee_name": "Rahul Verma", "type": "casual", "start_date": "2025-01-20", "end_date": "2025-01-21", "days": 2, "status": "pending", "reason": "Personal work"},
    ],
    4: [
        {"id": 202, "employee_id": 2, "employee_name": "Rahul Verma", "type": "casual", "start_date": "2025-01-20", "end_date": "2025-01-21", "days": 2, "status": "pending", "reason": "Personal work"},
    ],
}

DUMMY_ATTENDANCE = {
    1: [
        AttendanceRecord(date="2025-01-10", check_in="09:15", check_out="18:30", total_hours=9.25, status="present"),
        AttendanceRecord(date="2025-01-09", check_in="09:00", check_out="18:00", total_hours=9.0, status="present"),
        AttendanceRecord(date="2025-01-08", check_in="09:30", check_out="19:00", total_hours=9.5, status="present"),
        AttendanceRecord(date="2025-01-07", check_in="09:10", check_out="18:15", total_hours=9.08, status="present"),
        AttendanceRecord(date="2025-01-06", check_in="09:05", check_out="18:00", total_hours=8.92, status="present"),
    ],
    2: [
        AttendanceRecord(date="2025-01-10", check_in="09:45", check_out="18:00", total_hours=8.25, status="present"),
        AttendanceRecord(date="2025-01-09", check_in="09:30", check_out="17:45", total_hours=8.25, status="present"),
        AttendanceRecord(date="2025-01-08", check_in="10:00", check_out="18:30", total_hours=8.5, status="late"),
        AttendanceRecord(date="2025-01-07", check_in="09:15", check_out="18:00", total_hours=8.75, status="present"),
        AttendanceRecord(date="2025-01-06", check_in="09:00", check_out="17:30", total_hours=8.5, status="present"),
    ],
}

DUMMY_PAYSLIPS = {
    1: PayslipSummary(month="December 2024", gross=125000.00, deductions=28750.00, net=96250.00, paid_on="2024-12-28"),
    2: PayslipSummary(month="December 2024", gross=85000.00, deductions=17850.00, net=67150.00, paid_on="2024-12-28"),
    3: PayslipSummary(month="December 2024", gross=75000.00, deductions=15000.00, net=60000.00, paid_on="2024-12-28"),
    4: PayslipSummary(month="December 2024", gross=175000.00, deductions=45500.00, net=129500.00, paid_on="2024-12-28"),
    5: PayslipSummary(month="December 2024", gross=150000.00, deductions=37500.00, net=112500.00, paid_on="2024-12-28"),
}

DUMMY_HOLIDAYS = [
    Holiday(date="2025-01-14", name="Makar Sankranti", type="national"),
    Holiday(date="2025-01-26", name="Republic Day", type="national"),
    Holiday(date="2025-03-14", name="Holi", type="national"),
    Holiday(date="2025-04-14", name="Ambedkar Jayanti", type="national"),
    Holiday(date="2025-04-18", name="Good Friday", type="national"),
    Holiday(date="2025-05-01", name="May Day", type="national"),
    Holiday(date="2025-08-15", name="Independence Day", type="national"),
    Holiday(date="2025-10-02", name="Gandhi Jayanti", type="national"),
    Holiday(date="2025-10-20", name="Dussehra", type="national"),
    Holiday(date="2025-11-01", name="Diwali", type="national"),
    Holiday(date="2025-12-25", name="Christmas", type="national"),
]


# ==================== HELP TEXT ====================

HELP_TEXT = """
🤖 **Keka HR Assistant - Available Commands**

**📋 Timesheet:**
• "Show my timesheet" - View your current week timesheet
• "Log time" - Add time entry (coming soon)
• "Submit timesheet" - Submit your timesheet for approval

**🏖️ Leave:**
• "Leave balance" - Check remaining leaves
• "Leave history" - View past leave requests
• "Apply leave" - Request new leave (coming soon)
• "Cancel leave" - Withdraw pending request

**📊 Projects:**
• "My projects" - View assigned projects
• "Project details" - Get project information

**👥 Team (Managers only):**
• "My team" - List your team members
• "Timesheet of [name]" - View team member's timesheet
• "Team leaves" - View pending leave requests

**⏰ Attendance:**
• "Check in" / "Check out" - Log attendance
• "My attendance" - View attendance history

**💰 Payroll:**
• "My payslip" - View latest payslip
• "Tax details" - View tax information

**📅 Holidays:**
• "Upcoming holidays" - Next 5 holidays
• "Holiday list" - Full year holidays

**👤 Profile:**
• "My profile" - View your details
"""


# ==================== MAIN CHAT ENDPOINT ====================

@app.post("/chat", response_model=ChatResponse, summary="Main Chat Endpoint", 
          description="Send a message to the HR assistant and get intent-based responses with relevant data")
async def chat(request: ChatRequest):
    """
    Main chat endpoint that processes user messages and returns appropriate HR data.
    
    **Example requests:**
    - `{"user_id": 1, "message": "Show my timesheet"}` - View own timesheet
    - `{"user_id": 1, "message": "What's my leave balance?"}` - Check leave balance
    - `{"user_id": 1, "message": "Show timesheet of Rahul"}` - View team member timesheet (managers only)
    - `{"user_id": 2, "message": "My projects"}` - View assigned projects
    - `{"user_id": 4, "message": "Team leaves"}` - View pending leaves (managers only)
    """
    user = get_employee(request.user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with ID {request.user_id} not found")
    
    intent, extra, params = detect_intent(request.message, user['role'])
    
    response_data = ChatResponse(
        response="",
        intent=intent.value,
        suggestions=[]
    )
    
    # Handle each intent
    if intent == Intent.HELP:
        response_data.response = HELP_TEXT
        response_data.suggestions = ["Show my timesheet", "Leave balance", "My projects"]
    
    elif intent == Intent.VIEW_OWN_TIMESHEET:
        timesheet = get_timesheet(request.user_id)
        response_data.timesheetData = timesheet
        if timesheet:
            response_data.response = f"📋 Here's your timesheet for **{timesheet.weekStart}** to **{timesheet.weekEnd}**.\n\n**Total Hours:** {timesheet.totalHours}h | **Status:** {timesheet.status.title()}"
            if timesheet.status == "draft":
                response_data.suggestions = ["Submit timesheet", "Log more time"]
        else:
            response_data.response = "❌ No timesheet entries found for this week. Would you like to log some time?"
            response_data.suggestions = ["Log time", "View last week"]
    
    elif intent == Intent.VIEW_TEAM_TIMESHEET:
        team = get_team_members(request.user_id)
        member = next((m for m in team if extra and extra.lower() in m.name.lower()), None)
        if member:
            timesheet = get_timesheet(member.id)
            response_data.timesheetData = timesheet
            if timesheet:
                response_data.response = f"📋 Here's **{member.name}'s** timesheet for {timesheet.weekStart} to {timesheet.weekEnd}.\n\n**Total Hours:** {timesheet.totalHours}h | **Status:** {timesheet.status.title()}"
            else:
                response_data.response = f"❌ No timesheet found for {member.name} this week."
        else:
            response_data.teamMembers = team
            names = ", ".join([m.name for m in team])
            response_data.response = f"🔍 Member '{extra}' not found in your team.\n\n**Your team members:** {names}"
            response_data.suggestions = [f"Timesheet of {team[0].name}"] if team else []
    
    elif intent == Intent.VIEW_LEAVE_BALANCE:
        balance = get_leave_balance(request.user_id)
        response_data.leaveBalance = balance
        if balance:
            total = balance.casual + balance.sick + balance.earned + balance.compensatory
            response_data.response = f"🏖️ **Your Leave Balance:**\n\n• Casual: **{balance.casual}** days\n• Sick: **{balance.sick}** days\n• Earned: **{balance.earned}** days\n• Compensatory: **{balance.compensatory}** days\n\n**Total Available:** {total} days"
        else:
            response_data.response = "❌ Could not fetch leave balance. Please contact HR."
        response_data.suggestions = ["Apply leave", "Leave history"]
    
    elif intent == Intent.VIEW_LEAVE_HISTORY:
        history = get_leave_history(request.user_id)
        response_data.leaveHistory = history
        if history:
            response_data.response = f"📜 **Your Leave History (Last 10):**\n\n" + "\n".join([
                f"• {l.type.title()} ({l.start_date} to {l.end_date}) - {l.days} day(s) - **{l.status.upper()}**"
                for l in history
            ])
        else:
            response_data.response = "📜 No leave history found."
        response_data.suggestions = ["Apply leave", "Leave balance"]
    
    elif intent == Intent.VIEW_TEAM_LEAVES:
        team_leaves = get_team_leaves(request.user_id)
        if team_leaves:
            response_data.response = f"📋 **Pending Leave Requests ({len(team_leaves)}):**\n\n" + "\n".join([
                f"• **{l['employee_name']}** - {l['type'].title()} ({l['start_date']} to {l['end_date']}) - {l['days']} day(s)\n  Reason: {l['reason']}"
                for l in team_leaves
            ])
            response_data.suggestions = ["Approve leave", "Reject leave"]
        else:
            response_data.response = "✅ No pending leave requests from your team!"
    
    elif intent == Intent.VIEW_PROJECTS:
        projects = get_projects(request.user_id)
        response_data.projects = projects
        if projects:
            response_data.response = f"📊 **Your Projects ({len(projects)}):**\n\n" + "\n".join([
                f"• **{p.name}** ({p.client})\n  Role: {p.role} | Allocation: {p.allocation_percentage}%"
                for p in projects
            ])
        else:
            response_data.response = "❌ No active project allocations found."
        response_data.suggestions = ["Log time", "View timesheet"]
    
    elif intent == Intent.LIST_TEAM:
        team = get_team_members(request.user_id)
        response_data.teamMembers = team
        if team:
            response_data.response = f"👥 **Your Team Members ({len(team)}):**\n\n" + "\n".join([
                f"• **{m.name}** - {m.designation}\n  📧 {m.email}"
                for m in team
            ])
            response_data.suggestions = [f"Timesheet of {team[0].name}", "Team leaves"]
        else:
            response_data.response = "❌ No direct reports found."
    
    elif intent == Intent.VIEW_ATTENDANCE:
        attendance = get_attendance(request.user_id)
        response_data.attendance = attendance
        if attendance:
            response_data.response = f"⏰ **Your Attendance (Last 5 days):**\n\n" + "\n".join([
                f"• {a.date}: {a.check_in or '-'} → {a.check_out or '-'} ({a.total_hours or 0:.1f}h) - {a.status.upper()}"
                for a in attendance
            ])
        else:
            response_data.response = "❌ No attendance records found."
        response_data.suggestions = ["Check in", "Check out"]
    
    elif intent == Intent.CHECK_IN:
        current_time = datetime.now().strftime("%H:%M")
        response_data.response = f"✅ **Check-in recorded at {current_time}!**\n\nHave a productive day, {user['name'].split()[0]}! 💪"
        response_data.suggestions = ["My attendance", "My timesheet"]
    
    elif intent == Intent.CHECK_OUT:
        current_time = datetime.now().strftime("%H:%M")
        response_data.response = f"✅ **Check-out recorded at {current_time}!**\n\nGreat work today, {user['name'].split()[0]}! See you tomorrow! 👋"
        response_data.suggestions = ["My attendance", "My timesheet"]
    
    elif intent == Intent.VIEW_PAYSLIP:
        payslip = get_payslip(request.user_id)
        response_data.payslip = payslip
        if payslip:
            response_data.response = f"💰 **Payslip for {payslip.month}:**\n\n• Gross Salary: ₹{payslip.gross:,.2f}\n• Deductions: ₹{payslip.deductions:,.2f}\n• **Net Pay: ₹{payslip.net:,.2f}**\n\nPaid on: {payslip.paid_on}"
        else:
            response_data.response = "❌ No payslip found. Please contact HR."
        response_data.suggestions = ["Tax details", "Leave balance"]
    
    elif intent == Intent.VIEW_HOLIDAYS:
        holidays = get_holidays(upcoming_only=False)
        response_data.holidays = holidays
        response_data.response = f"📅 **Holidays in 2025 ({len(holidays)}):**\n\n" + "\n".join([
            f"• {h.date} - **{h.name}** ({h.type})"
            for h in holidays
        ])
        response_data.suggestions = ["Upcoming holidays", "Apply leave"]
    
    elif intent == Intent.VIEW_UPCOMING_HOLIDAYS:
        today = date.today()
        holidays = [h for h in get_holidays() if h.date >= str(today)][:5]
        response_data.holidays = holidays
        if holidays:
            response_data.response = f"📅 **Upcoming Holidays:**\n\n" + "\n".join([
                f"• {h.date} - **{h.name}**"
                for h in holidays
            ])
        else:
            response_data.response = "No upcoming holidays found."
        response_data.suggestions = ["All holidays", "Apply leave"]
    
    elif intent == Intent.VIEW_PROFILE:
        response_data.response = f"""👤 **Your Profile:**

• **Name:** {user['name']}
• **Email:** {user['email']}
• **Designation:** {user['designation']}
• **Department:** {user['department']}
• **Role:** {user['role'].replace('_', ' ').title()}
• **Joined:** {user.get('joining_date', 'N/A')}"""
        response_data.suggestions = ["Update profile", "My projects"]
    
    elif extra == "unauthorized":
        response_data.response = "**Access Denied**\n\nYou don't have permission to access this feature. Only managers, team leads, and HR can view team member data."
        response_data.suggestions = ["My timesheet", "My projects", "Help"]
    
    elif intent == Intent.APPLY_LEAVE:
        response_data.response = " **Apply for Leave**\n\nTo apply for leave, please use the Keka portal or provide:\n• Leave type (Casual/Sick/Earned)\n• Start date\n• End date\n• Reason\n\n*Example: 'Apply casual leave from 20 Jan to 21 Jan for personal work'*"
        response_data.suggestions = ["Leave balance", "Leave history"]
    
    elif intent == Intent.LOG_TIME:
        projects = get_projects(request.user_id)
        project_names = ", ".join([p.name for p in projects]) if projects else "No projects"
        response_data.response = f"⏱️ **Log Time Entry**\n\nYour projects: {project_names}\n\nTo log time, please provide:\n• Project name\n• Hours worked\n• Description\n\n*Example: 'Log 8 hours on Project Alpha for feature development'*"
        response_data.suggestions = ["View timesheet", "Submit timesheet"]
    
    elif intent == Intent.SUBMIT_TIMESHEET:
        timesheet = get_timesheet(request.user_id)
        if timesheet and timesheet.status == "draft":
            response_data.response = f"✅ **Timesheet Submitted!**\n\nYour timesheet for {timesheet.weekStart} to {timesheet.weekEnd} ({timesheet.totalHours}h) has been submitted for approval."
        elif timesheet and timesheet.status == "submitted":
            response_data.response = f"ℹ️ Your timesheet is already submitted and pending approval."
        else:
            response_data.response = "❌ No draft timesheet found to submit. Please log some time first."
        response_data.suggestions = ["View timesheet", "Log time"]
    
    else:
        # General intent - use AI
        response_data.response = get_ai_response(request.message, user)
        response_data.suggestions = ["Help", "My timesheet", "Leave balance"]
    
    return response_data


# ==================== UTILITY ENDPOINTS ====================

@app.get("/employees", summary="List All Employees", description="Get list of all employees (for testing)")
async def list_employees():
    """List all employees with their roles for testing purposes."""
    return {
        "employees": [
            {"id": k, "name": v["name"], "role": v["role"], "designation": v["designation"]} 
            for k, v in DUMMY_EMPLOYEES.items()
        ],
        "note": "Use these user_ids in the /chat endpoint"
    }


@app.get("/intents", summary="List All Intents", description="Get list of all supported intents")
async def list_intents():
    """List all supported intents with example phrases."""
    return {
        "intents": [
            {"intent": "view_own_timesheet", "examples": ["Show my timesheet", "My hours this week"]},
            {"intent": "view_team_timesheet", "examples": ["Timesheet of Rahul", "Show hours of Anita"], "requires": "manager/team_lead"},
            {"intent": "view_leave_balance", "examples": ["Leave balance", "How many leaves left?"]},
            {"intent": "apply_leave", "examples": ["Apply leave", "Request time off"]},
            {"intent": "view_leave_history", "examples": ["Leave history", "My past leaves"]},
            {"intent": "view_team_leaves", "examples": ["Team leaves", "Pending approvals"], "requires": "manager/team_lead"},
            {"intent": "view_projects", "examples": ["My projects", "What am I working on?"]},
            {"intent": "list_team", "examples": ["My team", "Who reports to me?"], "requires": "manager/team_lead"},
            {"intent": "check_in", "examples": ["Check in", "Punch in", "Clock in"]},
            {"intent": "check_out", "examples": ["Check out", "Punch out", "Clock out"]},
            {"intent": "view_attendance", "examples": ["My attendance", "Attendance history"]},
            {"intent": "view_payslip", "examples": ["My payslip", "Salary slip"]},
            {"intent": "view_holidays", "examples": ["Holidays", "Holiday list"]},
            {"intent": "view_upcoming_holidays", "examples": ["Upcoming holidays", "Next holiday"]},
            {"intent": "view_profile", "examples": ["My profile", "My details"]},
            {"intent": "help", "examples": ["Help", "What can you do?"]},
        ]
    }


@app.get("/health", summary="Health Check")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
