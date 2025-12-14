import streamlit as st
import pandas as pd
import random
from collections import defaultdict
import io
from datetime import datetime, timedelta
import base64
import hashlib
import json

# Try to import optional visualization libraries
try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

# Try to import PDF generation libraries
try:
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

# Page configuration
st.set_page_config(
    page_title="Smart Timetable Generator Pro", 
    page_icon="🎓", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better UI
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .section-box {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 8px;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
    }
    .login-box {
        background: white;
        padding: 2rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        max-width: 400px;
        margin: 2rem auto;
    }
    .user-badge {
        background: #28a745;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.9rem;
        display: inline-block;
        margin: 0.5rem 0;
    }
    .admin-badge {
        background: #dc3545;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.9rem;
        display: inline-block;
        margin: 0.5rem 0;
    }
    .pending-badge {
        background: #ffc107;
        color: black;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.9rem;
        display: inline-block;
        margin: 0.5rem 0;
    }
    .success-message {
        background: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .warning-message {
        background: #fff3cd;
        border: 1px solid #ffeaa7;
        color: #856404;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .error-message {
        background: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state for authentication
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user_role' not in st.session_state:
    st.session_state.user_role = None
if 'current_user' not in st.session_state:
    st.session_state.current_user = None
if 'users_db' not in st.session_state:
    st.session_state.users_db = {}
if 'pending_registrations' not in st.session_state:
    st.session_state.pending_registrations = {}
if 'institution_settings' not in st.session_state:
    st.session_state.institution_settings = {}

# Initialize other session state variables
if 'timetables' not in st.session_state:
    st.session_state.timetables = {}
if 'teacher_data' not in st.session_state:
    st.session_state.teacher_data = []
if 'room_data' not in st.session_state:
    st.session_state.room_data = []
if 'conflicts' not in st.session_state:
    st.session_state.conflicts = []
if 'placed_tasks' not in st.session_state:
    st.session_state.placed_tasks = 0
if 'audit_log' not in st.session_state:
    st.session_state.audit_log = []

# Initialize default admin account
if not st.session_state.users_db:
    admin_password = hashlib.sha256("admin123".encode()).hexdigest()
    st.session_state.users_db = {
        "admin": {
            "password": admin_password,
            "role": "admin",
            "email": "admin@institution.edu",
            "full_name": "System Administrator",
            "department": "IT",
            "phone": "",
            "employee_id": "ADMIN001",
            "date_joined": datetime.now().isoformat(),
            "status": "active",
            "permissions": ["all"]
        }
    }

# Constants
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
PERIODS_PER_DAY = 8
YEARS = ["1st Year", "2nd Year", "3rd Year", "4th Year"]
SUBJECT_TYPES = ["Theory", "Lab", "Elective", "Core", "Project"]
ROOM_TYPES = ["Classroom", "Lab", "Auditorium", "Seminar Hall"]
DEPARTMENTS = ["Computer Science", "Electronics", "Mechanical", "Civil", "IT", "Electrical"]

# Utility functions
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hashed):
    return hashlib.sha256(password.encode()).hexdigest() == hashed

def add_audit_log(action, details):
    st.session_state.audit_log.append({
        "timestamp": datetime.now().isoformat(),
        "user": st.session_state.current_user,
        "role": st.session_state.user_role,
        "action": action,
        "details": details
    })

def create_pdf_timetable(timetable_data, section_name):
    """Generate PDF for timetable"""
    if not REPORTLAB_AVAILABLE:
        html_content = f"""
        <html>
        <head>
            <title>Timetable for {section_name}</title>
            <style>
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: center; }}
                th {{ background-color: #f2f2f2; }}
                h1 {{ text-align: center; color: #333; }}
            </style>
        </head>
        <body>
            <h1>Timetable for {section_name}</h1>
            {timetable_data.to_html(classes='timetable')}
        </body>
        </html>
        """
        return html_content.encode('utf-8')
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    
    story = []
    title = Paragraph(f"<b>Timetable for {section_name}</b>", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 20))
    
    data = [['Day'] + list(timetable_data.columns)]
    for day in timetable_data.index:
        row = [day] + [str(timetable_data.loc[day, col]) if pd.notna(timetable_data.loc[day, col]) else 'Free' 
                      for col in timetable_data.columns]
        data.append(row)
    
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    return buffer

def create_chart(chart_type, x_data, y_data, title, x_label="", y_label=""):
    """Create chart with fallback for missing Plotly"""
    if PLOTLY_AVAILABLE:
        if chart_type == "bar":
            fig = px.bar(x=x_data, y=y_data, title=title, labels={"x": x_label, "y": y_label})
            return fig
        elif chart_type == "pie":
            fig = px.pie(values=y_data, names=x_data, title=title)
            return fig
        elif chart_type == "line":
            fig = px.line(x=x_data, y=y_data, title=title, labels={"x": x_label, "y": y_label})
            return fig
    else:
        return pd.DataFrame({x_label or "Category": x_data, y_label or "Value": y_data})

# Authentication Pages
def show_login_page():
    st.markdown("""
    <div class="main-header">
        <h1>🎓 Smart Timetable Generator Pro</h1>
        <p>Advanced Clash-Free Scheduling with Authentication</p>
    </div>
    """, unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])
    
    with tab1:
        st.markdown('<div class="login-box">', unsafe_allow_html=True)
        st.subheader("🔐 Login to Your Account")
        
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            
            col1, col2 = st.columns(2)
            with col1:
                login_button = st.form_submit_button("Login", type="primary", use_container_width=True)
            with col2:
                demo_login = st.form_submit_button("Demo Login (Faculty)", use_container_width=True)
            
            if login_button:
                if username in st.session_state.users_db:
                    user = st.session_state.users_db[username]
                    if verify_password(password, user["password"]) and user["status"] == "active":
                        st.session_state.authenticated = True
                        st.session_state.current_user = username
                        st.session_state.user_role = user["role"]
                        add_audit_log("login", f"User {username} logged in")
                        st.success("✅ Login successful!")
                        st.rerun()
                    else:
                        st.error("❌ Invalid credentials or inactive account")
                else:
                    st.error("❌ User not found")
            
            if demo_login:
                # Create demo faculty account if doesn't exist
                demo_user = "demo_faculty"
                if demo_user not in st.session_state.users_db:
                    st.session_state.users_db[demo_user] = {
                        "password": hash_password("demo123"),
                        "role": "faculty",
                        "email": "demo@institution.edu",
                        "full_name": "Demo Faculty",
                        "department": "Computer Science",
                        "phone": "9876543210",
                        "employee_id": "DEMO001",
                        "date_joined": datetime.now().isoformat(),
                        "status": "active",
                        "permissions": ["view_timetables", "manage_profile"]
                    }
                
                st.session_state.authenticated = True
                st.session_state.current_user = demo_user
                st.session_state.user_role = "faculty"
                st.success("✅ Demo login successful!")
                st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.info("**Default Admin Credentials:**\nUsername: admin | Password: admin123")
        st.info("**Demo Faculty Login available above**")
    
    with tab2:
        st.markdown('<div class="login-box">', unsafe_allow_html=True)
        st.subheader("📝 Faculty Registration")
        st.info("All faculty registrations require admin approval")
        
        with st.form("register_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                reg_username = st.text_input("Username*", placeholder="Choose a username")
                reg_email = st.text_input("Email*", placeholder="your.email@institution.edu")
                reg_full_name = st.text_input("Full Name*", placeholder="Your full name")
                reg_employee_id = st.text_input("Employee ID*", placeholder="Your employee ID")
            
            with col2:
                reg_password = st.text_input("Password*", type="password", placeholder="Choose a strong password")
                reg_confirm_password = st.text_input("Confirm Password*", type="password", placeholder="Confirm your password")
                reg_department = st.selectbox("Department*", DEPARTMENTS)
                reg_phone = st.text_input("Phone", placeholder="Your phone number")
            
            # Additional information
            st.subheader("📋 Additional Information")
            reg_specialization = st.text_input("Specialization/Expertise")
            reg_qualification = st.text_input("Qualification")
            reg_experience = st.number_input("Years of Experience", 0, 50, 0)
            
            register_button = st.form_submit_button("Submit Registration", type="primary", use_container_width=True)
            
            if register_button:
                # Validation
                if not all([reg_username, reg_email, reg_full_name, reg_employee_id, reg_password, reg_department]):
                    st.error("❌ Please fill all required fields")
                elif reg_password != reg_confirm_password:
                    st.error("❌ Passwords don't match")
                elif reg_username in st.session_state.users_db or reg_username in st.session_state.pending_registrations:
                    st.error("❌ Username already exists")
                elif len(reg_password) < 6:
                    st.error("❌ Password must be at least 6 characters")
                else:
                    # Add to pending registrations
                    st.session_state.pending_registrations[reg_username] = {
                        "password": hash_password(reg_password),
                        "email": reg_email,
                        "full_name": reg_full_name,
                        "department": reg_department,
                        "phone": reg_phone,
                        "employee_id": reg_employee_id,
                        "specialization": reg_specialization,
                        "qualification": reg_qualification,
                        "experience": reg_experience,
                        "registration_date": datetime.now().isoformat(),
                        "status": "pending"
                    }
                    st.success("✅ Registration submitted! Please wait for admin approval.")
        
        st.markdown('</div>', unsafe_allow_html=True)

def show_user_header():
    """Display user information header"""
    if st.session_state.authenticated:
        user_data = st.session_state.users_db[st.session_state.current_user]
        
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            role_class = "admin-badge" if st.session_state.user_role == "admin" else "user-badge"
            st.markdown(f"""
                <div>
                    <strong>Welcome, {user_data['full_name']}</strong>
                    <span class="{role_class}">{st.session_state.user_role.upper()}</span>
                </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.write(f"**Dept:** {user_data.get('department', 'N/A')}")
        
        with col3:
            if st.button("🚪 Logout"):
                add_audit_log("logout", f"User {st.session_state.current_user} logged out")
                st.session_state.authenticated = False
                st.session_state.user_role = None
                st.session_state.current_user = None
                st.rerun()

# Main application logic
if not st.session_state.authenticated:
    show_login_page()
    st.stop()

# Display user header
show_user_header()

# Navigation based on role
st.sidebar.title("📋 Navigation")

if st.session_state.user_role == "admin":
    page = st.sidebar.selectbox(
        "Choose Section",
        [
            "👤 User Management", 
            "🏫 Institution Settings", 
            "🎓 Academic Setup",
            "👨‍🏫 Teachers & Subjects", 
            "🏛️ Rooms & Labs", 
            "⚙️ Advanced Settings", 
            "🚀 Generate Timetable", 
            "📊 Analytics", 
            "📋 Audit Logs",
            "⚙️ Profile Settings"
        ]
    )
else:  # faculty role
    page = st.sidebar.selectbox(
        "Choose Section",
        [
            "📅 My Schedule", 
            "🎓 Student Timetables", 
            "📊 Analytics View",
            "⚙️ Profile Settings"
        ]
    )

# ADMIN PAGES
if st.session_state.user_role == "admin":
    
    # USER MANAGEMENT PAGE
    if page == "👤 User Management":
        st.header("👤 User Management")
        
        tab1, tab2, tab3 = st.tabs(["✅ Active Users", "⏳ Pending Approvals", "👥 All Users"])
        
        with tab1:
            st.subheader("✅ Active Users")
            active_users = {k: v for k, v in st.session_state.users_db.items() if v["status"] == "active"}
            
            if active_users:
                for username, user in active_users.items():
                    with st.expander(f"{user['full_name']} ({username})"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write(f"**Role:** {user['role']}")
                            st.write(f"**Email:** {user['email']}")
                            st.write(f"**Department:** {user.get('department', 'N/A')}")
                            st.write(f"**Employee ID:** {user.get('employee_id', 'N/A')}")
                        
                        with col2:
                            st.write(f"**Phone:** {user.get('phone', 'N/A')}")
                            st.write(f"**Joined:** {user.get('date_joined', 'N/A')[:10]}")
                            st.write(f"**Status:** {user['status']}")
                        
                        col_actions1, col_actions2, col_actions3 = st.columns(3)
                        
                        if username != "admin":  # Prevent admin from deactivating themselves
                            with col_actions1:
                                if st.button(f"🚫 Deactivate", key=f"deactivate_{username}"):
                                    st.session_state.users_db[username]["status"] = "inactive"
                                    add_audit_log("user_deactivated", f"Deactivated user: {username}")
                                    st.success(f"User {username} deactivated")
                                    st.rerun()
                            
                            with col_actions2:
                                if st.button(f"🗑️ Delete", key=f"delete_{username}"):
                                    del st.session_state.users_db[username]
                                    add_audit_log("user_deleted", f"Deleted user: {username}")
                                    st.success(f"User {username} deleted")
                                    st.rerun()
                            
                            with col_actions3:
                                new_role = st.selectbox("Change Role", ["admin", "faculty"], 
                                                       index=0 if user["role"] == "admin" else 1,
                                                       key=f"role_{username}")
                                if st.button(f"💼 Update Role", key=f"update_role_{username}"):
                                    st.session_state.users_db[username]["role"] = new_role
                                    add_audit_log("role_changed", f"Changed role for {username} to {new_role}")
                                    st.success(f"Role updated to {new_role}")
                                    st.rerun()
            else:
                st.info("No active users found")
        
        with tab2:
            st.subheader("⏳ Pending Registrations")
            
            if st.session_state.pending_registrations:
                for username, reg_data in st.session_state.pending_registrations.items():
                    with st.expander(f"{reg_data['full_name']} ({username})"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write(f"**Email:** {reg_data['email']}")
                            st.write(f"**Department:** {reg_data['department']}")
                            st.write(f"**Employee ID:** {reg_data['employee_id']}")
                            st.write(f"**Phone:** {reg_data.get('phone', 'N/A')}")
                        
                        with col2:
                            st.write(f"**Specialization:** {reg_data.get('specialization', 'N/A')}")
                            st.write(f"**Qualification:** {reg_data.get('qualification', 'N/A')}")
                            st.write(f"**Experience:** {reg_data.get('experience', 0)} years")
                            st.write(f"**Applied:** {reg_data.get('registration_date', 'N/A')[:10]}")
                        
                        col_actions1, col_actions2 = st.columns(2)
                        
                        with col_actions1:
                            if st.button(f"✅ Approve", key=f"approve_{username}"):
                                # Move to users_db
                                st.session_state.users_db[username] = {
                                    "password": reg_data["password"],
                                    "role": "faculty",
                                    "email": reg_data["email"],
                                    "full_name": reg_data["full_name"],
                                    "department": reg_data["department"],
                                    "phone": reg_data.get("phone", ""),
                                    "employee_id": reg_data["employee_id"],
                                    "specialization": reg_data.get("specialization", ""),
                                    "qualification": reg_data.get("qualification", ""),
                                    "experience": reg_data.get("experience", 0),
                                    "date_joined": datetime.now().isoformat(),
                                    "status": "active",
                                    "permissions": ["view_timetables", "manage_profile"]
                                }
                                del st.session_state.pending_registrations[username]
                                add_audit_log("user_approved", f"Approved registration for: {username}")
                                st.success(f"✅ Approved user: {username}")
                                st.rerun()
                        
                        with col_actions2:
                            if st.button(f"❌ Reject", key=f"reject_{username}"):
                                del st.session_state.pending_registrations[username]
                                add_audit_log("user_rejected", f"Rejected registration for: {username}")
                                st.success(f"❌ Rejected user: {username}")
                                st.rerun()
            else:
                st.info("No pending registrations")
        
        with tab3:
            st.subheader("👥 All Users Overview")
            
            # User statistics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Users", len(st.session_state.users_db))
            with col2:
                active_count = len([u for u in st.session_state.users_db.values() if u["status"] == "active"])
                st.metric("Active Users", active_count)
            with col3:
                st.metric("Pending Registrations", len(st.session_state.pending_registrations))
            with col4:
                admin_count = len([u for u in st.session_state.users_db.values() if u["role"] == "admin"])
                st.metric("Administrators", admin_count)
            
            # Users table
            if st.session_state.users_db:
                users_data = []
                for username, user in st.session_state.users_db.items():
                    users_data.append({
                        "Username": username,
                        "Full Name": user["full_name"],
                        "Email": user["email"],
                        "Role": user["role"],
                        "Department": user.get("department", "N/A"),
                        "Status": user["status"],
                        "Joined": user.get("date_joined", "N/A")[:10]
                    })
                
                df_users = pd.DataFrame(users_data)
                st.dataframe(df_users, use_container_width=True)
    
    # INSTITUTION SETTINGS PAGE
    elif page == "🏫 Institution Settings":
        st.header("🏫 Institution Settings")
        
        with st.form("institution_settings"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("🏢 Basic Information")
                institution_name = st.text_input("Institution Name", 
                    value=st.session_state.institution_settings.get("name", "ABC Engineering College"))
                institution_code = st.text_input("Institution Code", 
                    value=st.session_state.institution_settings.get("code", "ABC"))
                institution_type = st.selectbox("Institution Type", 
                    ["Engineering College", "University", "Polytechnic", "Management College"],
                    index=0)
                
                # Contact Information
                st.subheader("📞 Contact Information")
                address = st.text_area("Address", 
                    value=st.session_state.institution_settings.get("address", ""))
                phone = st.text_input("Phone", 
                    value=st.session_state.institution_settings.get("phone", ""))
                email = st.text_input("Email", 
                    value=st.session_state.institution_settings.get("email", ""))
                website = st.text_input("Website", 
                    value=st.session_state.institution_settings.get("website", ""))
            
            with col2:
                st.subheader("📅 Academic Settings")
                current_academic_year = st.text_input("Current Academic Year", 
                    value=st.session_state.institution_settings.get("academic_year", "2024-25"))
                current_semester = st.selectbox("Current Semester", 
                    ["Odd Semester", "Even Semester"],
                    index=0)
                
                # Working days and timing
                st.subheader("⏰ Schedule Settings")
                working_days = st.multiselect("Working Days", DAYS, 
                    default=st.session_state.institution_settings.get("working_days", DAYS[:5]))
                periods_per_day = st.slider("Periods per Day", 4, 10, 
                    st.session_state.institution_settings.get("periods_per_day", 6))
                
                start_time = st.time_input("First Period Start Time", 
                    value=datetime.strptime("09:00", "%H:%M").time())
                period_duration = st.number_input("Period Duration (minutes)", 30, 120, 50)
                break_duration = st.number_input("Break Duration (minutes)", 5, 30, 10)
            
            # Additional settings
            st.subheader("🔧 Advanced Settings")
            col3, col4 = st.columns(2)
            
            with col3:
                enable_notifications = st.checkbox("Enable Notifications", True)
                allow_faculty_requests = st.checkbox("Allow Faculty Schedule Requests", True)
                auto_backup = st.checkbox("Enable Auto Backup", True)
            
            with col4:
                max_continuous_classes = st.number_input("Max Continuous Classes", 2, 6, 3)
                lunch_break_after_period = st.number_input("Lunch Break After Period", 1, 8, 4)
                allow_saturday_classes = st.checkbox("Allow Saturday Classes", False)
            
            if st.form_submit_button("💾 Save Settings", type="primary"):
                st.session_state.institution_settings.update({
                    "name": institution_name,
                    "code": institution_code,
                    "type": institution_type,
                    "address": address,
                    "phone": phone,
                    "email": email,
                    "website": website,
                    "academic_year": current_academic_year,
                    "semester": current_semester,
                    "working_days": working_days,
                    "periods_per_day": periods_per_day,
                    "start_time": start_time.strftime("%H:%M"),
                    "period_duration": period_duration,
                    "break_duration": break_duration,
                    "enable_notifications": enable_notifications,
                    "allow_faculty_requests": allow_faculty_requests,
                    "auto_backup": auto_backup,
                    "max_continuous_classes": max_continuous_classes,
                    "lunch_break_after_period": lunch_break_after_period,
                    "allow_saturday_classes": allow_saturday_classes,
                    "last_updated": datetime.now().isoformat()
                })
                
                add_audit_log("settings_updated", "Institution settings updated")
                st.success("✅ Settings saved successfully!")
                st.rerun()
    
    # ACADEMIC SETUP PAGE  
    elif page == "🎓 Academic Setup":
        st.header("🎓 Academic Setup")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📚 Academic Configuration")
            selected_days = st.multiselect("Working Days", DAYS, default=DAYS[:5])
            periods_per_day = st.slider("Periods per Day", 4, 10, 6)
            
            academic_year = st.text_input("Academic Year", value="2024-25")
            semester = st.selectbox("Semester", ["Odd", "Even"])
            
        with col2:
            st.subheader("🎓 Year & Section Setup")
            selected_years = st.multiselect("Select Years", YEARS, default=YEARS[:2])
            
            sections_per_year = {}
            all_sections = []
            
            for year in selected_years:
                num_sections = st.number_input(f"Sections in {year}", min_value=1, max_value=10, value=2, key=f"sections_{year}")
                sections = [f"{year.split()[0]}-{chr(65 + i)}" for i in range(num_sections)]
                sections_per_year[year] = sections
                all_sections.extend(sections)
                
            if all_sections:
                st.info(f"📋 Total Sections: {', '.join(all_sections)}")
        
        # Store in session state
        st.session_state.selected_days = selected_days
        st.session_state.periods_per_day = periods_per_day
        st.session_state.selected_years = selected_years
        st.session_state.sections_per_year = sections_per_year
        st.session_state.all_sections = all_sections
        st.session_state.academic_year = academic_year
        st.session_state.semester = semester

    # TEACHERS & SUBJECTS PAGE
    elif page == "👨‍🏫 Teachers & Subjects":
        st.header("👨‍🏫 Teacher & Subject Management")
        
        if 'selected_years' not in st.session_state or not st.session_state.selected_years:
            st.error("⚠️ Please complete Academic Setup first!")
            st.stop()
        
        tab1, tab2 = st.tabs(["➕ Add Teacher", "📋 Current Teachers"])
        
        with tab1:
            with st.form("add_teacher"):
                st.subheader("👨‍🏫 Teacher Information")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    teacher_name = st.text_input("Teacher Name*")
                    teacher_id = st.text_input("Teacher ID*")
                    teacher_email = st.text_input("Email")
                
                with col2:
                    teacher_phone = st.text_input("Phone")
                    teacher_dept = st.selectbox("Department", DEPARTMENTS)
                    teacher_designation = st.text_input("Designation", value="Assistant Professor")
                
                with col3:
                    max_hours_per_day = st.number_input("Max Hours/Day", 1, 8, 6)
                    max_hours_per_week = st.number_input("Max Hours/Week", 1, 40, 24)
                    experience_years = st.number_input("Experience (Years)", 0, 50, 0)
                
                # Subject assignments
                st.subheader("📚 Subject Assignments")
                assignments = []
                
                for year in st.session_state.selected_years:
                    st.write(f"**{year} Subjects:**")
                    num_subjects = st.number_input(f"Number of subjects in {year}", 0, 10, 1, key=f"subj_count_{year}_{teacher_name}")
                    
                    for i in range(num_subjects):
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            subject_name = st.text_input(f"Subject {i+1}", key=f"subj_{year}_{i}_{teacher_name}")
                        with col2:
                            subject_type = st.selectbox(f"Type", SUBJECT_TYPES, key=f"type_{year}_{i}_{teacher_name}")
                        with col3:
                            sections = st.multiselect(f"Sections", st.session_state.sections_per_year.get(year, []), key=f"sec_{year}_{i}_{teacher_name}")
                        with col4:
                            hours_per_week = st.number_input(f"Hours/Week", 1, 10, 3, key=f"hrs_{year}_{i}_{teacher_name}")
                        
                        if subject_name and sections:
                            assignments.append({
                                "year": year,
                                "subject": subject_name,
                                "subject_code": st.text_input(f"Subject Code", key=f"code_{year}_{i}_{teacher_name}"),
                                "type": subject_type,
                                "sections": sections,
                                "hours_per_week": hours_per_week,
                                "requires_lab": subject_type == "Lab",
                                "continuous_hours": 2 if subject_type == "Lab" else 1,
                                "preferred_slots": []
                            })
                
                # Teacher preferences
                st.subheader("⏰ Time Preferences")
                unavailable_slots = []
                if 'selected_days' in st.session_state and 'periods_per_day' in st.session_state:
                    unavailable_slots = st.multiselect(
                        "Unavailable Time Slots",
                        [f"{day} - Period {p+1}" for day in st.session_state.selected_days for p in range(st.session_state.periods_per_day)]
                    )
                
                preferred_subjects_morning = st.multiselect("Preferred Morning Subjects", [a["subject"] for a in assignments])
                
                if st.form_submit_button("Add Teacher", type="primary"):
                    if teacher_name and teacher_id:
                        teacher_record = {
                            "name": teacher_name,
                            "id": teacher_id,
                            "email": teacher_email,
                            "phone": teacher_phone,
                            "department": teacher_dept,
                            "designation": teacher_designation,
                            "experience": experience_years,
                            "max_hours_day": max_hours_per_day,
                            "max_hours_week": max_hours_per_week,
                            "assignments": assignments,
                            "unavailable_slots": unavailable_slots,
                            "preferred_morning": preferred_subjects_morning,
                            "date_added": datetime.now().isoformat()
                        }
                        st.session_state.teacher_data.append(teacher_record)
                        add_audit_log("teacher_added", f"Added teacher: {teacher_name}")
                        st.success(f"✅ Added teacher: {teacher_name}")
                        st.rerun()
                    else:
                        st.error("Please fill required fields (Name and ID)")
        
        with tab2:
            st.subheader("📋 Current Teachers")
            if st.session_state.teacher_data:
                # Teachers overview table
                teachers_overview = []
                for teacher in st.session_state.teacher_data:
                    total_subjects = len(teacher['assignments'])
                    total_hours = sum(a['hours_per_week'] * len(a['sections']) for a in teacher['assignments'])
                    
                    teachers_overview.append({
                        "Name": teacher['name'],
                        "ID": teacher['id'],
                        "Department": teacher.get('department', 'N/A'),
                        "Designation": teacher.get('designation', 'N/A'),
                        "Subjects": total_subjects,
                        "Total Hours/Week": total_hours,
                        "Max Hours/Week": teacher['max_hours_week']
                    })
                
                df_teachers = pd.DataFrame(teachers_overview)
                st.dataframe(df_teachers, use_container_width=True)
                
                # Detailed teacher cards
                st.subheader("👨‍🏫 Teacher Details")
                for i, teacher in enumerate(st.session_state.teacher_data):
                    with st.expander(f"{teacher['name']} ({teacher['id']})"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Email:** {teacher.get('email', 'N/A')}")
                            st.write(f"**Phone:** {teacher.get('phone', 'N/A')}")
                            st.write(f"**Department:** {teacher.get('department', 'N/A')}")
                            st.write(f"**Designation:** {teacher.get('designation', 'N/A')}")
                        
                        with col2:
                            st.write(f"**Experience:** {teacher.get('experience', 0)} years")
                            st.write(f"**Max Hours/Day:** {teacher['max_hours_day']}")
                            st.write(f"**Max Hours/Week:** {teacher['max_hours_week']}")
                        
                        # Subject assignments
                        if teacher['assignments']:
                            st.write("**Subject Assignments:**")
                            for assignment in teacher['assignments']:
                                st.write(f"- {assignment['subject']} ({assignment['type']}) - {assignment['year']} - Sections: {', '.join(assignment['sections'])}")
                        
                        if st.button(f"🗑️ Remove {teacher['name']}", key=f"remove_teacher_{i}"):
                            st.session_state.teacher_data.pop(i)
                            add_audit_log("teacher_removed", f"Removed teacher: {teacher['name']}")
                            st.rerun()
            else:
                st.info("No teachers added yet")

    # ROOMS & LABS PAGE
    elif page == "🏛️ Rooms & Labs":
        st.header("🏛️ Room & Lab Management")
        
        tab1, tab2 = st.tabs(["➕ Add Room", "🏢 Current Rooms"])
        
        with tab1:
            with st.form("add_room"):
                st.subheader("🏛️ Room Information")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    room_name = st.text_input("Room Name/Number*")
                    room_type = st.selectbox("Room Type", ROOM_TYPES)
                    building = st.text_input("Building", value="Main Block")
                
                with col2:
                    capacity = st.number_input("Capacity", 1, 200, 60)
                    floor = st.number_input("Floor", 0, 10, 1)
                    area_sqft = st.number_input("Area (sq ft)", 0, 5000, 500)
                
                with col3:
                    has_projector = st.checkbox("Has Projector")
                    has_ac = st.checkbox("Air Conditioned")
                    has_whiteboard = st.checkbox("Has Whiteboard", True)
                
                # Additional facilities
                st.subheader("🔧 Additional Facilities")
                col4, col5 = st.columns(2)
                
                with col4:
                    has_computer = st.checkbox("Has Computer/AV System")
                    has_internet = st.checkbox("Internet Connection", True)
                    has_speakers = st.checkbox("Audio System")
                
                with col5:
                    wheelchair_accessible = st.checkbox("Wheelchair Accessible")
                    has_backup_power = st.checkbox("Backup Power")
                    ventilation_type = st.selectbox("Ventilation", ["Natural", "Mechanical", "AC"])
                
                # Room constraints and availability
                st.subheader("📅 Availability & Constraints")
                maintenance_day = st.selectbox("Maintenance Day", ["None"] + DAYS)
                
                unavailable_slots = []
                if 'selected_days' in st.session_state and 'periods_per_day' in st.session_state:
                    unavailable_slots = st.multiselect(
                        "Unavailable Time Slots",
                        [f"{day} - Period {p+1}" for day in st.session_state.selected_days for p in range(st.session_state.periods_per_day)],
                        key="room_unavailable"
                    )
                
                suitable_for = st.multiselect("Suitable for Subject Types", SUBJECT_TYPES, default=["Theory"])
                special_requirements = st.text_area("Special Requirements/Notes")
                
                if st.form_submit_button("Add Room", type="primary"):
                    if room_name:
                        room_record = {
                            "name": room_name,
                            "type": room_type,
                            "building": building,
                            "capacity": capacity,
                            "floor": floor,
                            "area_sqft": area_sqft,
                            "has_projector": has_projector,
                            "has_ac": has_ac,
                            "has_whiteboard": has_whiteboard,
                            "has_computer": has_computer,
                            "has_internet": has_internet,
                            "has_speakers": has_speakers,
                            "wheelchair_accessible": wheelchair_accessible,
                            "has_backup_power": has_backup_power,
                            "ventilation_type": ventilation_type,
                            "maintenance_day": maintenance_day,
                            "unavailable_slots": unavailable_slots,
                            "suitable_for": suitable_for,
                            "special_requirements": special_requirements,
                            "date_added": datetime.now().isoformat()
                        }
                        st.session_state.room_data.append(room_record)
                        add_audit_log("room_added", f"Added room: {room_name}")
                        st.success(f"✅ Added room: {room_name}")
                        st.rerun()
                    else:
                        st.error("Please provide room name/number")
        
        with tab2:
            st.subheader("🏢 Current Rooms")
            if st.session_state.room_data:
                # Room statistics
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Total Rooms", len(st.session_state.room_data))
                with col2:
                    total_capacity = sum(room.get("capacity", 0) for room in st.session_state.room_data)
                    st.metric("Total Capacity", total_capacity)
                with col3:
                    ac_rooms = len([room for room in st.session_state.room_data if room.get("has_ac")])
                    st.metric("AC Rooms", ac_rooms)
                with col4:
                    lab_rooms = len([room for room in st.session_state.room_data if room.get("type") == "Lab"])
                    st.metric("Lab Rooms", lab_rooms)
                
                # Rooms overview table
                room_overview = []
                for room in st.session_state.room_data:
                    facilities = []
                    if room.get("has_projector"): facilities.append("Projector")
                    if room.get("has_ac"): facilities.append("AC")
                    if room.get("has_computer"): facilities.append("Computer")
                    
                    room_overview.append({
                        "Name": room["name"],
                        "Type": room["type"],
                        "Building": room.get("building", "N/A"),
                        "Floor": room["floor"],
                        "Capacity": room["capacity"],
                        "Facilities": ", ".join(facilities) if facilities else "Basic",
                        "Suitable For": ", ".join(room["suitable_for"])
                    })
                
                df_rooms = pd.DataFrame(room_overview)
                st.dataframe(df_rooms, use_container_width=True)
                
                # Detailed room information
                st.subheader("🏛️ Room Details")
                for i, room in enumerate(st.session_state.room_data):
                    with st.expander(f"{room['name']} - {room['type']}"):
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.write(f"**Building:** {room.get('building', 'N/A')}")
                            st.write(f"**Floor:** {room['floor']}")
                            st.write(f"**Capacity:** {room['capacity']}")
                            st.write(f"**Area:** {room.get('area_sqft', 'N/A')} sq ft")
                        
                        with col2:
                            facilities = []
                            if room.get("has_projector"): facilities.append("Projector")
                            if room.get("has_ac"): facilities.append("AC")
                            if room.get("has_whiteboard"): facilities.append("Whiteboard")
                            if room.get("has_computer"): facilities.append("Computer")
                            if room.get("has_internet"): facilities.append("Internet")
                            if room.get("has_speakers"): facilities.append("Audio System")
                            
                            st.write("**Facilities:**")
                            for facility in facilities:
                                st.write(f"- {facility}")
                        
                        with col3:
                            st.write(f"**Ventilation:** {room.get('ventilation_type', 'Natural')}")
                            st.write(f"**Wheelchair Accessible:** {'Yes' if room.get('wheelchair_accessible') else 'No'}")
                            st.write(f"**Backup Power:** {'Yes' if room.get('has_backup_power') else 'No'}")
                            st.write(f"**Maintenance Day:** {room.get('maintenance_day', 'None')}")
                        
                        if room.get("special_requirements"):
                            st.write(f"**Special Requirements:** {room['special_requirements']}")
                        
                        if st.button(f"🗑️ Remove {room['name']}", key=f"remove_room_{i}"):
                            st.session_state.room_data.pop(i)
                            add_audit_log("room_removed", f"Removed room: {room['name']}")
                            st.rerun()
            else:
                st.info("No rooms added yet")

    # ADVANCED SETTINGS PAGE
    elif page == "⚙️ Advanced Settings":
        st.header("⚙️ Advanced Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🧠 AI Optimization Settings")
            optimization_method = st.selectbox(
                "Optimization Algorithm",
                ["Genetic Algorithm", "Simulated Annealing", "Constraint Satisfaction", "Backtracking"]
            )
            
            balance_workload = st.checkbox("Balance Daily Workload", True)
            avoid_back_to_back = st.checkbox("Avoid Heavy Subjects Back-to-Back", True)
            prefer_morning_important = st.checkbox("Schedule Important Subjects in Morning", True)
            
            max_attempts = st.slider("Max Optimization Attempts", 100, 5000, 1000)
            
        with col2:
            st.subheader("📋 Scheduling Constraints")
            min_gap_between_labs = st.number_input("Min Gap Between Labs (periods)", 0, 4, 1)
            max_consecutive_periods = st.number_input("Max Consecutive Periods per Teacher", 2, 6, 4)
            
            periods_available = st.session_state.get('periods_per_day', 6)
            lunch_break_period = st.selectbox("Lunch Break Period", [f"Period {i+1}" for i in range(periods_available)], index=min(3, periods_available-1))
            
            elective_merge = st.checkbox("Merge Electives Across Sections", True)
        
        # Advanced constraints
        st.subheader("🔧 Advanced Constraints")
        col3, col4 = st.columns(2)
        
        with col3:
            avoid_single_period_subjects = st.checkbox("Avoid Single Period Gaps for Multi-Hour Subjects", True)
            prefer_consecutive_labs = st.checkbox("Prefer Consecutive Lab Sessions", True)
            balance_teacher_workload = st.checkbox("Balance Teacher Daily Workload", True)
        
        with col4:
            room_change_penalty = st.slider("Room Change Penalty", 0, 10, 5)
            teacher_travel_time = st.number_input("Teacher Travel Time (minutes)", 0, 15, 5)
            priority_subjects = st.multiselect("Priority Subjects (Morning Slots)", 
                                             [assignment["subject"] for teacher in st.session_state.teacher_data for assignment in teacher["assignments"]])
        
        # Holiday management
        st.subheader("📅 Holiday & Event Management")
        col5, col6 = st.columns(2)
        
        with col5:
            holiday_dates = st.date_input("Select Holiday Dates", [], key="holidays")
            exam_periods = st.date_input("Exam Periods", [], key="exams")
        
        with col6:
            cultural_events = st.date_input("Cultural Events", [], key="events")
            faculty_meetings = st.selectbox("Faculty Meeting Day", ["None"] + DAYS)
        
        # Store settings
        st.session_state.optimization_settings = {
            "method": optimization_method,
            "balance_workload": balance_workload,
            "avoid_back_to_back": avoid_back_to_back,
            "prefer_morning": prefer_morning_important,
            "max_attempts": max_attempts,
            "min_gap_labs": min_gap_between_labs,
            "max_consecutive": max_consecutive_periods,
            "lunch_period": lunch_break_period,
            "merge_electives": elective_merge,
            "avoid_single_gaps": avoid_single_period_subjects,
            "prefer_consecutive_labs": prefer_consecutive_labs,
            "balance_teacher_daily": balance_teacher_workload,
            "room_change_penalty": room_change_penalty,
            "teacher_travel_time": teacher_travel_time,
            "priority_subjects": priority_subjects,
            "holidays": holiday_dates,
            "exam_periods": exam_periods,
            "cultural_events": cultural_events,
            "faculty_meeting_day": faculty_meetings
        }
        
        if st.button("💾 Save Advanced Settings"):
            add_audit_log("advanced_settings_updated", "Advanced optimization settings updated")
            st.success("✅ Advanced settings saved!")

    # GENERATE TIMETABLE PAGE
    elif page == "🚀 Generate Timetable":
        st.header("🚀 Timetable Generation")
        
        if not st.session_state.teacher_data:
            st.error("⚠️ Please add teachers and subjects first!")
            st.stop()
        
        # Pre-generation validation
        st.subheader("🔍 Pre-Generation Validation")
        
        validation_issues = []
        total_teacher_hours = 0
        total_class_hours_needed = 0
        
        for teacher in st.session_state.teacher_data:
            teacher_hours = sum(assignment["hours_per_week"] * len(assignment["sections"]) for assignment in teacher["assignments"])
            total_teacher_hours += teacher_hours
            if teacher_hours > teacher["max_hours_week"]:
                validation_issues.append(f"Teacher {teacher['name']} assigned {teacher_hours} hours (max: {teacher['max_hours_week']})")
        
        total_periods_available = len(st.session_state.get('selected_days', [])) * st.session_state.get('periods_per_day', 6)
        total_class_hours_needed = total_teacher_hours
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Teacher Hours", total_teacher_hours)
        with col2:
            st.metric("Available Periods/Week", total_periods_available * len(st.session_state.get('all_sections', [])))
        with col3:
            utilization = (total_teacher_hours / (total_periods_available * len(st.session_state.get('all_sections', [])))) * 100 if total_periods_available > 0 else 0
            st.metric("Expected Utilization", f"{utilization:.1f}%")
        
        if validation_issues:
            st.warning("⚠️ Validation Issues Found:")
            for issue in validation_issues:
                st.write(f"- {issue}")
        
        # Generation options
        st.subheader("⚙️ Generation Options")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            generation_mode = st.selectbox("Generation Mode", ["Smart AI", "Quick Random", "Manual Assist"])
        with col2:
            include_room_allocation = st.checkbox("Include Room Allocation", True)
        with col3:
            export_format = st.selectbox("Export Format", ["PDF", "Excel", "Both"])
        with col4:
            save_version = st.checkbox("Save as Version", True)
        
        if st.button("🚀 Generate Timetable", type="primary", use_container_width=True):
            with st.spinner("Generating optimal timetable..."):
                # Initialize timetables
                timetables = {}
                room_schedule = {}
                teacher_schedule = {}
                
                for section in st.session_state.all_sections:
                    timetables[section] = pd.DataFrame(
                        index=st.session_state.selected_days,
                        columns=[f"P{i+1}" for i in range(st.session_state.periods_per_day)]
                    )
                    timetables[section] = timetables[section].fillna("Free")
                
                # Initialize schedules
                for day in st.session_state.selected_days:
                    for period in range(st.session_state.periods_per_day):
                        teacher_schedule[(day, period)] = set()
                        room_schedule[(day, period)] = set()
                
                # Create task pool
                task_pool = []
                for teacher in st.session_state.teacher_data:
                    for assignment in teacher["assignments"]:
                        for section in assignment["sections"]:
                            hours_per_section = assignment["hours_per_week"]
                            for _ in range(hours_per_section):
                                task_pool.append({
                                    "teacher": teacher["name"],
                                    "teacher_data": teacher,
                                    "subject": assignment["subject"],
                                    "subject_type": assignment["type"],
                                    "section": section,
                                    "continuous_hours": assignment["continuous_hours"],
                                    "requires_lab": assignment["requires_lab"]
                                })
                
                # Smart scheduling algorithm with enhanced logic
                random.shuffle(task_pool)
                conflicts = []
                placed_tasks = 0
                
                # Sort tasks by priority (labs first, then theory)
                task_pool.sort(key=lambda x: (0 if x["requires_lab"] else 1, random.random()))
                
                for task in task_pool:
                    placed = False
                    best_slot = None
                    best_score = -1
                    
                    # Try each time slot
                    for day in st.session_state.selected_days:
                        for period in range(st.session_state.periods_per_day):
                            # Check conflicts
                            if task["teacher"] in teacher_schedule.get((day, period), set()):
                                continue
                            
                            current_slot = timetables[task["section"]].loc[day, f"P{period+1}"]
                            if current_slot != "Free":
                                continue
                            
                            # Calculate slot score (morning preference, avoiding conflicts)
                            score = 10 - period  # Morning preference
                            
                            # Check for continuous slots if needed
                            if task["continuous_hours"] > 1:
                                continuous_available = True
                                for i in range(1, task["continuous_hours"]):
                                    if period + i >= st.session_state.periods_per_day:
                                        continuous_available = False
                                        break
                                    next_slot = timetables[task["section"]].loc[day, f"P{period+i+1}"]
                                    if next_slot != "Free":
                                        continuous_available = False
                                        break
                                    if task["teacher"] in teacher_schedule.get((day, period+i), set()):
                                        continuous_available = False
                                        break
                                if not continuous_available:
                                    continue
                                score += 5  # Bonus for continuous slots
                            
                            # Additional scoring factors
                            if task["subject"] in task["teacher_data"].get("preferred_morning", []) and period < 3:
                                score += 3
                            
                            # Avoid lunch period if configured
                            lunch_period_num = int(st.session_state.optimization_settings.get("lunch_period", "Period 4").split()[-1]) - 1 if hasattr(st.session_state, 'optimization_settings') else 3
                            if period == lunch_period_num:
                                score -= 5
                            
                            if score > best_score:
                                best_score = score
                                best_slot = (day, period)
                    
                    # Place the task in the best slot
                    if best_slot:
                        day, period = best_slot
                        
                        # Assign room if needed
                        room_assignment = ""
                        if include_room_allocation and st.session_state.room_data:
                            suitable_rooms = [room for room in st.session_state.room_data 
                                             if task["subject_type"] in room["suitable_for"] and 
                                             room["name"] not in room_schedule.get((day, period), set())]
                            
                            if suitable_rooms:
                                # Choose room based on capacity and type match
                                room = min(suitable_rooms, key=lambda r: abs(r["capacity"] - 60))  # Assume 60 is ideal class size
                                room_assignment = room["name"]
                                room_schedule[(day, period)] = room_schedule.get((day, period), set()) | {room["name"]}
                        
                        # Assign the task to timetable
                        for i in range(task["continuous_hours"]):
                            display_text = f"{task['subject']}\n({task['teacher']})"
                            if room_assignment:
                                display_text += f"\nRoom: {room_assignment}"
                            
                            timetables[task["section"]].loc[day, f"P{period+i+1}"] = display_text
                            teacher_schedule[(day, period+i)] = teacher_schedule.get((day, period+i), set()) | {task["teacher"]}
                        
                        placed_tasks += 1
                        placed = True
                    
                    if not placed:
                        conflicts.append(f"Could not place: {task['subject']} for {task['section']} by {task['teacher']}")
                
                # Store results
                st.session_state.timetables = timetables
                st.session_state.conflicts = conflicts
                st.session_state.placed_tasks = placed_tasks
                st.session_state.room_schedule = room_schedule
                st.session_state.teacher_schedule = teacher_schedule
                
                add_audit_log("timetable_generated", f"Generated timetable with {placed_tasks} tasks placed")
            
            st.success(f"✅ Timetable generation completed! Placed {placed_tasks} tasks.")
            
            if conflicts:
                st.warning(f"⚠️ {len(conflicts)} conflicts found:")
                for conflict in conflicts[:10]:  # Show first 10 conflicts
                    st.write(f"- {conflict}")
                if len(conflicts) > 10:
                    st.write(f"... and {len(conflicts) - 10} more")
        
        # Display generated timetables
        if st.session_state.timetables:
            st.subheader("📅 Generated Timetables")
            
            # Section selection
            section_to_display = st.selectbox("Select Section", list(st.session_state.timetables.keys()))
            
            if section_to_display:
                st.write(f"**Timetable for {section_to_display}:**")
                
                # Display timetable
                timetable_df = st.session_state.timetables[section_to_display]
                st.dataframe(timetable_df, use_container_width=True, height=300)
                
                # Export options
                st.subheader("📤 Export Options")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button(f"📄 Download PDF - {section_to_display}"):
                        pdf_data = create_pdf_timetable(timetable_df, section_to_display)
                        st.download_button(
                            label="Download PDF",
                            data=pdf_data,
                            file_name=f"timetable_{section_to_display}.pdf",
                            mime="application/pdf"
                        )
                
                with col2:
                    if st.button(f"📊 Download Excel - {section_to_display}"):
                        excel_data = timetable_df.to_excel(index=True)
                        st.download_button(
                            label="Download Excel",
                            data=excel_data,
                            file_name=f"timetable_{section_to_display}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                
                with col3:
                    if st.button("📧 Email Schedule"):
                        st.info("Email functionality would be implemented here")

    # ANALYTICS PAGE
    elif page == "📊 Analytics":
        st.header("📊 Analytics Dashboard")
        
        if not st.session_state.timetables:
            st.error("⚠️ Please generate timetables first!")
            st.stop()
        
        # Key metrics
        st.subheader("📈 Key Metrics")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Sections", len(st.session_state.timetables))
        with col2:
            st.metric("Teachers", len(st.session_state.teacher_data))
        with col3:
            st.metric("Rooms", len(st.session_state.room_data))
        with col4:
            st.metric("Conflicts", len(st.session_state.conflicts))
        
        # Utilization analysis
        st.subheader("📊 Utilization Analysis")
        
        # Teacher workload analysis
        teacher_workloads = []
        for teacher in st.session_state.teacher_data:
            total_assigned = 0
            for day in st.session_state.selected_days:
                for period in range(st.session_state.periods_per_day):
                    if teacher["name"] in st.session_state.teacher_schedule.get((day, period), set()):
                        total_assigned += 1
            
            teacher_workloads.append({
                "Teacher": teacher["name"],
                "Assigned Hours": total_assigned,
                "Max Hours": teacher["max_hours_week"],
                "Utilization %": (total_assigned / teacher["max_hours_week"]) * 100 if teacher["max_hours_week"] > 0 else 0
            })
        
        if teacher_workloads:
            df_workload = pd.DataFrame(teacher_workloads)
            st.dataframe(df_workload, use_container_width=True)
            
            # Workload chart
            fig = create_chart("bar", 
                             df_workload["Teacher"], 
                             df_workload["Utilization %"],
                             "Teacher Workload Distribution",
                             "Teachers", 
                             "Utilization %")
            
            if PLOTLY_AVAILABLE:
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.bar_chart(fig.set_index("Teachers"))
        
        # Room utilization
        st.subheader("🏛️ Room Utilization")
        
        if st.session_state.room_data:
            room_usage = {}
            total_periods = len(st.session_state.selected_days) * st.session_state.periods_per_day
            
            for room in st.session_state.room_data:
                used_periods = 0
                for day in st.session_state.selected_days:
                    for period in range(st.session_state.periods_per_day):
                        if room["name"] in st.session_state.room_schedule.get((day, period), set()):
                            used_periods += 1
                
                room_usage[room["name"]] = {
                    "Type": room["type"],
                    "Capacity": room["capacity"],
                    "Used Periods": used_periods,
                    "Utilization %": (used_periods / total_periods) * 100 if total_periods > 0 else 0
                }
            
            room_df = pd.DataFrame(room_usage).T.reset_index()
            room_df.columns = ["Room"] + list(room_df.columns[1:])
            st.dataframe(room_df, use_container_width=True)
        
        # Subject distribution
        st.subheader("📚 Subject Distribution")
        subject_counts = {}
        
        for teacher in st.session_state.teacher_data:
            for assignment in teacher["assignments"]:
                subject_type = assignment["type"]
                subject_counts[subject_type] = subject_counts.get(subject_type, 0) + len(assignment["sections"])
        
        if subject_counts:
            fig_pie = create_chart("pie",
                                 list(subject_counts.keys()),
                                 list(subject_counts.values()),
                                 "Subject Type Distribution")
            
            if PLOTLY_AVAILABLE:
                st.plotly_chart(fig_pie, use_container_width=True)
            else:
                st.write("Subject Distribution:")
                for subject, count in subject_counts.items():
                    st.write(f"- {subject}: {count}")

    # AUDIT LOGS PAGE
    elif page == "📋 Audit Logs":
        st.header("📋 System Audit Logs")
        
        if st.session_state.audit_log:
            # Filter options
            col1, col2, col3 = st.columns(3)
            
            with col1:
                date_filter = st.date_input("Filter by Date", value=None)
            with col2:
                user_filter = st.selectbox("Filter by User", ["All"] + list(set(log["user"] for log in st.session_state.audit_log)))
            with col3:
                action_filter = st.selectbox("Filter by Action", ["All"] + list(set(log["action"] for log in st.session_state.audit_log)))
            
            # Apply filters
            filtered_logs = st.session_state.audit_log
            
            if user_filter != "All":
                filtered_logs = [log for log in filtered_logs if log["user"] == user_filter]
            
            if action_filter != "All":
                filtered_logs = [log for log in filtered_logs if log["action"] == action_filter]
            
            # Display logs
            st.subheader(f"📝 Showing {len(filtered_logs)} log entries")
            
            for log in reversed(filtered_logs[-50:]):  # Show last 50 entries
                timestamp = datetime.fromisoformat(log["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
                with st.expander(f"{timestamp} - {log['action']} by {log['user']}"):
                    st.write(f"**User:** {log['user']} ({log['role']})")
                    st.write(f"**Action:** {log['action']}")
                    st.write(f"**Details:** {log['details']}")
                    st.write(f"**Timestamp:** {timestamp}")
            
            # Export audit logs
            if st.button("📤 Export Audit Logs"):
                logs_df = pd.DataFrame(st.session_state.audit_log)
                csv_data = logs_df.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv_data,
                    file_name=f"audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        else:
            st.info("No audit logs available")

    # PROFILE SETTINGS (Admin)
    elif page == "⚙️ Profile Settings":
        st.header("⚙️ Profile Settings")
        
        current_user_data = st.session_state.users_db[st.session_state.current_user]
        
        with st.form("profile_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("👤 Personal Information")
                full_name = st.text_input("Full Name", value=current_user_data.get("full_name", ""))
                email = st.text_input("Email", value=current_user_data.get("email", ""))
                phone = st.text_input("Phone", value=current_user_data.get("phone", ""))
                department = st.selectbox("Department", DEPARTMENTS, 
                                        index=DEPARTMENTS.index(current_user_data.get("department", DEPARTMENTS[0])) if current_user_data.get("department") in DEPARTMENTS else 0)
            
            with col2:
                st.subheader("🔐 Security")
                current_password = st.text_input("Current Password", type="password")
                new_password = st.text_input("New Password", type="password")
                confirm_password = st.text_input("Confirm New Password", type="password")
                
                st.subheader("📋 Additional Info")
                employee_id = st.text_input("Employee ID", value=current_user_data.get("employee_id", ""))
            
            if st.form_submit_button("💾 Update Profile", type="primary"):
                # Validate current password if changing password
                if new_password:
                    if not current_password:
                        st.error("Please enter current password to change password")
                    elif not verify_password(current_password, current_user_data["password"]):
                        st.error("Current password is incorrect")
                    elif new_password != confirm_password:
                        st.error("New passwords don't match")
                    elif len(new_password) < 6:
                        st.error("New password must be at least 6 characters")
                    else:
                        # Update password
                        st.session_state.users_db[st.session_state.current_user]["password"] = hash_password(new_password)
                        st.success("Password updated successfully!")
                
                # Update other fields
                st.session_state.users_db[st.session_state.current_user].update({
                    "full_name": full_name,
                    "email": email,
                    "phone": phone,
                    "department": department,
                    "employee_id": employee_id,
                    "last_updated": datetime.now().isoformat()
                })
                
                add_audit_log("profile_updated", f"Profile updated for {st.session_state.current_user}")
                st.success("Profile updated successfully!")
                st.rerun()

# FACULTY PAGES
else:  # faculty role
    
    # MY SCHEDULE PAGE
    if page == "📅 My Schedule":
        st.header(f"📅 My Schedule - {st.session_state.users_db[st.session_state.current_user]['full_name']}")
        
        if not st.session_state.teacher_schedule:
            st.error("⚠️ No schedules available. Please contact admin to generate timetables.")
            st.stop()
        
        # Find teacher's classes
        current_teacher = st.session_state.users_db[st.session_state.current_user]['full_name']
        teacher_classes = {}
        
        # Create teacher's personal timetable
        for section, timetable in st.session_state.timetables.items():
            for day in timetable.index:
                for period in timetable.columns:
                    cell_content = timetable.loc[day, period]
                    if isinstance(cell_content, str) and current_teacher in cell_content:
                        if day not in teacher_classes:
                            teacher_classes[day] = {}
                        teacher_classes[day][period] = {
                            'content': cell_content,
                            'section': section
                        }
        
        if teacher_classes:
            # Create teacher's schedule DataFrame
            teacher_schedule_df = pd.DataFrame(
                index=st.session_state.selected_days,
                columns=[f"P{i+1}" for i in range(st.session_state.periods_per_day)]
            )
            teacher_schedule_df = teacher_schedule_df.fillna("Free")
            
            for day, periods in teacher_classes.items():
                for period, class_info in periods.items():
                    display_content = class_info['content'].replace(f"({current_teacher})", f"Section: {class_info['section']}")
                    teacher_schedule_df.loc[day, period] = display_content
            
            st.subheader("🗓️ Your Weekly Schedule")
            st.dataframe(teacher_schedule_df, use_container_width=True, height=400)
            
            # Weekly summary
            st.subheader("📊 Weekly Summary")
            col1, col2, col3 = st.columns(3)
            
            total_classes = sum(len(periods) for periods in teacher_classes.values())
            busiest_day = max(teacher_classes.keys(), key=lambda d: len(teacher_classes[d])) if teacher_classes else "None"
            
            with col1:
                st.metric("Total Classes/Week", total_classes)
            with col2:
                st.metric("Busiest Day", busiest_day)
            with col3:
                st.metric("Free Periods", (len(st.session_state.selected_days) * st.session_state.periods_per_day) - total_classes)
            
            # Export options
            col1, col2 = st.columns(2)
            with col1:
                if st.button("📄 Download My Schedule (PDF)"):
                    pdf_data = create_pdf_timetable(teacher_schedule_df, f"Schedule - {current_teacher}")
                    st.download_button(
                        label="Download PDF",
                        data=pdf_data,
                        file_name=f"my_schedule_{current_teacher.replace(' ', '_')}.pdf",
                        mime="application/pdf"
                    )
            
            with col2:
                if st.button("📊 Download My Schedule (Excel)"):
                    excel_data = teacher_schedule_df.to_excel(index=True)
                    st.download_button(
                        label="Download Excel",
                        data=excel_data,
                        file_name=f"my_schedule_{current_teacher.replace(' ', '_')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
        else:
            st.info("No scheduled classes found. Please contact the admin.")

    # STUDENT TIMETABLES PAGE
    elif page == "🎓 Student Timetables":
        st.header("🎓 Student Timetables")
        
        if not st.session_state.timetables:
            st.error("⚠️ No timetables available. Please contact admin to generate timetables.")
            st.stop()
        
        # Section selection
        section_to_view = st.selectbox("Select Section to View", list(st.session_state.timetables.keys()))
        
        if section_to_view:
            st.subheader(f"📅 Timetable for {section_to_view}")
            
            timetable_df = st.session_state.timetables[section_to_view]
            st.dataframe(timetable_df, use_container_width=True, height=400)
            
            # Quick stats
            col1, col2, col3 = st.columns(3)
            
            total_periods = 0
            free_periods = 0
            
            for day in timetable_df.index:
                for period in timetable_df.columns:
                    total_periods += 1
                    if timetable_df.loc[day, period] == "Free":
                        free_periods += 1
            
            with col1:
                st.metric("Total Periods", total_periods)
            with col2:
                st.metric("Scheduled Classes", total_periods - free_periods)
            with col3:
                st.metric("Free Periods", free_periods)

    # ANALYTICS VIEW (Faculty)
    elif page == "📊 Analytics View":
        st.header("📊 Analytics View")
        
        current_teacher = st.session_state.users_db[st.session_state.current_user]['full_name']
        
        if not st.session_state.teacher_schedule:
            st.error("⚠️ No data available for analytics.")
            st.stop()
        
        # Teacher's workload analysis
        st.subheader("📈 My Workload Analysis")
        
        daily_workload = {}
        for day in st.session_state.selected_days:
            daily_workload[day] = 0
            for period in range(st.session_state.periods_per_day):
                if current_teacher in st.session_state.teacher_schedule.get((day, period), set()):
                    daily_workload[day] += 1
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Daily workload chart
            if daily_workload:
                fig = create_chart("bar",
                                 list(daily_workload.keys()),
                                 list(daily_workload.values()),
                                 "Daily Workload Distribution",
                                 "Days",
                                 "Number of Classes")
                
                if PLOTLY_AVAILABLE:
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    workload_df = pd.DataFrame(list(daily_workload.items()), columns=["Day", "Classes"])
                    st.bar_chart(workload_df.set_index("Day"))
        
        with col2:
            # Weekly summary metrics
            total_classes = sum(daily_workload.values())
            avg_daily = total_classes / len(daily_workload) if daily_workload else 0
            busiest_day = max(daily_workload.keys(), key=lambda d: daily_workload[d]) if daily_workload else "None"
            
            st.metric("Total Classes/Week", total_classes)
            st.metric("Average Classes/Day", f"{avg_daily:.1f}")
            st.metric("Busiest Day", f"{busiest_day} ({daily_workload.get(busiest_day, 0)} classes)")
        
        # Department overview (if available)
        st.subheader("🏢 Department Overview")
        
        current_dept = st.session_state.users_db[st.session_state.current_user].get('department', '')
        dept_teachers = [teacher for teacher in st.session_state.teacher_data 
                        if teacher.get('department', '') == current_dept]
        
        if dept_teachers:
            st.write(f"**Teachers in {current_dept} Department:** {len(dept_teachers)}")
            
            dept_subjects = set()
            for teacher in dept_teachers:
                for assignment in teacher.get('assignments', []):
                    dept_subjects.add(assignment['subject'])
            
            st.write(f"**Subjects taught:** {len(dept_subjects)}")
            if dept_subjects:
                st.write("**Subject List:**")
                for subject in sorted(dept_subjects):
                    st.write(f"- {subject}")

    # PROFILE SETTINGS (Faculty)
    elif page == "⚙️ Profile Settings":
        st.header("⚙️ Profile Settings")
        
        current_user_data = st.session_state.users_db[st.session_state.current_user]
        
        with st.form("faculty_profile_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("👤 Personal Information")
                full_name = st.text_input("Full Name", value=current_user_data.get("full_name", ""))
                email = st.text_input("Email", value=current_user_data.get("email", ""))
                phone = st.text_input("Phone", value=current_user_data.get("phone", ""))
                department = st.text_input("Department", value=current_user_data.get("department", ""), disabled=True)
                
                st.subheader("🎓 Professional Information")
                specialization = st.text_input("Specialization", value=current_user_data.get("specialization", ""))
                qualification = st.text_input("Qualification", value=current_user_data.get("qualification", ""))
                experience = st.number_input("Years of Experience", 0, 50, current_user_data.get("experience", 0))
            
            with col2:
                st.subheader("🔐 Security")
                current_password = st.text_input("Current Password", type="password")
                new_password = st.text_input("New Password", type="password")
                confirm_password = st.text_input("Confirm New Password", type="password")
                
                st.subheader("📋 Additional Info")
                employee_id = st.text_input("Employee ID", value=current_user_data.get("employee_id", ""), disabled=True)
                
                # Account info (read-only)
                st.subheader("📊 Account Information")
                st.info(f"**Role:** {current_user_data.get('role', 'faculty')}")
                st.info(f"**Status:** {current_user_data.get('status', 'active')}")
                if current_user_data.get('date_joined'):
                    join_date = datetime.fromisoformat(current_user_data['date_joined']).strftime("%Y-%m-%d")
                    st.info(f"**Joined:** {join_date}")
            
            if st.form_submit_button("💾 Update Profile", type="primary"):
                # Validate current password if changing password
                if new_password:
                    if not current_password:
                        st.error("Please enter current password to change password")
                    elif not verify_password(current_password, current_user_data["password"]):
                        st.error("Current password is incorrect")
                    elif new_password != confirm_password:
                        st.error("New passwords don't match")
                    elif len(new_password) < 6:
                        st.error("New password must be at least 6 characters")
                    else:
                        # Update password
                        st.session_state.users_db[st.session_state.current_user]["password"] = hash_password(new_password)
                        st.success("Password updated successfully!")
                
                # Update other fields (limited for faculty)
                st.session_state.users_db[st.session_state.current_user].update({
                    "full_name": full_name,
                    "email": email,
                    "phone": phone,
                    "specialization": specialization,
                    "qualification": qualification,
                    "experience": experience,
                    "last_updated": datetime.now().isoformat()
                })
                
                add_audit_log("profile_updated", f"Profile updated for {st.session_state.current_user}")
                st.success("Profile updated successfully!")
                st.rerun()

# Sidebar information
st.sidebar.markdown("---")
st.sidebar.subheader("ℹ️ System Information")
st.sidebar.info(f"""
**Version:** 3.0 Pro
**Status:** {('🟢 Online' if st.session_state.authenticated else '🔴 Offline')}
**Users:** {len(st.session_state.users_db)} active
**Sections:** {len(st.session_state.get('all_sections', []))}
**Teachers:** {len(st.session_state.teacher_data)}
**Rooms:** {len(st.session_state.room_data)}
""")

if st.session_state.authenticated:
    st.sidebar.markdown("---")
    st.sidebar.subheader("🚀 Quick Actions")
    
    if st.session_state.user_role == "admin":
        if st.sidebar.button("🔄 Regenerate Timetables"):
            if st.session_state.teacher_data:
                st.rerun()
            else:
                st.sidebar.error("Add teachers first!")
        
        if st.sidebar.button("💾 Backup Data"):
            backup_data = {
                'users': st.session_state.users_db,
                'teachers': st.session_state.teacher_data,
                'rooms': st.session_state.room_data,
                'settings': st.session_state.institution_settings,
                'timestamp': datetime.now().isoformat()
            }
            st.sidebar.download_button(
                "📥 Download Backup",
                data=json.dumps(backup_data, indent=2),
                file_name=f"timetable_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )
    
    # Quick stats
    if st.session_state.timetables:
        total_scheduled = sum(
            len([cell for cell in timetable.values.flatten() if cell != "Free"])
            for timetable in st.session_state.timetables.values()
        )
        st.sidebar.metric("Total Scheduled Classes", total_scheduled)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 1rem;'>
    <p>🎓 Smart Timetable Generator Pro v3.0 | Built with Streamlit</p>
    <p>© 2024 Educational Technology Solutions</p>
</div>
""", unsafe_allow_html=True)